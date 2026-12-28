"""
RAG retrieval service — registry-driven provenance & freshness metadata.

恢复说明：原文件只剩国家/地区识别片段。这里重建为一个小型语料检索服务：
语料由 ``rag_sources.SourceRegistry``（``后端/data/rag_sources.json``）驱动，
每条命中带 year / last_verified_at / freshness_status / verification 元数据，
global 市场只返回英文文档（禁止未翻译中文泄漏到国际版）。
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from datetime import date

from app.services.policy_term import valid_until
from typing import Dict, List, Optional

from app.services.citation_record import is_blocked_from_retrieval
from app.services.policy_aliases import ALIAS_GROUPS, STOPWORDS, alias_score
from app.services.rag_sources import SourceRegistry, verification_status


class StalePolicyError(Exception):
    """过期政策语料被用于结论生成时抛出（fail-closed）。"""

    def __init__(self, source_ids: List[str]) -> None:
        self.source_ids = list(source_ids)
        super().__init__(
            "政策类语料已过期（stale），不得进入测算引用: "
            + ", ".join(self.source_ids)
        )


_OVERSEAS_QUERY_MARKERS = ("美国", "海外", "境外", "IEC", "IEEE", "NREL", "EIA", "ITC", "PR")


def query_allows_overseas(query: str) -> bool:
    """国内问答默认不检索海外条目。点名海外地区或已登记的国际标准指标时例外。"""
    text = query or ""
    upper = text.upper()
    if any(marker in text for marker in ("美国", "海外", "境外")):
        return True
    return any(marker in upper for marker in ("IEC", "IEEE", "NREL", "EIA", "ITC", "PR"))


def assert_no_stale_policy(hits: List["RAGHit"]) -> None:
    """Fail-closed 守卫：命中中存在 stale 政策类语料时抛出 StalePolicyError。

    生成测算引用前必须调用；过期政策只能触发重新核验，
    不能静默进入结果。
    """
    stale = [
        hit.source_id
        for hit in hits
        if hit.metadata.get("type") == "policy"
        and hit.metadata.get("freshness_status") == "stale"
    ]
    if stale:
        raise StalePolicyError(stale)


@dataclass
class RAGHit:
    source_id: str
    title: str
    content: str
    score: float
    metadata: Dict = field(default_factory=dict)


@dataclass
class RAGResult:
    hits: List[RAGHit]


_COUNTRY_MAP = {
    "china": "cn", "中国": "cn", "prc": "cn",
    "united states": "us", "usa": "us", "america": "us", "美国": "us",
    "germany": "de", "德国": "de",
    "japan": "jp", "日本": "jp",
}


def _detect_countries(query: str, market: str = "") -> set:
    """只从查询词识别国家。市场参数不再自动补国家，避免把未写适用范围的文档收进来。"""
    text = (query or "").lower()
    countries = set()
    for token, code in _COUNTRY_MAP.items():
        if re.search(r"[\u4e00-\u9fff]", token):
            if token in text:
                countries.add(code)
        elif re.search(rf"\b{re.escape(token)}\b", text):
            countries.add(code)
    if re.search(r"\bunited states\b", text):
        countries.add("us")
    return countries


def _explicitly_expired(doc: Dict, today: date) -> bool:
    """只认登记为失效或有效期已过的文件。复核窗口过期但状态仍是现行的，不在这里。"""
    if str(doc.get("status") or "") == "失效":
        return True
    expiry = str(doc.get("expiry_date") or doc.get("expiry") or "").strip()
    return bool(expiry) and expiry < today.isoformat()


def _successor_refs(doc: Dict, by_id: Dict[str, Dict], today: date) -> List[dict]:
    found: List[dict] = []
    successor_id = doc.get("superseded_by")
    successor = by_id.get(successor_id) if successor_id else None
    if successor and not _explicitly_expired(successor, today):
        found.append({
            "source_id": successor.get("source_id"),
            "title": successor.get("title"),
            "doc_number": successor.get("doc_number"),
            "url": successor.get("source_url"),
            "relation": "registered_successor",
        })
    number = str(doc.get("doc_number") or "").strip()
    if number:
        for other in by_id.values():
            if other.get("source_id") == doc.get("source_id") or _explicitly_expired(other, today):
                continue
            blob = f"{other.get('title') or ''} {other.get('content') or ''}"
            if number not in blob:
                continue
            found.append({
                "source_id": other.get("source_id"),
                "title": other.get("title"),
                "doc_number": other.get("doc_number"),
                "url": other.get("source_url"),
                "relation": "cites_expired_number_unconfirmed",
            })
            if len(found) >= 3:
                break
    return found[:3]


def _currently_effective(doc: Dict, today: date) -> bool:
    from app.services.policy_term import is_expired_policy

    return not is_expired_policy(doc, today)


def _retrieval_gate(doc: Dict, *, lang: str, allow_overseas: bool, countries: set,
                    today: date, effective_only: bool) -> bool:
    """Same pre-freshness filters search() uses. A stale-excluded source is one that passes these and is then dropped."""
    overseas = doc.get("jurisdiction") == "海外"
    if overseas and not allow_overseas:
        return False
    if doc["lang"] != lang and not (overseas and allow_overseas):
        return False
    if doc.get("quote_policy") == "withdrawn":
        return False
    if doc.get("type") == "price":
        return False
    if is_blocked_from_retrieval(doc):
        return False
    if effective_only and not _currently_effective(doc, today):
        return False
    source_countries = set(doc.get("countries") or [])
    if countries and source_countries and not (countries & source_countries):
        return False
    if countries and not source_countries and doc.get("applicability_status") != "reviewed":
        return False
    return True


_FOLD = str.maketrans({
    "[": "〔", "]": "〕", "【": "〔", "】": "〕",
    "(": "〔", ")": "〕", "（": "〔", "）": "〕",
    " ": "", "\u3000": "", "\t": "", "\n": "", "\r": "",
})
_BRACKET = r"[\[\]〔〕【】（）()]"


def _fold_number(text: str) -> str:
    return (text or "").translate(_FOLD).lower()


def _trailing_serial(doc_number: str) -> Optional[str]:
    match = re.search(r"(\d+)号$", _fold_number(doc_number))
    return match.group(1) if match else None


def _serial_owners(corpus: List[Dict]) -> Dict[str, List[str]]:
    owners: Dict[str, List[str]] = {}
    for doc in corpus:
        serial = _trailing_serial(str(doc.get("doc_number") or ""))
        if serial:
            owners.setdefault(serial, []).append(str(doc.get("source_id") or ""))
    return owners


def _doc_number_span(query: str, doc_number: str) -> Optional[tuple]:
    """Span of this document number in the query, brackets and spacing aside. None when it is not named."""
    raw = (doc_number or "").strip()
    if len(_fold_number(raw)) < 8:
        return None
    pieces = []
    for char in raw:
        if char.isspace():
            continue
        pieces.append(_BRACKET if char in "[]〔〕【】（）()" else re.escape(char))
    if not pieces:
        return None
    pattern = r"\s*".join(pieces)
    if raw[-1].isdigit():
        pattern += r"(?!\d)"
    match = re.search(pattern, query or "", re.I)
    if not match:
        return None
    return match.start(), match.group(0)


def _doc_number_spans(query: str, doc_number: str) -> List[tuple]:
    raw = (doc_number or "").strip()
    words = raw.split()
    spans = []
    if not words:
        return spans
    for index in range(len(words)):
        span = _doc_number_span(query, " ".join(words[index:]))
        if span:
            spans.append(span)
    return spans


def _serial_span(query: str, serial: str) -> Optional[tuple]:
    match = re.search(rf"(?<!\d){re.escape(serial)}(?!\d)\s*号(?:文|文件|通知)?", query or "")
    if not match:
        return None
    return match.start(), re.sub(r"\s+", "", match.group(0))


def _issuer_prefix(doc_number: str) -> str:
    folded = _fold_number(doc_number)
    folded = re.sub(r"〔?\d{4}〕?\d+号$", "", folded)
    return re.sub(r"\d+号$", "", folded)


def _serial_names_doc(query: str, doc: Dict, owners: Dict[str, List[str]]) -> Optional[tuple]:
    """Short alias such as 136号文. A shared serial also needs the issuer prefix, so 42号 does not name every 42号 file."""
    serial = _trailing_serial(str(doc.get("doc_number") or ""))
    if not serial:
        return None
    span = _serial_span(query, serial)
    if not span:
        return None
    owner_ids = owners.get(serial) or []
    source_id = str(doc.get("source_id") or "")
    if len([item for item in owner_ids if item]) <= 1:
        return span
    prefix = _issuer_prefix(str(doc.get("doc_number") or ""))
    if len(prefix) >= 2 and prefix in _fold_number(query):
        return span
    return None


def _alias_spans(query: str, doc: Dict) -> List[tuple]:
    """English alias spellings, matched against the document's own title, number, and version — not a citation inside another file."""
    identity = " ".join(str(doc.get(key) or "") for key in ("title", "doc_number", "version"))
    tokens = tokenize(identity)
    spans = []
    for _name, (spellings, doc_tokens) in ALIAS_GROUPS.items():
        if not (doc_tokens & tokens):
            continue
        for spelling in spellings:
            parts = [part for part in spelling.split() if part]
            if not parts:
                continue
            pattern = r"(?<![A-Za-z0-9])" + r"\s+".join(re.escape(part) for part in parts) + r"(?![A-Za-z0-9])"
            match = re.search(pattern, query or "", re.I)
            if match:
                spans.append((match.start(), match.group(0)))
    return spans


