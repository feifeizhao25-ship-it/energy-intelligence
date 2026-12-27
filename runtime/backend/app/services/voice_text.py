"""朗读前清洗 Markdown 与角标，避免把符号读出来。"""
from __future__ import annotations

_MAX_CHARS = 4000
_MARKS = frozenset("*_~>#`")
_URL_STOP = frozenset(" \t\r\n，。；）)")


def speakable_text(raw: str) -> str:
    text = raw or ""
    if len(text) > _MAX_CHARS:
        text = text[:_MAX_CHARS]
    text = _strip_fences(text)
    text = _replace_images_and_links(text)
    text = _replace_urls(text)
    text = _strip_citations(text)
    text = _strip_headings_and_marks(text)
    return " ".join(text.split())


def _strip_fences(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("```", i):
            end = text.find("```", i + 3)
            out.append(" ")
            if end < 0:
                break
            i = end + 3
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _replace_images_and_links(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        image = text.startswith("![", i)
        link = text[i] == "["
        if image or link:
            label_start = i + (2 if image else 1)
            close = text.find("]", label_start)
            if close > label_start and close + 1 < n and text[close + 1] == "(":
                end = text.find(")", close + 2)
                if end > close + 1:
                    out.append(" " if image else text[label_start:close])
                    i = end + 1
                    continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _replace_urls(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text.startswith("http://", i) or text.startswith("https://", i):
            j = i
            while j < n and text[j] not in _URL_STOP:
                j += 1
            out.append("（网址见屏幕）")
            i = j
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _strip_citations(text: str) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "[":
            j = i + 1
            digits = 0
            while j < n and text[j].isdigit() and digits < 2:
                digits += 1
                j += 1
            if digits and j < n and text[j] == "]":
                while out and out[-1].isspace():
                    out.pop()
                i = j + 1
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _strip_headings_and_marks(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        hashes = 0
        while hashes < len(stripped) and stripped[hashes] == "#" and hashes < 6:
            hashes += 1
        if hashes and hashes < len(stripped) and stripped[hashes].isspace():
            line = stripped[hashes:].lstrip()
        lines.append("".join(ch for ch in line if ch not in _MARKS))
    return "\n".join(lines)
