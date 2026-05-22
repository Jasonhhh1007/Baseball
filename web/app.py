"""棒球球员测评 Web 服务（投手 / 击球员 / 守备）。"""

from __future__ import annotations

import io
import json
import os
import socket
import sys
import webbrowser
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_file

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from batter_evaluator import BatterAnalyzer
from batter_evaluator.benchmarks import COMPARE_KEYS as BATTER_CMP
from batter_evaluator.benchmarks import LABELS as BATTER_LABELS
from batter_evaluator.serialize import batter_from_dict, report_to_dict as batter_report_dict
from eval_common.pdf_export import export_evaluation_pdf, pdf_filename
from fielder_evaluator import FielderAnalyzer
from fielder_evaluator.benchmarks import COMPARE_KEYS as FIELDER_CMP
from fielder_evaluator.benchmarks import LABELS as FIELDER_LABELS
from fielder_evaluator.serialize import fielder_from_dict, report_to_dict as fielder_report_dict
from pitcher_evaluator import PitcherAnalyzer
from pitcher_evaluator.report import STAT_LABELS as PITCHER_LABELS
from pitcher_evaluator.serialize import pitcher_from_dict, report_to_dict as pitcher_report_dict

app = Flask(__name__, template_folder="templates", static_folder="static")
SAMPLES_DIR = ROOT / "samples"
DEFAULT_PORT = 8080

PITCHER_STAT_ORDER = ("k9", "bb9", "era", "whip", "fip", "k_bb", "hr9", "k_pct")
PITCHER_CMP = ("era", "fip", "whip", "k9", "bb9", "hr9", "k_bb")
BATTER_STAT_ORDER = ("ops", "avg", "obp", "slg", "iso", "k_pct", "bb_pct", "hr_pct")
FIELDER_STAT_ORDER = ("fpct", "err_rate", "rf9", "dp_rate", "chances_per_g", "drs", "oaa")


def _role_handlers(role: str):
    if role == "pitcher":
        return (
            pitcher_from_dict,
            lambda p: PitcherAnalyzer().analyze(p),
            pitcher_report_dict,
            "棒球投手测评报告",
            PITCHER_LABELS,
            PITCHER_STAT_ORDER,
            PITCHER_CMP,
            "投手",
        )
    if role == "batter":
        return (
            batter_from_dict,
            lambda p: BatterAnalyzer().analyze(p),
            batter_report_dict,
            "棒球击球员测评报告",
            BATTER_LABELS,
            BATTER_STAT_ORDER,
            BATTER_CMP,
            "击球员",
        )
    if role == "fielder":
        return (
            fielder_from_dict,
            lambda p: FielderAnalyzer().analyze(p),
            fielder_report_dict,
            "棒球守备测评报告",
            FIELDER_LABELS,
            FIELDER_STAT_ORDER,
            FIELDER_CMP,
            "守备",
        )
    raise ValueError(f"未知角色: {role}")


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "roles": ["pitcher", "batter", "fielder"]})


@app.post("/api/analyze")
def analyze_pitcher_legacy():
    return _analyze("pitcher")


@app.post("/api/<role>/analyze")
def analyze_role(role: str):
    return _analyze(role)


def _analyze(role: str):
    parse, run, to_dict, *_ = _role_handlers(role)
    data = request.get_json(silent=True) or {}
    try:
        player = parse(data)
        report = run(player)
        return jsonify({"ok": True, "role": role, "report": to_dict(report)})
    except (ValueError, TypeError) as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.post("/api/export/pdf")
def export_pdf_legacy():
    return _export_pdf("pitcher")


@app.post("/api/<role>/export/pdf")
def export_pdf_role(role: str):
    return _export_pdf(role)


def _export_pdf(role: str):
    parse, run, to_dict, title, labels, stat_order, cmp_keys, role_cn = _role_handlers(role)
    data = request.get_json(silent=True) or {}
    try:
        report = run(parse(data))
        pdf = export_evaluation_pdf(
            report, title=title, stat_labels=labels,
            stat_order=stat_order, compare_keys=cmp_keys,
        )
        return send_file(
            io.BytesIO(pdf),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=pdf_filename(report, role_cn),
        )
    except (ValueError, TypeError) as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.get("/api/samples/<name>")
def sample(name: str):
    path = SAMPLES_DIR / f"{name}.json"
    if not path.is_file():
        return jsonify({"ok": False, "error": "示例不存在"}), 404
    with path.open(encoding="utf-8") as f:
        return jsonify({"ok": True, "data": json.load(f)})


def find_free_port(start: int = DEFAULT_PORT, tries: int = 20) -> int:
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))   # ← 修改这里
                return port
            except OSError:
                continue
    return start


def main(port: int | None = None, open_browser: bool = True):
    # Railway 部署适配
    if os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("PORT"):
        port = int(os.environ.get("PORT", 8080))
        host = "0.0.0.0"
        open_browser = False
    else:
        chosen = port or find_free_port()
        port = chosen
        host = "127.0.0.1"

    url = f"http://{host}:{port}"
    print()
    print("=" * 50)
    print("  棒球球员测评 Web 已启动")
    print("  投手 · 击球员 · 守备员")
    print("=" * 50)
    print(f"  浏览器打开: {url}")
    print("=" * 50)
    print()

    if open_browser and not os.environ.get("RAILWAY_ENVIRONMENT"):
        try:
            webbrowser.open(url)
        except OSError:
            pass

    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
