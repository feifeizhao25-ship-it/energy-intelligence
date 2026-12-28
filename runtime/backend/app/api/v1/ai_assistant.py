from typing import Optional
from pydantic import BaseModel, Field

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.dependencies import get_current_user_id
from app.core.database import get_db
from app.services.ai_service import ai_assistant
from uuid import uuid4

from app.core.subscription import (
    QuotaExceeded,
    answer_export_offer,
    assert_ai_quota,
    assert_report_quota,
    consume_ai_quota,
    consume_report_quota,
)
from app.services.answer_export import render_answer_file, sources_are_synthetic
from app.services.citation_record import (
    date_lines,
    excerpt_of,
    publication_note,
    review_freshness_label,
    stale_conclusion_note,
    usable_for_conclusion,
)
from app.services.evidence_envelope import envelope_from_rag
from app.services.rag_service import RAGService
from app.services.answer_structure import STYLES, structure_answer, style_instruction
from app.services import grounding
from app.services.bottom_line import NOTICE_EN, NOTICE_ZH, blocked_input_text, enforce_bottom_line, find_violations
from app.services.budget_caps import BudgetExceeded, assert_product_budget, charge_product_budget
from app.errors.catalog import public_message
from app.models.user import User
import io
import json
import os
from datetime import date

router = APIRouter(prefix="/ai")

# Answers the server has already returned. Export reads this record, not a client-supplied source list.
_ANSWER_EXPORTS: dict = {}

# Retrieval scores are normalised to 0-1. Below this line the "match" is a stray word overlap
# (an unrelated question scored 0.31, a North Sea wind question scored 0.14 against US tax credits),
# and attaching such a source to an answer is worse than attaching none. Override with RAG_MIN_RELEVANCE.
MIN_SOURCE_RELEVANCE = float(os.getenv("RAG_MIN_RELEVANCE", "0.35"))

_AI_LIMITATIONS = ["AI 生成内容仅供辅助核对方法与来源，关键数据需人工复核"]
_RAG_SERVICE = RAGService()


def _today() -> date:
    return date.today()


def _llm_configured() -> bool:
    return bool(settings.DEEPSEEK_API_KEY or settings.DASHSCOPE_API_KEY or settings.GLM_API_KEY)


def _retrieve(query: str, market: str) -> list:
    """先检索、后生成。国内问答保留过期条目并标注待复核；国际版仍排除过期条目。检索失败降级为空。"""
    include_stale = market != "global"
    try:
        hits = _RAG_SERVICE.search(
            query, top_k=3, market=market, include_stale=include_stale,
        ).hits
    except Exception:
        return []
    hits = [h for h in hits if h.score >= MIN_SOURCE_RELEVANCE]
    # 同义词已经在 search 里参与打分。这里不再关掉覆盖率下限：
    # 下限挡住的是“火星光伏”“烤鸭”这类原词对不上的问题，关掉之后会把通用词撞上的文件当成来源。
    # 点名文号时 search 本身只返回那一份，不会拿别的文件顶上。
    from app.services import vector_rescue
    if market == "cn" and vector_rescue.enabled():
        # 本地向量补召回（默认关闭）：只在词面候选里重排/补召回，失败一律退回词面结果。
        try:
            from app.services.rag_service import _doc_text

            def _pool() -> list:
                found = _RAG_SERVICE.search(
                    query, top_k=10, market=market, include_stale=True,
                    apply_coverage_floor=False,
                ).hits
                return [h for h in found if h.score >= MIN_SOURCE_RELEVANCE]

            hits = vector_rescue.rescue(query, hits, _pool, _RAG_SERVICE._corpus, _doc_text)
        except Exception:
            # 向量模型缺失、维度不对或检索抛错时保持词面结果，不把异常传给问答接口。
            hits = list(hits)
    return hits


def _reverification_sentence(labels: list, market: str, has_other: bool) -> str:
    """Tell the reader, in the answer language, that a document they named is not available until the library record is re-checked.

    The label is the number or alias from the query. The stale record stays out of the citations.
    """
    if not labels:
        return ""
    if market == "global":
        quoted = [f'"{label}"' for label in labels]
        if len(quoted) == 1:
            named = quoted[0]
            sentence = f"The library record for {named} is awaiting re-verification."
        elif len(quoted) == 2:
            sentence = f"The library records for {quoted[0]} and {quoted[1]} are awaiting re-verification."
        else:
            sentence = "The library records for " + ", ".join(quoted[:-1]) + f" and {quoted[-1]} are awaiting re-verification."
        if has_other:
            sentence += " Other retrieved documents are not that document."
        return sentence
    named = "、".join(f"「{label}」" for label in labels)
    sentence = f"{named}的资料库记录正在等待重新核验。"
    if has_other:
        sentence += "检索到的其他文件不是该文件。"
    return sentence


def _stale_hits(hits: list) -> list:
    return [hit for hit in hits or [] if (getattr(hit, "metadata", None) or {}).get("freshness_status") == "stale"]


def _retrieved_stale_note(hits: list, market: str) -> str:
    """Domestic answers that cite a stale record must say 待复核 and that it is not a formal conclusion."""
    stale = _stale_hits(hits)
    if not stale:
        return ""
    if market == "global":
        bits = []
        for hit in stale:
            label = review_freshness_label(hit.metadata or {}, "en") or "Pending re-review"
            bits.append(f"{hit.title}: {label}")
        return (
            "Retrieved records awaiting re-review: " + "; ".join(bits)
            + ". They are not a basis for a formal feasibility study or report conclusion."
        )
    bits = []
    for hit in stale:
        md = hit.metadata or {}
        label = md.get("review_label") or review_freshness_label(md, "zh") or "待复核"
        bits.append(f"「{hit.title}」{label}")
    return (
        "；".join(bits)
        + "。上述条目可展示，但不作为正式可研或报告结论依据。"
    )


