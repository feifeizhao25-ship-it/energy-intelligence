"""Public RAG refresh status. Snapshots are not written into the knowledge base."""

NOTE_EN = "Snapshots stay pending review. Nothing was written into the knowledge base. No reviewer is recorded."
NOTE_ZH = "快照保持待审核。没有写入知识库。没有审核人。"


def public_refresh_status(report: dict | None, english: bool = True) -> dict:
    body = report or {}
    counts = body.get("counts") if isinstance(body.get("counts"), dict) else {}
    needed = body.get("refresh_needed") if isinstance(body.get("refresh_needed"), list) else []
    return {
        "generated_at": body.get("generated_at"),
        "total": body.get("total") or 0,
        "counts": counts,
        "refresh_needed_count": len(needed),
        "reviewer": None,
        "written_to_corpus": False,
        "note": NOTE_EN if english else NOTE_ZH,
    }
