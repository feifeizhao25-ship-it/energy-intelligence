"""朗读前清洗 Markdown 与角标，避免把符号读出来。"""
from __future__ import annotations

import re

_FENCE = re.compile(r"```[\s\S]*?```")
_IMAGE = re.compile(r"!\[[^\]]*]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]+)]\([^)]*\)")
_URL = re.compile(r"https?://[^\s，。；）)]+")
_CITE = re.compile(r"\s*\[(\d{1,2})]")
_HEADING = re.compile(r"^#{1,6}\s+", re.M)
_MARKS = re.compile(r"[*_~>#`]")
_SPACE = re.compile(r"\s+")


def speakable_text(raw: str) -> str:
    text = raw or ""
    text = _FENCE.sub(" ", text)
    text = _IMAGE.sub(" ", text)
    text = _LINK.sub(r"\1", text)
    text = _URL.sub("（网址见屏幕）", text)
    text = _CITE.sub("", text)
    text = _HEADING.sub("", text)
    text = _MARKS.sub("", text)
    return _SPACE.sub(" ", text).strip()