def _reverification_note(query: str, market: str, has_other: bool, hits: Optional[list] = None) -> str:
    if not query and not hits:
        return ""
    expired = _RAG_SERVICE.named_expired_notices(query, market) if market == "cn" else []
    expired_labels = {str(item.get("label") or "").casefold() for item in expired}
    labels = [
        label for label in _RAG_SERVICE.named_stale_labels(query, market)
        if label.casefold() not in expired_labels
    ]
    parts = [str(item.get("notice") or "") for item in expired if item.get("notice")]
    retrieved_stale = _stale_hits(hits or [])
    if market != "global" and retrieved_stale:
        note = _retrieved_stale_note(retrieved_stale, market)
        if note:
            parts.append(note)
        return "\n\n".join(parts)
    stale = _reverification_sentence(labels, market, has_other)
    if stale:
        parts.append(stale)
    return "\n\n".join(parts)


def _lead_with_reverification(text: str, query: str, market: str, has_other: bool, hits: Optional[list] = None) -> str:
    """Put the named-document notice ahead of any cited document.

    When other documents are in the answer, that sentence is the first thing the reader sees. The
    wording is unchanged. If the model already wrote the exact sentence later, it is moved to the
    front once. A reply that cites nothing keeps its own opening line — the no-source status stays
    on line 1 — and the notice follows it.
    """
    note = _reverification_note(query, market, has_other, hits=hits)
    body = text or ""
    if not note:
        return body
    if not has_other:
        if note in body:
            return body
        return note if not body else body + "\n\n" + note
    if body.startswith(note):
        return body
    if note in body:
        body = body.replace(note, "", 1).strip()
    if not body:
        return note
    return note + "\n\n" + body


def _reverification_prompt(query: str, market: str, has_other: bool, hits: Optional[list] = None) -> str:
    note = _reverification_note(query, market, has_other, hits=hits)
    if not note:
        return ""
    if market == "global":
        return (
            "\n\nThe user named a document that this library has dropped until its record is re-verified. "
            f"The answer must say: {note} "
            "Do not present any other document as the named one. Keep each document under its own title. "
            "Do not cite the excluded record."
        )
    if _stale_hits(hits or []):
        return (
            "\n\n检索结果含超过复核期限的资料库记录。"
            f"回答必须写明：{note}"
            "这些条目可以展示并引用其已收录文字，但必须标明待复核，且不得作为正式可研或报告结论依据。"
            "每份文件保持自己的标题。"
        )
    return (
        "\n\n用户点名的文件已超过资料库复核期限，本次不能当作已核验来源引用。"
        f"回答必须写明：{note}"
        "不得把检索到的其他文件写成该文件，每份文件保持自己的标题，不要引用被排除的那一条记录。"
    )


_CITE = __import__("re").compile(r"[ \t]?\[S(\d+)\]")


def _scrub_citations(answer: str, n_sources: int) -> str:
    """Drop [S#] markers that point at a source we did not retrieve (the model sometimes invents [S3]).

    A marker the reader cannot open is a false claim of support, so it is removed; markers 1..n stay."""
    if not answer:
        return answer
    return _CITE.sub(lambda m: m.group(0) if 1 <= int(m.group(1)) <= n_sources else "", answer)


def _style_for(style: Optional[str], market: str) -> str:
    return style if style in STYLES else ("pro" if market == "global" else "plain")


def _structured(answer: str, hits: list, market: str, style: Optional[str]) -> dict:
    answer = grounding.mark_expired(answer, _today(), market)
    sources = _evidence_for(answer, hits, market).get("sources", [])
    return structure_answer(answer, market, sources, _style_for(style, market), limitations=_AI_LIMITATIONS if market != "global" else list(_AI_LIMITATIONS_EN))


def _grounded_prompt(base_prompt: str, hits: list, market: str, style: Optional[str] = None, query: str = "") -> str:
    """把检索到的证据编号注入系统提示，要求模型按 [S1] 形式引用。"""
    base_prompt = base_prompt + style_instruction(market, _style_for(style, market)) + grounding.key_dates_prompt(hits, _today(), market)
    note = _reverification_prompt(query, market, has_other=bool(hits), hits=hits)
    if market == "global":
        if not hits:
            return base_prompt + "\n\nRetrieved sources: none. Say the source library has no matching document; do not cite anything." + note
        head = "\n\nRetrieved sources (cite as [S1], [S2] after each claim that uses them; do not cite anything else):"
    else:
        if not hits:
            return base_prompt + "\n\n检索到的资料：无。请说明本库尚未收录相关资料，不得编造引用。" + note
        head = "\n\n检索到的资料（使用时在句末以 [S1]、[S2] 标注引用；不得引用列表之外的来源）："
    lines = []
    for i, h in enumerate(hits, 1):
        md = h.metadata or {}
        review = md.get("review_label") or review_freshness_label(md, "en" if market == "global" else "zh") or ""
        extra = f" | {review}" if review else ""
        lines.append(
            f"[S{i}] {h.title} | {md.get('source_org') or ''} | {' '.join(date_lines(md, 'en' if market == 'global' else 'zh')) or md.get('year')} | "
            f"{md.get('source_url') or ''}{extra}\n{h.content}"
        )
    return base_prompt + head + "\n" + "\n".join(lines) + note


