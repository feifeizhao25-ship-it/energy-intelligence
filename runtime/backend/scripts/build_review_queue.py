#!/usr/bin/env python3
"""Write the weekly read-only review queue and overdue alert.

Does not update last_verified_at, does not mark records 已审核, and does not
fill reviewer names. Exit 1 when overdue count or ratio exceeds the threshold
unless --warn-only is set.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.review_queue import build_review_queue, overdue_alert  # noqa: E402


def format_markdown(queue: dict, alert: dict) -> str:
    lines = [
        "# 知识库待复核清单",
        "",
        f"- 生成日期：{queue['generated_for']}",
        f"- 只读：是",
        f"- 自动通过：否",
        f"- 过期条目：{alert['stale_count']}/{alert['total_sources']}（比例 {alert['stale_ratio']}）",
        f"- 告警：{'是' if alert['alert'] else '否'}",
        f"- 说明：{alert['message']}",
        "",
        "| id | 原因 | 上次核验 | 标题 |",
        "|---|---|---|---|",
    ]
    for item in queue["items"]:
        reasons = ",".join(item.get("reasons") or [])
        verified = item.get("last_verified_at") or ""
        title = str(item.get("title") or "").replace("|", "\\|")
        lines.append(f"| {item.get('id')} | {reasons} | {verified} | {title} |")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the read-only knowledge review queue.")
    parser.add_argument("--as-of", default=None, help="ISO date; default is the wall clock")
    parser.add_argument("--json-out", type=Path, default=ROOT / "knowledge-review-queue.json")
    parser.add_argument("--md-out", type=Path, default=ROOT / "knowledge-review-queue.md")
    parser.add_argument("--alert-out", type=Path, default=ROOT / "knowledge-overdue-alert.json")
    parser.add_argument("--count-threshold", type=int, default=20)
    parser.add_argument("--ratio-threshold", type=float, default=0.25)
    parser.add_argument("--warn-only", action="store_true", help="print the alert but exit 0")
    args = parser.parse_args(argv)
    today = date.fromisoformat(args.as_of) if args.as_of else date.today()
    queue = build_review_queue(today=today)
    alert = overdue_alert(
        queue, today=today,
        count_threshold=args.count_threshold,
        ratio_threshold=args.ratio_threshold,
    )
    args.json_out.write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.md_out.write_text(format_markdown(queue, alert), encoding="utf-8")
    args.alert_out.write_text(json.dumps(alert, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(alert["message"])
    print(f"wrote {args.json_out}")
    print(f"wrote {args.md_out}")
    if alert["alert"]:
        print(f"::warning::{alert['message']}")
        if not args.warn_only:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
