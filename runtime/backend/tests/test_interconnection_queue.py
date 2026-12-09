"""The interconnection queue stays empty until a feed is connected."""
from pathlib import Path

from app.services.interconnection_queue import QUEUE_NOTE, interconnection_queue


def test_queue_lists_no_position():
    body = interconnection_queue()
    assert body["connected"] is False
    assert body["items"] == []
    assert body["note"] == QUEUE_NOTE
    assert not any(ch.isdigit() for ch in QUEUE_NOTE)
    main = Path(__file__).resolve().parents[1].joinpath("app/main.py").read_text(encoding="utf-8")
    assert "v1_interconnection.router" in main
