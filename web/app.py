"""投手测评 Web 服务。"""

from __future__ import annotations

import io
import json
import socket
import sys
import webbrowser
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pitcher_evaluator import PitcherAnalyzer
from pitcher_evaluator.pdf_export import export_report_pdf, pdf_filename
from pitcher_evaluator.serialize import pitcher_from_dict, report_to_dict

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
)
SAMPLES_DIR = ROOT / "samples"

DEFAULT_PORT = 8080


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"ok": True})


@app.post("/api/analyze")
def analyze():
    data = request.get_json(silent=True) or {}
    try:
        pitcher = pitcher_from_dict(data)
        report = PitcherAnalyzer().analyze(pitcher)
        return jsonify({"ok": True, "report": report_to_dict(report)})
    except (ValueError, TypeError) as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.post("/api/export/pdf")
def export_pdf():
    data = request.get_json(silent=True) or {}
    try:
        pitcher = pitcher_from_dict(data)
        report = PitcherAnalyzer().analyze(pitcher)
        pdf_bytes = export_report_pdf(report)
        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=pdf_filename(report),
        )
    except (ValueError, TypeError) as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    except ImportError:
        return jsonify({
            "ok": False,
            "error": "未安装 reportlab，请运行: pip install -r requirements.txt",
        }), 500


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
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


def main(port: int | None = None, open_browser: bool = True):
    chosen = port or find_free_port()
    url = f"http://127.0.0.1:{chosen}"

    print()
    print("=" * 50)
    print("  棒球投手测评 Web 已启动")
    print("=" * 50)
    print(f"  请在浏览器打开: {url}")
    print("  关闭本窗口即停止服务")
    print("=" * 50)
    print()

    if open_browser:
        try:
            webbrowser.open(url)
        except OSError:
            pass

    # Windows 上 debug 重载器易导致无法访问，故关闭 reloader
    app.run(
        host="127.0.0.1",
        port=chosen,
        debug=False,
        use_reloader=False,
        threaded=True,
    )


if __name__ == "__main__":
    main()
