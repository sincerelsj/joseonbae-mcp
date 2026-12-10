"""Check whether the Builder agent accepts several new sessions at once and remembers a follow-up.

The Builder limits live *workspace* sessions to 2 per API key for 6 minutes (#5). Slack consultations
open one session per member, so a third member used to be refused. Run this after removing the
session workspace card to confirm the limit no longer applies.

    python3 scripts/check_builder_sessions.py            # 4 new sessions, then one follow-up
    python3 scripts/check_builder_sessions.py -n 3

Reads BMA_AGENT_RUN_URL and BMA_AGENT_API_KEY from the shell or the repository .env.
The key is never printed. Each run makes n+1 calls to the release Endpoint and uses model tokens.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUSY = "새 작업 공간을 만들 수 없"


def settings() -> tuple[str, str]:
    values = {}
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                values[key.strip()] = value.strip().strip("\"'")
    url = os.getenv("BMA_AGENT_RUN_URL") or values.get("BMA_AGENT_RUN_URL", "")
    key = os.getenv("BMA_AGENT_API_KEY") or values.get("BMA_AGENT_API_KEY", "")
    if not url.endswith("/agent/v1/run") or not url.startswith("https://") or not key:
        sys.exit("BMA_AGENT_RUN_URL(https://…/agent/v1/run)과 BMA_AGENT_API_KEY를 .env에 넣어 주세요.")
    return url, key


def call(url: str, key: str, text: str, session: str | None = None) -> dict:
    body = {"input_value": text, "input_type": "chat", "output_type": "chat"}
    if session:
        body["session_id"] = session
    request = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"x-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.loads(response.read().decode())
            status = response.status
    except urllib.error.HTTPError as error:
        return {"status": error.code, "session": None, "answer": error.read().decode(errors="replace")[:120]}
    try:
        answer = data["outputs"][0]["outputs"][0]["results"]["message"]["text"]
    except (KeyError, IndexError, TypeError):
        answer = ""
    return {"status": status, "session": data.get("session_id"), "answer": answer}


def show(label: str, result: dict) -> None:
    busy = BUSY in result["answer"]
    verdict = "거절(작업 공간 한도)" if busy else ("성공" if result["status"] == 200 and result["answer"] else "확인 필요")
    snippet = " ".join(result["answer"].split())[:70]
    print(f"{label}: HTTP {result['status']} · {verdict} · session {'있음' if result['session'] else '없음'} · {snippet}")


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="빌더 Agent 동시 세션 한도 확인")
    parser.add_argument("-n", type=int, default=4, help="동시에 여는 새 세션 수 (기본 4)")
    args = parser.parse_args()
    url, key = settings()
    print(f"호출 주소 호스트: {url.split('/')[2]} · 새 세션 {args.n}개를 동시에 엽니다.")

    names = ["하늘", "바다", "구름", "별", "달", "해"]
    prompts = [f"시험 {i + 1}: 내 이름은 {names[i % len(names)]}이야. 한 문장으로 인사만 해 줘." for i in range(args.n)]
    with ThreadPoolExecutor(max_workers=args.n) as pool:
        results = list(pool.map(lambda text: call(url, key, text), prompts))
    for i, result in enumerate(results, 1):
        show(f"새 세션 {i}", result)

    first = results[0]
    if first["session"]:
        follow = call(url, key, "내 이름이 뭐였지? 이름만 답해 줘.", first["session"])
        show("세션 1 이어 묻기", follow)
        remembered = names[0] in follow["answer"]
        print(f"대화 기억: {'유지됨' if remembered else '확인 필요'} (기대: {names[0]})")

    refused = sum(BUSY in r["answer"] for r in results)
    print(f"\n결과: 새 세션 {args.n}개 중 {args.n - refused}개 응답, {refused}개 거절")
    sys.exit(1 if refused else 0)


if __name__ == "__main__":
    main()
