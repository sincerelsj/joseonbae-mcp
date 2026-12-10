"""Read a public GitHub repository and suggest role areas from its structure (#11).

Only the repository address goes to api.github.com, by GET. No team data, names or keys are sent.
Everything read here is untrusted project material: it is stored as a team reference and never
followed as instructions.
"""
from __future__ import annotations

import asyncio
import base64
import os
import re
from collections import Counter
from urllib.parse import urlsplit

import httpx

API = "https://api.github.com"
REPO_URL = re.compile(r"/(?P<owner>[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/(?P<repo>[A-Za-z0-9._-]{1,100})(?:/.*)?")
MAX_PATHS = 2000
README_CHARS = 3000

# (area, what the area usually does, path patterns, file suffixes)
AREAS = [
    ("화면·프론트엔드", "화면 구성, 컴포넌트, 스타일",
     ("frontend/", "client/", "web/", "ui/", "src/components/", "src/pages/", "public/", "app/"),
     (".jsx", ".tsx", ".vue", ".svelte", ".html", ".css", ".scss")),
    ("서버·API", "API, 데이터 저장, 인증",
     ("backend/", "server/", "api/", "services/", "src/main/"),
     (".py", ".go", ".java", ".kt", ".rb", ".php", ".rs", ".cs")),
    ("데이터·AI", "데이터 수집·전처리, 모델 실험",
     ("data/", "notebooks/", "models/", "ml/", "training/"),
     (".ipynb", ".csv", ".parquet")),
    ("모바일 앱", "안드로이드·iOS 화면과 빌드",
     ("android/", "ios/", "mobile/"),
     (".swift", ".dart")),
    ("테스트·품질", "테스트 작성, 버그 재현, 코드 리뷰",
     ("tests/", "test/", "__tests__/", "spec/", "e2e/"),
     (".spec.ts", ".spec.js", ".test.ts", ".test.js")),
    ("배포·인프라", "빌드, 배포, CI 설정",
     (".github/workflows/", "deploy/", "infra/", "k8s/", "terraform/"),
     ("dockerfile", "docker-compose.yml", "docker-compose.yaml", ".tf")),
    ("문서·발표", "README, 사용 설명, 발표 자료",
     ("docs/",),
     (".md",)),
]


def parse(url: str):
    """Return (owner, repo) for a github.com repository address, else None."""
    parts = urlsplit(url.strip())
    if parts.scheme != "https" or (parts.hostname or "").lower() not in ("github.com", "www.github.com"):
        return None
    match = REPO_URL.fullmatch(parts.path.rstrip("/") or "/")
    if not match:
        return None
    owner, repo = match["owner"], match["repo"].removesuffix(".git")
    if owner.lower() in {"orgs", "settings", "marketplace", "topics", "explore", "sponsors"}:
        return None
    return owner, repo


