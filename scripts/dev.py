"""One entry point for local setup, builds, tests and the dev server on Windows, macOS and Linux.

Run it with any Python 3.11+ (Windows: ``py`` or ``python``, macOS/Linux: ``python3``):

    python3 scripts/dev.py setup     # .venv, Python and npm packages, Chromium, all builds
    python3 scripts/dev.py test      # rebuild, then run every unittest
    python3 scripts/dev.py serve     # local MCP server on http://127.0.0.1:7841

Only the standard library is used here so it works before the virtual environment exists.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
WINDOWS = os.name == "nt"


def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if WINDOWS else "bin/python")


def tool(name: str) -> str:
    # shutil.which resolves npm.cmd and node.exe through PATHEXT on Windows.
    found = shutil.which(name)
    if not found:
        sys.exit(f"'{name}'을(를) 찾을 수 없습니다. Node.js 22 이상을 설치하고 PATH에 추가해 주세요.")
    return found


def run(*cmd, env: dict | None = None) -> None:
    printable = " ".join(str(part) for part in cmd)
    print(f"\n$ {printable}", flush=True)
    merged = {**os.environ, "PYTHONUTF8": "1", **(env or {})}
    result = subprocess.run([str(part) for part in cmd], cwd=ROOT, env=merged)
    if result.returncode:
        sys.exit(result.returncode)


def ensure_venv() -> Path:
    python = venv_python()
    if not python.is_file():
        run(sys.executable, "-m", "venv", VENV)
    return python


def require_venv() -> Path:
    python = venv_python()
    if not python.is_file():
        sys.exit("가상 환경이 없습니다. 먼저 'scripts/dev.py setup'을 실행해 주세요.")
    return python


def build(python: Path) -> None:
    node = tool("node")
    run(node, "ui/build.mjs")
    run(node, "ui/build.mjs", "--personal")
    run(python, "desktop/package.py")


def setup(args) -> None:
    if sys.version_info < (3, 11):
        sys.exit("Python 3.11 이상이 필요합니다.")
    python = ensure_venv()
    run(python, "-m", "pip", "install", "--upgrade", "pip")
    run(python, "-m", "pip", "install", "-r", "requirements-dev.txt")
    run(tool("npm"), "ci", "--no-audit", "--no-fund")
    if not args.skip_browser:
        browser = [python, "-m", "playwright", "install"]
        if args.browser_deps:
            browser.append("--with-deps")
        run(*browser, "chromium")
    build(python)
    print("\n준비가 끝났습니다. 'scripts/dev.py test'로 테스트하거나 'scripts/dev.py serve'로 서버를 켜세요.")


def test(args) -> None:
    python = require_venv()
    if not args.no_build:
        build(python)
    env = {"JOSEONBAE_TEST_POSTGRES": "1"} if args.postgres else {}
    if args.postgres and not shutil.which("docker"):
        sys.exit("Postgres 테스트에는 Docker가 필요합니다.")
    filters = [part for name in args.only for part in ("-k", name)]
    run(python, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", *filters,
        *(["-v"] if args.verbose else []), env=env)


def read_env_file(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE lines. Values are never printed; only key names are reported."""
    values = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key, value = key.removeprefix("export ").strip(), value.strip()
        if not sep or not key.replace("_", "").isalnum():
            sys.exit(f"{path.name} {number}번째 줄을 KEY=VALUE 형식으로 고쳐 주세요.")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def serve(args) -> None:
    python = require_venv()
    env = {}
    path = Path(args.env_file) if args.env_file else ROOT / ".env"
    if path.is_file():
        # Variables already set in the shell win over the file.
        env = {k: v for k, v in read_env_file(path).items() if k not in os.environ}
        print(f"{path.name}에서 읽은 설정: {', '.join(sorted(env)) or '없음'}")
    elif args.env_file:
        sys.exit(f"{path}을(를) 찾을 수 없습니다.")
    run(python, "-m", "joseonbae.server", env=env)


def main() -> None:
    # Windows consoles and CI runners may default to cp1252, which cannot print Korean.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="조선배 로컬 개발 도구")
    commands = parser.add_subparsers(dest="command", required=True)

    p = commands.add_parser("setup", help="가상 환경, 의존성, 브라우저, 빌드를 한 번에 준비")
    p.add_argument("--skip-browser", action="store_true", help="Playwright Chromium 설치를 건너뜀")
    p.add_argument("--browser-deps", action="store_true", help="Linux에서 Chromium 시스템 패키지도 설치")
    p.set_defaults(func=setup)

    p = commands.add_parser("build", help="위젯·미리보기·개인용 묶음 빌드")
    p.set_defaults(func=lambda _: build(require_venv()))

    p = commands.add_parser("test", help="빌드 후 전체 테스트 실행")
    p.add_argument("-k", dest="only", action="append", default=[],
                   help="이름에 이 문자열이 들어간 테스트만 실행(여러 번 지정 가능). 예: -k test_slack")
    p.add_argument("--no-build", action="store_true", help="빌드를 건너뛰고 바로 테스트")
    p.add_argument("--postgres", action="store_true", help="Docker 임시 DB로 Postgres 테스트까지 실행")
    p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(func=test)

    p = commands.add_parser("serve", help="로컬 MCP 서버 실행 (http://127.0.0.1:7841). 저장소의 .env가 있으면 읽음")
    p.add_argument("--env-file", help="읽을 설정 파일 경로(기본: 저장소 루트의 .env)")
    p.set_defaults(func=serve)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