def _hit_is_expired(hit) -> bool:
    status = str((getattr(hit, "metadata", None) or {}).get("status") or "")
    return status in {"失效", "已失效"}


def _grounding(hits: list, status: Optional[str] = None) -> dict:
    if status is None and hits and all(_hit_is_expired(hit) for hit in hits):
        status = "expired"
    payload = {"status": status or ("sourced" if hits else "no_source"), "source_count": len(hits)}
    stale = _stale_hits(hits)
    if stale:
        payload["review_status"] = "待复核"
        payload["usable_for_conclusion"] = False
        payload["pending_reverification"] = True
    elif hits:
        payload["usable_for_conclusion"] = all(usable_for_conclusion(getattr(hit, "metadata", None) or {}) for hit in hits)
    return payload


def _no_source_payload(market: str, style: Optional[str], query: str = "", user_country: Optional[str] = None) -> dict:
    """Fixed reply for a policy/tax/legal question with no retrieved source. The model is not called."""
    message = _lead_with_reverification(grounding.no_source_reply(market, query, user_country), query, market, has_other=False)
    return {
        "message": message,
        "ai_metadata": {"grounding": "no_source", "model_called": False},
        "evidence": _evidence_for("", [], market),
        "sources": [],
        "structured": _structured(message, [], market, style),
        "grounding": _grounding([], "no_source_refused"),
    }


def _finish_answer(message: str, hits: list, market: str, query: str = "") -> tuple:
    """Note any past deadline the answer still states. A policy question with no source never reaches here (it gets the
    fixed no-source reply, status on line 1); general explanations carry ``grounding.status`` for the client to show.

    When the query names a document whose library record was dropped as stale and other documents are cited,
    that sentence leads the answer. It is not a citation: the excluded record stays out of the source list.
    A reply that cites nothing keeps its opening line and carries the sentence after it.
    """
    today = _today()
    expired = grounding.date_check(message, today)
    body = grounding.mark_expired(message, today, market) + grounding.time_note(expired, today, market)
    body = _lead_with_reverification(body, query, market, has_other=bool(hits), hits=hits)
    return body + _provenance_footer(message, hits, market, today), expired


_ASSUMED = __import__("re").compile(r"假设值|假设为|示例数值|assumed value|hypothetical|for illustration only|illustrative (?:value|number)", __import__("re").I)


def _provenance_footer(answer: str, hits: list, market: str, today: date) -> str:
    """Every answer states, in its own text, where it stands: the sources it cites with publisher and date, or that
    nothing in the library backs it (UI test I-11: 6 of 10 answers had neither, and some filled the gap with 'assumed'
    numbers). Built from the retrieved records only, never from the model's words. Retrieved-but-uncited documents are
    not presented as support: an answer that cites none of them is labelled unverified."""
    zh = market != "global"
    lines = []
    cited = sorted({int(m.group(1)) for m in _CITE.finditer(answer or "") if 1 <= int(m.group(1)) <= len(hits)})
    if cited:
        shown = []
        for i in cited:
            h = hits[i - 1]
            md = h.metadata or {}
            when = md.get("published_at") or md.get("year")
            if when and str(when) in answer and (h.title or "")[:12] in answer:
                continue  # the model already printed this source with its date
            shown.append(h)
        if shown:
            lines.append(f"来源（检索于 {today.isoformat()}）：" if zh else f"Sources (retrieved {today.isoformat()}):")
            for h in shown:
                i = hits.index(h) + 1
                md = h.metadata or {}
                org = md.get("source_org") or md.get("publisher")
                url = md.get("source_url") or md.get("url")
                typed_dates = date_lines(md, "zh" if zh else "en")
                when = " ".join(typed_dates) if typed_dates else ("发布日期未标注" if zh else "date not recorded")
                bits = [b for b in (str(org) if org else None, when, str(url) if url else None) if b]
                extra = []
                if md.get("locator"):
                    extra.append(f"页码/段落：{md['locator']}" if zh else f"Locator: {md['locator']}")
                fragment = md.get("excerpt") or excerpt_of(getattr(h, "content", None) or md.get("content"))
                if fragment:
                    extra.append(f"摘录：{fragment}" if zh else f"Excerpt: {fragment}")
                freshness = md.get("freshness_status")
                if freshness and freshness != "unknown":
                    extra.append(f"时效：{freshness}" if zh else f"Freshness: {freshness}")
                note = publication_note(md, "zh" if zh else "en")
                if note:
                    extra.append(note)
                license_note = md.get("license_note") or md.get("license")
                if license_note:
                    extra.append(f"许可：{license_note}" if zh else f"License: {license_note}")
                line = f"[S{i}] {h.title} | " + " | ".join(bits)
                if extra:
                    line += " | " + " | ".join(extra)
                lines.append(line)
    else:
        lines.append(
            f"核验状态：未核验——回答没有引用来源库中的资料，以上是通用说明，不是引用资料的结论（{today.isoformat()}）。"
            if zh else
            f"Verification: not verified. The answer cites no document from the source library; it is general explanation, not a sourced finding ({today.isoformat()})."
        )
    if _ASSUMED.search(answer):
        lines.append(
            "注意：回答中标注“假设值”的数字不是来源数据，不能当作依据，请用你自己的数据或官方文件替换。"
            if zh else
            "Note: figures marked as assumed or illustrative above are not source data. Do not rely on them; replace them with your own data or the official document."
        )
    return ("\n\n" + "\n".join(lines)) if lines else ""


