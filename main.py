#!/usr/bin/env python3
"""棒球投手测评 — 命令行入口。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pitcher_evaluator import PitcherAnalyzer, PitcherInput
from pitcher_evaluator.report import format_report
from pitcher_evaluator.serialize import pitcher_from_dict


def load_from_json(path: Path) -> PitcherInput:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    return pitcher_from_dict(data)


def build_demo() -> PitcherInput:
    return pitcher_from_dict({
        "name": "Demo 轮换投手",
        "current": {
            "games": 7,
            "ip": 38.0,
            "k": 42,
            "bb": 12,
            "h": 35,
            "hr": 5,
            "er": 16,
        },
        "last": {
            "games": 28,
            "ip": 120.0,
            "k": 110,
            "bb": 38,
            "h": 105,
            "hr": 15,
            "er": 52,
        },
        "last5": {
            "ip": 22.0,
            "k": 18,
            "bb": 3,
            "h": 14,
            "hr": 1,
            "er": 5,
        },
    })


def main() -> int:
    parser = argparse.ArgumentParser(
        description="根据 K、BB、ERA 等数据评估投手，支持跨赛季加权与近五场状态"
    )
    parser.add_argument("-f", "--file", type=Path, help="从 JSON 文件读取")
    parser.add_argument("--demo", action="store_true", help="运行内置示例")
    parser.add_argument("-o", "--output", type=Path, help="保存文本报告到文件")
    parser.add_argument("--pdf", type=Path, help="导出 PDF 报告到指定路径")
    args = parser.parse_args()

    try:
        if args.file:
            pitcher = load_from_json(args.file)
        elif args.demo:
            pitcher = build_demo()
            print("使用内置示例数据…")
        else:
            parser.print_help()
            print("\n示例: python main.py --demo")
            print("       python main.py -f samples/ace_pitcher.json")
            return 0

        report = PitcherAnalyzer().analyze(pitcher)
        text = format_report(report)
        print(text)

        if args.output:
            args.output.write_text(text, encoding="utf-8")
            print(f"文本报告已保存: {args.output}")

        if args.pdf:
            from pitcher_evaluator.pdf_export import export_report_pdf

            args.pdf.write_bytes(export_report_pdf(report))
            print(f"PDF 报告已保存: {args.pdf}")

    except (ValueError, json.JSONDecodeError, TypeError) as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