def name_in_query(query: str, doc: Dict, owners: Dict[str, List[str]]) -> Optional[str]:
    """The phrase the query uses for this source, or None. The phrase is taken from the query, not from source_id.

    A document number or short 号文 alias wins over a broader concept alias (OBBBA, beginning of construction)
    when the query contains both, so another file is not addressed by the concept name.
    """
    spans: List[tuple] = []
    for field in ("doc_number", "version"):
        spans.extend(_doc_number_spans(query, str(doc.get(field) or "")))
    serial = _serial_names_doc(query, doc, owners)
    if serial:
        spans.append(serial)
    if not spans:
        spans = _alias_spans(query, doc)
    if not spans:
        return None
    spans.sort(key=lambda item: (-len(item[1]), item[0]))
    return spans[0][1].strip()


_LATIN_RE = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")
_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")


# 词面重合低于这个值的条目不算相关。0.35 与问答接口的 MIN_SOURCE_RELEVANCE 一致，
# 可用环境变量 RAG_MIN_RELEVANCE 覆盖（0 到 1）。
DEFAULT_MIN_RELEVANCE = 0.35
_STANDARD_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])"
    r"((?:GB|NB|DL)\s*/\s*[A-Za-z]|GB|NB|DL|IEC|IEEE|ISO)"
    r"\s*"
    r"(\d+(?:\.\d+)?)"
    r"(?!\d)"
)