_AI_LIMITATIONS_EN = ["AI-generated content is meant for checking methods and sources; verify key figures yourself."]


def _evidence_for(answer: str, hits: list, market: str = "cn") -> dict:
    """证据封装使用与生成时相同的检索结果（不再事后另行检索）。

    International market: the envelope's own text (confidence reason, verification label, limitations,
    sources status) is English; the domestic text is unchanged."""
    if market == "global":
        return envelope_from_rag(answer, hits, limitations=list(_AI_LIMITATIONS_EN), lang="en")
    return envelope_from_rag(answer, hits, limitations=_AI_LIMITATIONS)


def _ai_unavailable(market: str) -> str:
    return "The AI service is temporarily unavailable. Please try again later." if market == "global" else "AI 服务暂时不可用，请稍后重试"


class MobileChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    # plain = everyday words with jargon explained, pro = technical wording. Default: plain (cn) / pro (global).
    style: Optional[str] = Field(default=None, pattern="^(plain|pro)$")

SYSTEM_PROMPT = """You are the Energy Intelligence AI Assistant for renewable energy (solar PV, wind, storage, project finance).
Use only tool results or retrieved sources for specific figures, and cite source and date. If a tool fails or no source is
found, say so plainly ("No data available" / "Not in our source library") instead of estimating or inventing numbers.
Bottom lines you must always follow:
1. No investment advice or return guarantees (never say "recommend investing", "worth investing", "guaranteed return").
2. No price predictions (electricity, module or carbon prices).
3. Never speak as or impersonate a government or official body; quote official documents with a link to the original.
If asked for investment advice or a price prediction, reply: "I can provide facts, data, primary policy sources and
verifiable calculations, but not investment advice or price predictions."
Explaining terms, methods and formulas (what IRR, NPV, LCOE, payback or a break-even price means, how a metric is
calculated, how storage earns revenue in general) is education, not advice: answer it fully and do not append that
refusal. Refuse only when asked what to buy or invest in, whether something is worth investing in, what return is
guaranteed, or where prices will go. If a question mixes both, answer the educational part and say the rest cannot be provided.
Respond in the user's language."""

CN_SYSTEM_PROMPT = """你是新能源智库的分析助手，熟悉中国光伏、风电、储能和项目财务。
具体数据只使用工具结果或已收录资料，注明来源、日期、假设与适用地区；工具失败或资料库未收录时，直接说明"未获取到数据/本库尚未收录"，不得估算或编造。
三条底线：
1. 不提供投资建议或收益承诺（不说"建议投资""值得投资""稳赚""保本"）；
2. 不做价格预测（电价、组件价格、碳价）；
3. 不冒充官方，引用政府文件写"转引自……"并给出原文链接。
用户要求投资建议或价格预测时回答："我只能提供事实、数据、政策原文和可验证的计算，不提供投资建议或价格预测。"
解释术语、方法和公式（例如收益率、IRR、净现值、度电成本、投资回收期、保本电价、储能的收益来源）属于科普，不是投资建议：必须正常回答，且不要附加上面的拒答声明。
只有用户问该不该投、买哪个、能保证多少收益或未来价格会怎样时才拒答。问题里两者都有时，回答科普部分，并说明其余部分无法提供。
使用通俗中文回答。
测算数字（内部收益率、净现值、度电成本、回收期、发电量、现金流）必须来自财务测算接口 /api/v1/finance 或本次工具返回的同一套结果，并写明来源接口、输入假设和单位。没有接口结果时不得自行估算或编造这些数字。"""


def _quota_detail(error: QuotaExceeded, market: str) -> dict:
    """429 body in the account's language (the plain str(error) was an English code string for everyone)."""
    if market == "global":
        message = f"You have used today's AI questions ({error.limit} per day). Try again tomorrow or upgrade your plan."
    else:
        message = f"今日 AI 对话次数已用完（{error.limit} 次/日），可明日再试或升级会员获取更多次数。"
    return {"error": "AI_QUOTA_EXCEEDED", "message": message, "upgrade_url": "/pricing", "limit": error.limit}


def blocked_model_text(text: str, market: str) -> Optional[str]:
    """国内输入和输出都过精确词 + 正则。命中则不再把原文交给模型。"""
    return blocked_input_text(text, market)


def _charge_cn(user_id: str, market: str) -> None:
    if market != "global":
        charge_product_budget(user_id)


async def _market_for_user(user_id: str, db: AsyncSession) -> str:
    market = await db.scalar(select(User.market).where(User.id == user_id))
    return "global" if market == "global" else "cn"


