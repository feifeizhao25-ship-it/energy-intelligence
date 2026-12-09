"""Automatic RAG supplement stays off. Nothing is written and no reviewer is recorded."""

NOTE_EN = "Automatic supplement is off. Nothing was written into the knowledge base. No reviewer is recorded."
NOTE_ZH = "自动补充保持关闭。没有写入知识库。没有审核人。"


def public_supplement_status(english: bool = True) -> dict:
    return {
        "automatic": False,
        "written_to_corpus": False,
        "reviewer": None,
        "review_status": "pending review" if english else "待审核",
        "note": NOTE_EN if english else NOTE_ZH,
    }
