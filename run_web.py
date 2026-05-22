#!/usr/bin/env python3
"""启动 Web 界面。"""

import argparse
import sys

# 确保从项目根目录可导入
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def check_deps() -> None:
    try:
        import flask  # noqa: F401
    except ImportError:
        print("缺少依赖，请先运行: python -m pip install -r requirements.txt")
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="启动投手测评 Web")
    parser.add_argument("-p", "--port", type=int, default=None, help="端口（默认 8080）")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args()

    check_deps()
    from web.app import main as run_app

    run_app(port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