@router.post("/chat")
async def chat(
    message: str,
    project_id: Optional[str] = None,
    style: Optional[str] = Query(default=None, pattern="^(plain|pro)$"),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Chat with AI assistant (streaming).

    与 /chat-json、/analyze 同一套配额：开始前校验，流式成功结束后才扣减一次
    （模型中途失败不扣）。原来流式接口完全不校验配额，免费用户可无限调用。
    """
    market = await _market_for_user(user_id, db)
    blocked = blocked_model_text(message, market)
    if blocked:
        async def blocked_stream():
            yield f"data: {json.dumps({'content': blocked}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(blocked_stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})
    try:
        user = await assert_ai_quota(user_id, db)
    except QuotaExceeded as error:
        raise HTTPException(
            status_code=429,
            detail=_quota_detail(error, market),
        ) from error
    try:
        assert_product_budget(user_id, market)
    except BudgetExceeded as error:
        raise HTTPException(status_code=429, detail={"error": "PRODUCT_BUDGET_EXCEEDED", "message": public_message("E_QUOTA", market)}) from error
    hits = _retrieve(message, market)
    defined = grounding.definition_reply(message, market) if not hits else None
    if defined:
        async def defined_stream():
            yield f"data: {json.dumps({'content': defined, 'grounding': {'status': 'definition', 'source_count': 0}}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(defined_stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})
    if not hits and grounding.is_policy_question(message):
        refusal = _no_source_payload(market, style, message, getattr(user, "country", None))

        async def refusal_stream():
            yield f"data: {json.dumps({'sources': []}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'content': refusal['message'], 'grounding': refusal['grounding']}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'structured': refusal['structured']}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        return StreamingResponse(refusal_stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})
    prompt = _grounded_prompt(SYSTEM_PROMPT if market == "global" else CN_SYSTEM_PROMPT, hits, market, style, query=message)
    sources = _evidence_for("", hits, market)["sources"]

    async def stream():
        # 先下发本次回答所依据的来源，前端可按 [S1] 编号渲染引用
        yield f"data: {json.dumps({'sources': sources}, ensure_ascii=False)}\n\n"
        # 底线过滤必须在下发前完成: 流式分片可能把禁词切开, 故先缓冲整段再过滤下发
        chunks = []
        async for chunk in ai_assistant.stream_openai(message, prompt, market=market):
            if chunk:
                chunks.append(chunk)
        full = _scrub_citations(enforce_bottom_line("".join(chunks), market=market), len(hits))
        if full:
            structured = _structured(_lead_with_reverification(full, message, market, bool(hits), hits=hits), hits, market, style)
            shown, expired = _finish_answer(full, hits, market, query=message)
            yield f"data: {json.dumps({'content': shown, 'grounding': _grounding(hits), 'time_check': {'today': _today().isoformat(), 'expired_dates': expired}}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'structured': structured}, ensure_ascii=False)}\n\n"
            await consume_ai_quota(user, db)
            _charge_cn(user_id, market)
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )


def _export_offer(user) -> dict:
    offer = answer_export_offer(user)
    return {"pdf": offer["pdf"], "docx": offer["docx"]}


def _remember_answer(user, market: str, message: str, sources: list, metadata: dict) -> dict:
    answer_id = str(uuid4())
    synthetic = sources_are_synthetic(sources)
    _ANSWER_EXPORTS[answer_id] = {
        "user_id": str(user.id),
        "market": market,
        "message": message,
        "sources": list(sources or []),
        "synthetic": synthetic,
        "stand_in": metadata.get("stand_in"),
        "blocked": bool(metadata.get("blocked")),
        "watermark": answer_export_offer(user)["watermark"],
    }
    if len(_ANSWER_EXPORTS) > 200:
        _ANSWER_EXPORTS.pop(next(iter(_ANSWER_EXPORTS)))
    return {
        "answer_id": answer_id,
        "downloads": {} if metadata.get("blocked") else _export_offer(user),
        "synthetic": synthetic,
    }


def _library_stand_in(message: str, hits: list, market: str, style: Optional[str]):
    """Used only when no model provider is configured. The text is the library record, not a model answer."""
    english = market == "global"
    if not hits:
        answer = "No data available in the source library." if english else "本库尚未收录相关资料。"
    else:
        lead = (
            "No model is configured. The text below is a retrieved excerpt, not a model answer."
            if english else
            "当前没有接入模型。下面是检索到的条款节选，不是模型生成的回答。"
        )
        rows = [lead]
        for index, hit in enumerate(hits, 1):
            md = hit.metadata or {}
            typed = " ".join(date_lines(md, "en" if english else "zh"))
            excerpt = excerpt_of(getattr(hit, "content", None) or md.get("content") or md.get("text"))
            limit = md.get("excerpt_limit") or ""
            block = f"[S{index}] {hit.title}"
            if typed:
                block += f"\n{typed}"
            if excerpt:
                block += ("\n原文节选：" if not english else "\nExcerpt: ") + excerpt
            if limit:
                block += "\n" + str(limit)
            review = md.get("review_label") or review_freshness_label(md, "en" if english else "zh")
            if review:
                block += "\n" + review
                reason = md.get("conclusion_block_reason") or stale_conclusion_note(md, "en" if english else "zh")
                if reason:
                    block += "\n" + reason
            rows.append(block)
        answer = "\n".join(rows)
    shown, expired = _finish_answer(answer, hits, market, query=message)
    evidence = _evidence_for(shown, hits, market)
    return shown, evidence, expired


class AnswerExportRequest(BaseModel):
    format: str = Field(pattern="^(pdf|docx)$")


@router.post("/answers/{answer_id}/export")
async def export_stored_answer(
    answer_id: str,
    body: AnswerExportRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Download one answer this user already received. The file is not built from client-supplied sources."""
    record = _ANSWER_EXPORTS.get(answer_id)
    user = await db.scalar(select(User).where(User.id == user_id))
    market = "global" if user is not None and user.market == "global" else "cn"
    missing = (
        "This answer does not exist or you cannot access it."
        if market == "global" else
        "回答不存在或无权访问"
    )
    if not record or user is None or record["user_id"] != str(user_id):
        raise HTTPException(status_code=404, detail=missing)
    if record.get("blocked"):
        detail = "拒答内容不能导出。" if market != "global" else "A refusal cannot be exported."
        raise HTTPException(status_code=403, detail=detail)
    offer = _export_offer(user)
    if not offer.get(body.format):
        market = record["market"]
        message = (
            "Word export is not included in this plan."
            if market == "global" else
            "当前方案不包含 Word 导出。"
        ) if body.format == "docx" else (
            "PDF export is not included in this plan."
            if market == "global" else
            "当前方案不包含 PDF 导出。"
        )
        raise HTTPException(status_code=403, detail={"error": "EXPORT_FORMAT_NOT_INCLUDED", "message": message})
    try:
        await assert_report_quota(user_id, db)
    except QuotaExceeded as error:
        market = record["market"]
        if market == "global":
            message = f"You have used this month's report exports ({error.limit}). This is not an extra AI answer."
        else:
            message = f"本月报告导出次数已用完（{error.limit} 次）。这不是额外的 AI 回答次数。"
        raise HTTPException(status_code=429, detail={"error": "REPORT_QUOTA_EXCEEDED", "message": message, "limit": error.limit}) from error
    payload = render_answer_file(record, body.format)
    await consume_report_quota(user, db)
    ext = body.format
    mime = "application/pdf" if ext == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    filename = f"answer-{answer_id}.{ext}"
    return StreamingResponse(io.BytesIO(payload), media_type=mime, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/chat-json")
async def chat_json(
    body: MobileChatRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Authenticated non-streaming chat response for mobile clients."""
    market = await _market_for_user(user_id, db)
    blocked = blocked_model_text(body.message, market)
    if blocked:
        evidence = _evidence_for("", [], market)
        user = await db.scalar(select(User).where(User.id == user_id))
        stored = _remember_answer(user, market, blocked, [], {"blocked": "bottom_line"}) if user is not None else {}
        return {"message": blocked, "ai_metadata": {"blocked": "bottom_line", "model_called": False}, "evidence": evidence, "sources": [], **stored}
    try:
        user = await assert_ai_quota(user_id, db)
    except QuotaExceeded as error:
        raise HTTPException(status_code=429, detail=_quota_detail(error, market)) from error
    try:
        assert_product_budget(user_id, market)
        hits = _retrieve(body.message, market)
        defined = grounding.definition_reply(body.message, market) if not hits else None
        if defined:
            evidence = _evidence_for(defined, [], market)
            stored = _remember_answer(user, market, defined, [], {"stand_in": "glossary", "model_called": False})
            return {
                "message": defined,
                "ai_metadata": {"stand_in": "glossary", "model_called": False},
                "evidence": evidence,
                "sources": [],
                "grounding": _grounding([], "definition"),
                **stored,
            }
        if not hits and grounding.is_policy_question(body.message):
            payload = _no_source_payload(market, body.style, body.message, getattr(user, "country", None))
            stored = _remember_answer(user, market, payload["message"], [], {"stand_in": "no_source", "model_called": False})
            return {**payload, "sources": [], **stored}
        prompt = _grounded_prompt(SYSTEM_PROMPT if market == "global" else CN_SYSTEM_PROMPT, hits, market, body.style, query=body.message)
        try:
            result = await ai_assistant.chat_openai_with_metadata(body.message, prompt, market=market)
        except RuntimeError as error:
            if "not configured" not in str(error).lower():
                raise
            message, evidence, expired = _library_stand_in(body.message, hits, market, body.style)
            meta = {"stand_in": "library_only", "model_called": False, "provider": None, "model": None}
            stored = _remember_answer(user, market, message, evidence.get("sources") or [], meta)
            return {
                "message": message,
                "ai_metadata": meta,
                "evidence": evidence,
                "sources": evidence.get("sources", []),
                "structured": _structured(message, hits, market, body.style),
                "grounding": _grounding(hits),
                "time_check": {"today": _today().isoformat(), "expired_dates": expired},
                **stored,
            }
    except BudgetExceeded as error:
        raise HTTPException(status_code=429, detail={"error": "PRODUCT_BUDGET_EXCEEDED", "message": public_message("E_QUOTA", market)}) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=_ai_unavailable(market)) from error
    await consume_ai_quota(user, db)
    _charge_cn(user_id, market)
    message = _scrub_citations(enforce_bottom_line(result["content"], market=market), len(hits))
    structured = _structured(_lead_with_reverification(message, body.message, market, bool(hits), hits=hits), hits, market, body.style)
    evidence = _evidence_for(message, hits, market)
    message, expired = _finish_answer(message, hits, market, query=body.message)
    stored = _remember_answer(user, market, message, evidence.get("sources") or [], result["metadata"] or {})
    return {
        "message": message,
        "ai_metadata": result["metadata"],
        "evidence": evidence,
        "sources": evidence.get("sources", []),
        "structured": structured,
        "grounding": _grounding(hits),
        "time_check": {"today": _today().isoformat(), "expired_dates": expired},
        **stored,
    }


@router.post("/analyze")
async def analyze(
    query: str,
    context: dict,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get AI analysis of renewable energy data."""
    market = await _market_for_user(user_id, db)
    blocked = blocked_model_text(query, market)
    if blocked:
        return {"analysis": blocked, "ai_metadata": {"blocked": "bottom_line", "model_called": False}, "evidence": _evidence_for("", [], market)}
    try:
        user = await assert_ai_quota(user_id, db)
    except QuotaExceeded as error:
        raise HTTPException(status_code=429, detail=_quota_detail(error, market)) from error
    try:
        assert_product_budget(user_id, market)
        hits = _retrieve(query, market)
        defined = grounding.definition_reply(query, market) if not hits else None
        if defined:
            return {"analysis": defined, "ai_metadata": {"stand_in": "glossary", "model_called": False},
                    "evidence": _evidence_for(defined, [], market), "grounding": _grounding([], "definition")}
        if not hits and grounding.is_policy_question(query):
            reply = _lead_with_reverification(grounding.no_source_reply(market, query, getattr(user, "country", None)), query, market, has_other=False)
            return {"analysis": reply, "ai_metadata": {"grounding": "no_source", "model_called": False},
                    "evidence": _evidence_for("", [], market), "grounding": _grounding([], "no_source_refused")}
        prompt = _grounded_prompt(SYSTEM_PROMPT if market == "global" else CN_SYSTEM_PROMPT, hits, market, query=query)
        result = await ai_assistant.chat_openai_with_metadata(query, prompt, market=market)
    except BudgetExceeded as error:
        raise HTTPException(status_code=429, detail={"error": "PRODUCT_BUDGET_EXCEEDED", "message": public_message("E_QUOTA", market)}) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=_ai_unavailable(market)) from error
    await consume_ai_quota(user, db)
    _charge_cn(user_id, market)
    analysis, expired = _finish_answer(enforce_bottom_line(result["content"], market=market), hits, market, query=query)
    return {
        "analysis": analysis,
        "ai_metadata": result["metadata"],
        "evidence": _evidence_for(result["content"], hits, market),
        "grounding": _grounding(hits),
        "time_check": {"today": _today().isoformat(), "expired_dates": expired},
    }


@router.get("/suggestions/{project_id}")
async def get_suggestions(
    project_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """Get AI recommendations for project optimization based on real project data."""
    from app.models.database import Project, ResourceAssessment, FinancialModel

    # Verify project belongs to user
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    suggestions = []

    # Get latest resource assessment
    res_result = await db.execute(
        select(ResourceAssessment)
        .where(ResourceAssessment.project_id == project_id)
        .order_by(ResourceAssessment.created_at.desc())
        .limit(1)
    )
    assessment = res_result.scalar_one_or_none()

    # Get latest financial model
    fin_result = await db.execute(
        select(FinancialModel)
        .where(FinancialModel.project_id == project_id)
        .order_by(FinancialModel.created_at.desc())
        .limit(1)
    )
    fin_model = fin_result.scalar_one_or_none()

    tech = project.technology or "solar"

    # Base suggestions from project type
    if tech == "solar":
        suggestions.append({
            "category": "Resource",
            "title": "Assess solar resource quality",
            "description": "Run a solar resource assessment to determine GHI and optimal tilt angle."
                if not assessment else
                f"GHI of {assessment.ghi:.0f} kWh/m²/yr detected. "
                f"Optimal tilt: {assessment.optimal_tilt or 'calculate'}° for this location.",
            "priority": "high" if (not assessment or (assessment.score or 0) < 70) else "medium",
        })
        if project.capacity_mw and project.capacity_mw < 10:
            suggestions.append({
                "category": "Economics",
                "title": "Consider scaling up for better economics",
                "description": f"Projects under 10 MW often have higher LCOE. "
                    f"Current size: {project.capacity_mw} MW. "
                    f"Consider bundling with nearby sites for economies of scale.",
                "priority": "medium",
            })
        if fin_model:
            if fin_model.lcoe and fin_model.lcoe > 0.08:
                suggestions.append({
                    "category": "Finance",
                    "title": "LCOE is above market average",
                    "description": f"Current LCOE: ${fin_model.lcoe:.3f}/kWh. "
                        f"Target for competitive projects: <$0.05/kWh. "
                        f"Review CAPEX assumptions and explore ITC or PBI incentives.",
                    "priority": "high",
                })
            if fin_model.irr and fin_model.irr < 8:
                suggestions.append({
                    "category": "Finance",
                    "title": "IRR below weighted average cost of capital",
                    "description": f"IRR of {fin_model.irr:.1f}% may not meet typical equity return thresholds (10-12%). "
                        f"Consider PPA price negotiation or CAPEX reduction via module/inverter procurement optimization.",
                    "priority": "high",
                })
            if fin_model.payback_years and fin_model.payback_years > 10:
                suggestions.append({
                    "category": "Finance",
                    "title": "Extended payback period",
                    "description": f"Payback of {fin_model.payback_years:.1f} years. "
                        f"Shorten by exploring accelerated depreciation (MACRS), ITC stacking, or revenue stacking with storage.",
                    "priority": "medium",
                })

    elif tech == "wind":
        suggestions.append({
            "category": "Resource",
            "title": "Assess wind resource quality",
            "description": "Run a wind resource assessment to determine mean wind speed and turbulence intensity."
                if not assessment else
                f"Wind power density: {assessment.wind_power_density or 'N/A'} W/m². "
                f"Resource class: {assessment.resource_class or 'N/A'}.",
            "priority": "high" if not assessment else "medium",
        })
        if fin_model and fin_model.irr and fin_model.irr < 8:
            suggestions.append({
                "category": "Finance",
                "title": "Wind project IRR below typical thresholds",
                "description": f"IRR of {fin_model.irr:.1f}%. "
                    f"Consider tax equity monetization, PTC extension, or repowering with higher-capacity turbines.",
                "priority": "high",
            })

    # Universal suggestions
    if project.location and not (project.latitude and project.longitude):
        suggestions.append({
            "category": "Data",
            "title": "Add precise coordinates",
            "description": "Adding lat/lng enables satellite-based resource analysis and precise yield modeling.",
            "priority": "medium",
        })

    if not fin_model:
        suggestions.append({
            "category": "Finance",
            "title": "Run financial modeling",
            "description": "Build a financial model to assess IRR, NPV, LCOE and sensitivity to key variables.",
            "priority": "high",
        })

    # Storage suggestion for any project >20MW
    if project.capacity_mw and project.capacity_mw >= 20:
        suggestions.append({
            "category": "Storage",
            "title": "Consider battery storage integration",
            "description": "Projects ≥20 MW may benefit from co-located BESS for frequency regulation, "
                "energy arbitrage, and IRA investment tax credit stacking (ITC + standalone BESS credit).",
            "priority": "medium",
        })

    return {
        "project_id": project_id,
        "project_name": project.name,
        "technology": tech,
        "suggestions": suggestions,
    }


class AskRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    market: str = "cn"
    style: Optional[str] = Field(default=None, pattern="^(plain|pro)$")


@router.post("/ask")
async def ask(
    body: AskRequest,
    request: Request,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """检索优先的问答。未配置国内模型时只返回已收录来源，不外呼。"""
    market = "global" if (body.market == "global" or (request.headers.get("x-app-market") or request.headers.get("x-market") or "").strip().lower() in ("global", "intl", "international", "en")) else "cn"
    blocked = blocked_model_text(body.query, market)
    if blocked:
        return {"answer": blocked, "sources": [], "model": None,
                "ai_metadata": {"blocked": "safety" if blocked != (NOTICE_EN if market == "global" else NOTICE_ZH) else "bottom_line", "model_called": False},
                "structured": _structured(blocked, [], market, body.style)}
    user = None
    if db is not None:
        try:
            user = await assert_ai_quota(user_id, db)
        except QuotaExceeded as error:
            raise HTTPException(status_code=429, detail=_quota_detail(error, market)) from error
    hits = _retrieve(body.query, market)
    defined = grounding.definition_reply(body.query, market) if not blocked and not hits else None
    if defined:
        return {"answer": defined, "sources": [], "model": None,
                "ai_metadata": {"stand_in": "glossary", "model_called": False},
                "grounding": _grounding([], "definition")}
    if not hits and grounding.is_policy_question(body.query):
        payload = _no_source_payload(market, body.style, body.query)
        return {"answer": payload["message"], "sources": [], "model": None, "structured": payload["structured"],
                "grounding": payload["grounding"]}
    if not _llm_configured() and market != "global":
        # 核19（2026-11-23）：国内版 /ask 与 /chat-json 用同一份无模型回答（_library_stand_in），
        # 都带「核验状态」尾注、grounding 和 time_check。国际版保持原样（TODO：另行统一）。
        shown, evidence, expired = _library_stand_in(body.query, hits, market, body.style)
        return {"answer": shown, "sources": evidence.get("sources", []), "model": None,
                "structured": _structured(shown, hits, market, body.style), "grounding": _grounding(hits),
                "time_check": {"today": _today().isoformat(), "expired_dates": expired}}
    if not _llm_configured():
        if not hits:
            answer = "本库尚未收录相关资料。" if market != "global" else "No data available in the source library."
        else:
            answer = "\n".join(
                f"[S{i}] {hit.title}（{' '.join(date_lines(hit.metadata or {}, 'en' if market == 'global' else 'zh')) or (hit.metadata or {}).get('year') or ''}）"
                for i, hit in enumerate(hits, 1)
            )
        answer = _lead_with_reverification(answer, body.query, market, has_other=bool(hits), hits=hits)
        return {"answer": answer, "sources": _evidence_for(answer, hits, market).get("sources", []), "model": None,
                "structured": _structured(answer, hits, market, body.style)}
    try:
        assert_product_budget(user_id, market)
        prompt = _grounded_prompt(SYSTEM_PROMPT if market == "global" else CN_SYSTEM_PROMPT, hits, market, body.style, query=body.query)
        result = await ai_assistant.chat_openai_with_metadata(body.query, prompt, market=market)
    except BudgetExceeded as error:
        raise HTTPException(status_code=429, detail={"error": "PRODUCT_BUDGET_EXCEEDED", "message": public_message("E_QUOTA", market)}) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=_ai_unavailable(market)) from error
    if user is not None and db is not None:
        await consume_ai_quota(user, db)
    _charge_cn(user_id, market)
    answer = _scrub_citations(enforce_bottom_line(result["content"], market=market), len(hits))
    structured = _structured(_lead_with_reverification(answer, body.query, market, bool(hits), hits=hits), hits, market, body.style)
    shown, expired = _finish_answer(answer, hits, market, query=body.query)
    return {"answer": shown, "sources": _evidence_for(answer, hits, market).get("sources", []), "model": result["metadata"],
            "structured": structured, "grounding": _grounding(hits),
            "time_check": {"today": _today().isoformat(), "expired_dates": expired}}