def min_relevance() -> float:
    raw = os.environ.get("RAG_MIN_RELEVANCE", "").strip()
    if not raw:
        return DEFAULT_MIN_RELEVANCE
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_MIN_RELEVANCE
    if value < 0 or value > 1:
        return DEFAULT_MIN_RELEVANCE
    return value


# 词面重合只数共同的字和双字，“光伏”“电站”“成本”这类人人都有的词也算一分，
# 于是“2031 年火星光伏电站的度电成本”能和不相干的通知凑到 0.48。这里再按全库文档频率加权：
# 语料里从没出现过的词（火星、月球、烤鸭）权重最大，问句的主题词一个都对不上时，加权覆盖率就很低。
# 问法里的虚词（“怎么”“是多少”“现在是怎么定的”拆出来的“么定”“是怎”）在政策原文里几乎不出现，按文档频率算权重最大，
# 会把真实用户的口语问法挤掉；含这些字的中文词不参与加权（_QUESTION_CHARS）。
# 0.42 用 data/eval 下黄金集、留出集、out_of_corpus_v1.jsonl 和 2026-11-21 补的 chat_realistic_v1（库内 70 / 近领域库外 30 / 无关 20）调出。
# 问句点名了库里任何一份文件（标准号、文号或“136号文”这类简称）时不受这条限制：它问的就是库里的东西，
# 只是常带“替代”“落款”这类语料外的措辞。可用 RAG_MIN_COVERAGE 覆盖（0 到 1）。
DEFAULT_MIN_COVERAGE = 0.42
# 不含中文的问句（国际版英文问法）维持原来的 0.36：0.42 会挡掉 "solar grid interconnection tax incentive United States" 这类库内英文问法。
DEFAULT_MIN_COVERAGE_NON_CJK = 0.36
_QUESTION_CHARS = frozenset("的吗呢么怎什哪吧啊呀嘛了请问我你是多少几些样")
# 文档频率要有一定规模的库才有意义；测试里注入的两三条样本不做这项检查。RAG_MIN_RELEVANCE=0 时也一并关闭。
MIN_DOCS_FOR_COVERAGE = 50