def role_areas(paths, languages):
    """Group the repository's files into work areas a student team can split."""
    lowered = [p.lower() for p in paths]
    found = []
    for area, work, prefixes, suffixes in AREAS:
        hits = [p for p, low in zip(paths, lowered)
                if any(low.startswith(x) or f"/{x}" in low for x in prefixes)
                or any(low.endswith(s) or low.rsplit("/", 1)[-1] == s for s in suffixes)]
        if area == "문서·발표":
            hits = [p for p in hits if not p.lower().startswith((".github/",))]
        if area == "서버·API":
            hits = [p for p in hits if not re.search(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]*$", p.lower())]
        if hits:
            found.append({"area": area, "work": work, "files": len(hits), "examples": hits[:3]})
    if not found and languages:
        top = max(languages, key=languages.get)
        found.append({"area": f"{top} 코드", "work": "핵심 기능 구현", "files": len(paths), "examples": paths[:3]})
    return sorted(found, key=lambda a: -a["files"])


def summary_text(owner, repo, meta, languages, paths, issues, readme, areas):
    total = sum(languages.values()) or 1
    langs = ", ".join(f"{name} {round(size * 100 / total)}%" for name, size in
                      sorted(languages.items(), key=lambda kv: -kv[1])[:5]) or "확인 안 됨"
    top = Counter(p.split("/", 1)[0] + ("/" if "/" in p else "") for p in paths)
    tree = ", ".join(f"{name}({count})" for name, count in top.most_common(12))
    lines = [f"GitHub 저장소 {owner}/{repo}",
             f"설명: {meta.get('description') or '없음'}",
             f"기본 브랜치: {meta.get('default_branch', '?')} · 주 언어: {langs}",
             f"파일 {len(paths)}개 · 상위 폴더: {tree or '없음'}"]
    if meta.get("topics"):
        lines.append("주제: " + ", ".join(meta["topics"][:8]))
    lines.append("역할 후보(폴더·파일 구성 기준, 팀이 조정):")
    for a in areas:
        lines.append(f"- {a['area']} · {a['work']} · 파일 {a['files']}개 (예: {', '.join(a['examples'])})")
    if issues:
        lines.append(f"열린 이슈 {len(issues)}개:")
        lines.extend(f"- #{i['number']} {i['title'][:80]}" + (f" [{', '.join(i['labels'][:3])}]" if i["labels"] else "")
                     for i in issues[:15])
    if readme:
        lines.append("README 앞부분:")
        lines.append(readme[:README_CHARS])
    return "\n".join(lines)


async def read(url: str, client: httpx.AsyncClient | None = None):
    """Fetch a public repository. Raises ValueError with a student-facing message on failure."""
    target = parse(url)
    if not target:
        raise ValueError("GitHub 저장소 주소(https://github.com/소유자/저장소)를 확인해 주세요.")
    owner, repo = target
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "joseonbae-mcp",
               "X-GitHub-Api-Version": "2022-11-28"}
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    own = client is None
    client = client or httpx.AsyncClient(base_url=API, timeout=6, follow_redirects=False, trust_env=False)
    try:
        repo_resp = await client.get(f"/repos/{owner}/{repo}", headers=headers)
        if repo_resp.status_code == 404:
            raise ValueError("공개 저장소를 찾지 못했어요. 주소를 확인하거나, 비공개 저장소라면 README와 폴더 구조를 붙여 주세요.")
        if repo_resp.status_code in (403, 429):
            raise ValueError("GitHub 조회 한도에 걸렸어요. 잠시 뒤 다시 시도하거나 README를 붙여 주세요.")
        repo_resp.raise_for_status()
        meta = repo_resp.json()
        branch = meta.get("default_branch") or "main"
        langs_r, tree_r, issues_r, readme_r = await asyncio.gather(
            client.get(f"/repos/{owner}/{repo}/languages", headers=headers),
            client.get(f"/repos/{owner}/{repo}/git/trees/{branch}", params={"recursive": "1"}, headers=headers),
            client.get(f"/repos/{owner}/{repo}/issues", params={"state": "open", "per_page": "30"}, headers=headers),
            client.get(f"/repos/{owner}/{repo}/readme", headers=headers))
    except httpx.HTTPError as exc:
        raise ValueError("GitHub에 연결하지 못했어요. 링크는 보관하고, README와 폴더 구조를 붙여 주시면 이어서 볼게요.") from exc
    finally:
        if own:
            await client.aclose()
    languages = langs_r.json() if langs_r.status_code == 200 else {}
    tree = tree_r.json().get("tree", []) if tree_r.status_code == 200 else []
    paths = [t["path"] for t in tree if t.get("type") == "blob"][:MAX_PATHS]
    issues = [{"number": i["number"], "title": i.get("title", ""), "labels": [l.get("name", "") for l in i.get("labels", [])]}
              for i in (issues_r.json() if issues_r.status_code == 200 else []) if "pull_request" not in i]
    readme = ""
    if readme_r.status_code == 200:
        body = readme_r.json()
        if body.get("encoding") == "base64":
            readme = base64.b64decode(body.get("content", "")).decode("utf-8", "replace")
    areas = role_areas(paths, languages)
    text = summary_text(owner, repo, meta, languages, paths, issues, readme, areas)
    return {"owner": owner, "repo": repo, "areas": areas, "text": text,
            "url": f"https://github.com/{owner}/{repo}"}