def min_coverage(query: str | None = None) -> float:
    """加权覆盖率下限。设了 RAG_MIN_COVERAGE 就一律用它；否则中文问句 0.42，不含中文的问句 0.36。"""
    default = DEFAULT_MIN_COVERAGE
    if query is not None and not re.search(r"[\u4e00-\u9fff]", query):
        default = DEFAULT_MIN_COVERAGE_NON_CJK
    raw = os.environ.get("RAG_MIN_COVERAGE", "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    if value < 0 or value > 1:
        return default
    return value


def _doc_text(doc: Dict) -> str:
    return " ".join(str(doc.get(k) or "") for k in ("title", "content", "version", "locator"))


def _is_question_word(token: str) -> bool:
    """含问句虚词的中文字/双字（怎、么、多少、是怎……）。英文、数字不算。"""
    return bool(token) and all("\u4e00" <= c <= "\u9fff" for c in token) and any(c in _QUESTION_CHARS for c in token)


def weighted_coverage(query_tokens: set, doc_tokens: set, df: Dict[str, int], n_docs: int) -> float:
    """问句词按全库逆文档频率加权后，被这条来源覆盖的比例（0 到 1）。"""
    if not query_tokens:
        return 0.0
    total = 0.0
    got = 0.0
    for token in query_tokens:
        if _is_question_word(token):
            continue
        weight = math.log((n_docs + 1) / (df.get(token, 0) + 0.5))
        if weight <= 0:
            continue
        total += weight
        if token in doc_tokens:
            got += weight
    return got / total if total else 1.0


def _standard_stems(text: str) -> set:
    """标准号词干：GB 50797-2012 与 GB 50797 都是 GB50797。年份和分部分号不参与比较。"""
    stems = set()
    for match in _STANDARD_RE.finditer(text or ""):
        prefix = re.sub(r"[\s/]+", "", match.group(1)).upper()
        stems.add(prefix + match.group(2))
    return stems


def standard_number_score(query: str, doc: Dict) -> float:
    """问句里的标准号与条目文号、标题或版本一致时给满分；只在正文里出现时略低。"""
    query_stems = _standard_stems(query)
    if not query_stems:
        return 0.0
    identity = " ".join(str(doc.get(key) or "") for key in ("doc_number", "title", "version"))
    if query_stems & _standard_stems(identity):
        return 1.0
    if query_stems & _standard_stems(str(doc.get("content") or "")):
        return 0.85
    return 0.0


# 问句里出现完整文号时，只许精确命中那一份文件，不能用别的文件顶上。
_CN_DOC_QUERY = re.compile(r"[〔\[（(]\s*\d{4}\s*[〕\]）)]\s*\d+\s*号|第\s*\d+\s*号令")
_PV_MEASURES_ID = "policy-cn-nonum-152179d7"


def _names_a_cn_document(query: str) -> bool:
    return bool(_CN_DOC_QUERY.search(query or ""))


def _distributed_pv_topic(query: str) -> bool:
    text = query or ""
    return "分布式光伏" in text and any(word in text for word in ("备案", "并网", "上网", "绿证"))


def _storage_arbitrage_topic(query: str) -> bool:
    """口语「储能套利」在库内对应新型储能/独立储能政策，原文通常不写「套利」二字。"""
    text = query or ""
    return "储能" in text and any(word in text for word in ("套利", "峰谷价差", "峰谷套利"))


def review_annotation(freshness: str, last_verified_at: str) -> Dict:
    """Fields attached to every hit so clients can label stale records without dropping them."""
    stale = freshness == "stale"
    verified = str(last_verified_at or "").strip()
    label = None
    if stale:
        label = f"待复核 · 上次核验 {verified or '日期未记录'}"
    return {
        "review_label": label,
        "usable_for_conclusion": not stale,
        "conclusion_block_reason": (
            "待复核条目可展示，但不作为正式可研或报告结论依据。" if stale else None
        ),
    }


_BOOK_RE = re.compile(r"《([^》]{4,60})》")
_TRAILING_PAREN_RE = re.compile(r"[（(][^（）()]{1,12}[）)]$")
EXACT_NAME_SCORE = 0.95


def title_names(doc: Dict) -> List[str]:
    """条目标题里书名号中的文件名，去掉末尾的（试行）（征求意见稿）这类括注。"""
    names = []
    for raw in _BOOK_RE.findall(str(doc.get("title") or "")):
        core = _TRAILING_PAREN_RE.sub("", raw.strip())
        if len(core) >= 6:
            names.append(core)
    return names


def exact_name_match(query: str, doc: Dict, owners: Dict[str, List[str]]) -> bool:
    """核10：问句点名了这份文件——文号（含「688号文」这类简称）或标题书名号里的文件名原样出现在问句里。"""
    if name_in_query(query, doc, owners) and (
        _doc_number_spans(query, str(doc.get("doc_number") or "")) or _serial_names_doc(query, doc, owners)
    ):
        return True
    q = re.sub(r"\s+", "", query or "")
    return any(name in q for name in title_names(doc))


# 词面同义，不是法律等同。只用来放宽检索，不把两个文件说成同一份。
_CN_SYNONYM_GROUPS = (
    ("光伏", "太阳能"),
    ("风电", "风力发电"),
    ("绿证", "绿色电力证书"),
    ("储能", "电化学储能"),
)
_CLAUSE_IN_QUERY = re.compile(r"第\s*[0-9一二三四五六七八九十百零〇两]+\s*条")


def synonym_tokens(query: str) -> set:
    """问句用了同组里的一种写法时，补上同组其他写法的分词。"""
    text = query or ""
    extra: set = set()
    for group in _CN_SYNONYM_GROUPS:
        if any(word in text for word in group):
            for word in group:
                if word not in text:
                    extra |= tokenize(word)
    return extra


def _attach_clauses(hit: "RAGHit", query: str) -> None:
    """把已入库正文按「第X条」切开，挂到命中上。不补写资料库里没有的条文。"""
    from app.services.policy_diff import split_clauses

    clauses = [c for c in split_clauses(hit.content or "") if str(c.get("key") or "").startswith("第")]
    hit.metadata["clauses"] = [
        {"key": c["key"], "excerpt": (c.get("body") or "")[:180]}
        for c in clauses[:12]
    ]
    named = _CLAUSE_IN_QUERY.search(query or "")
    if not named:
        return
    wanted = re.sub(r"\s+", "", named.group(0))
    for clause in clauses:
        key = re.sub(r"\s+", "", str(clause.get("key") or ""))
        if key.startswith(wanted):
            hit.metadata["matched_clause"] = {
                "key": clause["key"],
                "excerpt": (clause.get("body") or "")[:400],
            }
            break


def tokenize(text: str) -> set:
    """中英混合分词：英文/数字按词，中文按字 unigram + bigram。

    旧实现用 ``[\u4e00-\u9fff]+`` 把整句中文当一个 token，中文查询几乎永远零重合。
    这里不引入 jieba 依赖，用字 n-gram，对短政策标题足够稳健。
    """
    lowered = (text or "").lower()
    tokens = set(_LATIN_RE.findall(lowered))
    for run in _CJK_RUN_RE.findall(lowered):
        tokens.update(run)  # unigram
        tokens.update(run[i:i + 2] for i in range(len(run) - 1))  # bigram
    return tokens


class RAGService:
    """小型语料检索：按市场语言过滤 + 词面重合度排序。

    不传 ``corpus`` 时从来源注册表（后端/data/rag_sources.json）加载；
    传入 ``corpus`` 时保持旧的构造兼容（测试可注入伪造条目）。
    """

    def __init__(self, corpus: Optional[List[Dict]] = None,
                 registry: Optional[SourceRegistry] = None) -> None:
        if corpus is not None:
            self._corpus = list(corpus)
            self._registry = registry
        else:
            self._registry = registry or SourceRegistry.from_file()
            self._corpus = self._registry.sources

    def _document_frequency(self):
        """全库（不分市场、不分新旧）每个词出现在几条来源里。只算一次。"""
        cached = self.__dict__.get("_df_cache")
        if cached is None or cached[1] != len(self._corpus):
            df: Dict[str, int] = {}
            for doc in self._corpus:
                for token in tokenize(_doc_text(doc)):
                    df[token] = df.get(token, 0) + 1
            cached = (df, len(self._corpus))
            self.__dict__["_df_cache"] = cached
        return cached

    def search(
        self,
        query: str,
        top_k: int = 5,
        market: str = "cn",
        exclude_stale: bool = True,
        effective_only: bool = True,
        include_stale: bool = False,
        apply_coverage_floor: bool = True,
    ) -> RAGResult:
        """apply_coverage_floor=False 只给向量补召回取「不设加权覆盖率下限」的词面候选用（见 vector_rescue）；默认保持原行为。"""
        if include_stale:
            exclude_stale = False
        if top_k <= 0:
            return RAGResult(hits=[])
        lang = "cn" if market == "cn" else "en"
        allow_overseas = market != "cn" or query_allows_overseas(query)
        countries = _detect_countries(query, market)
        # Filler words (what, is, the, of ...) are in every document; counting them made "what is the capital of France"
        # score 0.5 against a US tax-credit page. Only content words are scored.
        base_tokens = tokenize(query) - STOPWORDS
        extra_tokens = synonym_tokens(query)
        query_tokens = base_tokens | extra_tokens
        if not query_tokens:
            return RAGResult(hits=[])
        today = date.today()
        retrieved_at = today.isoformat()

        coverage_floor = min_coverage(query) if len(self._corpus) >= MIN_DOCS_FOR_COVERAGE and min_relevance() > 0 else 0.0
        names_registered = None  # 问句是否点名了库里任何一份文件（文号、标准号或简称）
        owners_all = _serial_owners(self._corpus)
        named_document = market == "cn" and _names_a_cn_document(query)
        exact_ids: set = set()
        scored: List[RAGHit] = []
        for doc in self._corpus:
            named_exact = named_document and exact_name_match(query, doc, owners_all)
            if named_document and not named_exact:
                continue
            if not _retrieval_gate(
                doc, lang=lang, allow_overseas=allow_overseas, countries=countries,
                today=today, effective_only=effective_only and not named_exact,
            ):
                continue
            review = doc.get("evidence_status")
            freshness = self._freshness_of(doc, today)
            if exclude_stale and freshness == "stale" and not named_exact:
                continue
            doc_tokens = tokenize(_doc_text(doc))
            plain_overlap = len(base_tokens & doc_tokens)
            score = plain_overlap / max(len(base_tokens) or 1, 1)
            if extra_tokens and (extra_tokens & doc_tokens) and (base_tokens & doc_tokens):
                # 同义词只在问句原词已经对上一些字时加分，并且封顶 0.9，不能压过文号精确命中（0.95）。
                # 不把同义词写进覆盖率：否则“火星光伏”会因为补上的“光伏”抬过 0.42。
                boosted = len((base_tokens | extra_tokens) & doc_tokens) / max(len(base_tokens) or len(extra_tokens), 1)
                score = max(score, min(boosted, 0.9))
            alias = alias_score(query, doc_tokens)
            if alias is not None and alias > score:
                score = alias
            numbered = standard_number_score(query, doc)
            # 核10：文号或书名号文件名精确出现在问句里，至少给 0.95，同分时排在前面
            if exact_name_match(query, doc, owners_all):
                exact_ids.add(doc["source_id"])
                numbered = max(numbered, EXACT_NAME_SCORE)
            if numbered > score:
                score = numbered
            elif len(base_tokens & doc_tokens) < 2 and len(base_tokens) > 1:
                continue  # one stray shared word ("work" in "Physical Work Test" vs "how does IRR work") is not a match
            if score <= 0 or score < min_relevance():
                continue
            if numbered < 0.85 and coverage_floor > 0 and apply_coverage_floor:
                df, n_docs = self._document_frequency()
                if weighted_coverage(base_tokens, doc_tokens, df, n_docs) < coverage_floor:
                    if names_registered is None:
                        owners = _serial_owners(self._corpus)
                        names_registered = any(name_in_query(query, other, owners) for other in self._corpus)
                    if not names_registered:
                        continue  # 问句的主题词这条来源一个都没有，只是“光伏”“成本”这类通用词撞上
            annotation = review_annotation(freshness, str(doc.get("last_verified_at") or ""))
            hit = RAGHit(
                source_id=doc["source_id"],
                title=doc["title"],
                content=doc["content"],
                score=score,
                metadata={
                    "type": doc.get("type"),
                    "year": int(doc["year"]),
                    "authors": doc.get("authors"),
                    "version": doc.get("version"),
                    "published_at": doc.get("published_at"),
                    "publish_date": doc.get("publish_date") or doc.get("issue_date"),
                    "valid_until": (valid_until(doc).isoformat() if valid_until(doc) else None),
                    "date_kind": doc.get("date_kind"),
                    "sign_date": doc.get("sign_date"),
                    "effective_date_stated": doc.get("effective_date_stated"),
                    "effective_date_basis": doc.get("effective_date_basis"),
                    "issuer": doc.get("issuer"),
                    "primary_checked_at": doc.get("primary_checked_at"),
                    "excerpt": doc.get("excerpt"),
                    "locator": doc.get("locator"),
                    "last_verified_at": doc["last_verified_at"],
                    "retrieved_at": retrieved_at,
                    "freshness_status": freshness,
                    "verification": verification_status(doc, self._registry),
                    "source_url": doc.get("source_url"),
                    "source_org": doc.get("source_org"),
                    "license_note": doc.get("license_note"),
                    "market": market,
                    "countries": list(doc.get("countries") or []),
                    "query_countries": sorted(countries),
                    "evidence_status": review or "legacy_unreviewed",
                    "effective_date": doc.get("effective_date"),
                    "expiry": doc.get("expiry") or doc.get("expiry_date"),
                    "expiry_date": doc.get("expiry_date"),
                    "superseded_by": doc.get("superseded_by"),
                    "jurisdiction": doc.get("jurisdiction"),
                    "status": doc.get("status"),
                    "doc_number": doc.get("doc_number"),
                    "key_dates": list(doc.get("key_dates") or []),
                    "review_label": annotation["review_label"],
                    "usable_for_conclusion": annotation["usable_for_conclusion"],
                    "conclusion_block_reason": annotation["conclusion_block_reason"],
                },
            )
            if doc.get("source_id") == _PV_MEASURES_ID:
                hit.metadata["excerpt_limit"] = "资料库正文收录到第六条，第六条之后没有入库。"
            _attach_clauses(hit, query)
            scored.append(hit)

        if market == "cn" and not named_document and _distributed_pv_topic(query):
            if not any(hit.source_id == _PV_MEASURES_ID for hit in scored):
                extra = self.search(
                    "《分布式光伏发电开发建设管理办法》", top_k=1, market="cn",
                    include_stale=include_stale or not exclude_stale,
                    effective_only=effective_only,
                ).hits
                if extra:
                    extra[0].score = max(extra[0].score, EXACT_NAME_SCORE)
                    scored = extra + scored
        if market == "cn" and not named_document and _storage_arbitrage_topic(query) and not scored:
            extra = self.search(
                "新型储能", top_k=max(top_k, 3), market="cn",
                include_stale=include_stale or not exclude_stale,
                effective_only=effective_only,
            ).hits
            scored = extra + scored
        scored.sort(key=lambda h: (h.score, h.source_id in exact_ids), reverse=True)
        return RAGResult(hits=scored[: max(top_k, 0)])

    def named_expired_notices(self, query: str, market: str = "cn") -> List[dict]:
        """点名已失效文号时返回醒目说明和衔接文件。普通检索仍不把失效文当作现行依据。"""
        if market != "cn" or not (query or "").strip():
            return []
        today = date.today()
        owners = _serial_owners(self._corpus)
        by_id = {doc["source_id"]: doc for doc in self._corpus}
        notices: List[dict] = []
        seen = set()
        for doc in self._corpus:
            if doc.get("lang") != "cn" or not _explicitly_expired(doc, today):
                continue
            label = name_in_query(query, doc, owners)
            if not label:
                continue
            key = label.casefold()
            if key in seen:
                continue
            seen.add(key)
            successors = _successor_refs(doc, by_id, today)
            expiry = doc.get("expiry_date") or doc.get("expiry") or ""
            notice = f"该文件已失效：「{label}」"
            if expiry:
                notice += f"（有效期至 {expiry}）"
            notice += "。不得作为现行依据。"
            confirmed = [item for item in successors if item["relation"] == "registered_successor"]
            cited = [item for item in successors if item["relation"] != "registered_successor"]
            if confirmed:
                named = confirmed[0].get("doc_number") or confirmed[0].get("title")
                notice += f"资料库登记的衔接文件：{named}。"
            else:
                notice += "资料库尚未登记经人工确认的替代文件。"
                if cited:
                    bits = "、".join(item.get("doc_number") or item.get("title") or "" for item in cited)
                    notice += f"库内引用了该文号、且未标记失效的文件（衔接关系未经人工确认）：{bits}。"
            notices.append({
                "label": label,
                "source_id": doc["source_id"],
                "title": doc.get("title"),
                "doc_number": doc.get("doc_number"),
                "status": "已失效",
                "expiry_date": expiry or None,
                "url": doc.get("source_url"),
                "notice": notice,
                "successors": successors,
            })
        return notices

    def named_stale_labels(self, query: str, market: str = "cn") -> List[str]:
        """Phrases in the query that name a source past its review window.

        Callers that still pass exclude_stale=True drop that source from hits. Domestic Q&A
        retrieval keeps the source and labels it 待复核. The label is the wording in the query
        (a document number or alias), not the registry id. Uses the same wall clock as search().
        """
        if not (query or "").strip():
            return []
        lang = "cn" if market == "cn" else "en"
        allow_overseas = market != "cn" or query_allows_overseas(query)
        countries = _detect_countries(query, market)
        today = date.today()
        owners = _serial_owners(self._corpus)
        found: List[tuple] = []
        seen = set()
        for doc in self._corpus:
            if not _retrieval_gate(
                doc, lang=lang, allow_overseas=allow_overseas, countries=countries,
                today=today, effective_only=True,
            ):
                continue
            if self._freshness_of(doc, today) != "stale":
                continue
            label = name_in_query(query, doc, owners)
            if not label:
                continue
            key = label.casefold()
            if key in seen:
                continue
            seen.add(key)
            position = (query or "").lower().find(label.lower())
            found.append((position if position >= 0 else 10**9, label))
        found.sort()
        return [label for _position, label in found]

    def hybrid_search(self, query: str, top_k: int = 8, vector_scores: dict | None = None) -> dict:
        """词面结果再与向量分混合。不改变 search 的原有排序。"""
        from app.services.hybrid_retrieval import hybrid_scores, rerank

        base = self.search(query, top_k=max(top_k, 8))
        docs = [
            {
                "source_id": hit.source_id,
                "content": hit.content,
                "doc_number": (hit.metadata or {}).get("doc_number"),
                "issuer": (hit.metadata or {}).get("source_org"),
                "evidence_status": (hit.metadata or {}).get("evidence_status"),
            }
            for hit in base.hits
        ]
        rows = hybrid_scores(query, docs, vector_scores)
        ranked = rerank(query, rows)
        ranked["rows"] = ranked["rows"][:top_k]
        return ranked

    def _freshness_of(self, doc: Dict, today: Optional[date] = None) -> str:
        # Same instant search() already took from the wall clock. Callers that
        # omit it still resolve "now" inside freshness_status.
        if self._registry is not None:
            return self._registry.freshness_of(doc, today=today)
        # 注入 corpus 且未给注册表时，按条目自带周期（缺省 365 天）计算
        from app.services.rag_sources import freshness_status
        return freshness_status(
            doc.get("last_verified_at", ""),
            int(doc.get("verify_interval_days", 365)),
            today=today,
        )
