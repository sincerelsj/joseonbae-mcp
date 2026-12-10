"""Read only the files a participant explicitly submits to their team."""

import asyncio
import base64
from pathlib import Path
import re
from urllib.parse import urlsplit

import httpx
from slack_sdk.errors import SlackApiError

from . import references, video_example


def selected_file(web, who, file_id):
    if not isinstance(file_id, str) or not re.fullmatch(r"F[A-Z0-9]{6,30}", file_id):
        raise ValueError("Slack 입력창에서 공유할 파일을 선택해 주세요.")
    try:
        f = web.files_info(file=file_id)["file"]
        if (
            f.get("id") != file_id
            or f.get("is_external")
            or f.get("mode") != "hosted"
            or (f.get("source_team") and f["source_team"] != who.team)
            or (
                f.get("user") != who.user
                and who.channel not in [*f.get("channels", []), *f.get("groups", [])]
            )
        ):
            raise ValueError("내가 올렸거나 이 팀 채널에 공유한 Slack 파일을 선택해 주세요.")
        name = f.get("name", "")
        if (
            Path(name).suffix.lower() not in references.EXTENSIONS
            or not 0 < f.get("size", 0) <= references.MAX_FILE
        ):
            raise ValueError(
                "파일은 각 3 MiB 이내의 PDF·DOCX·PPTX·HWPX·TXT·MD로 올리거나 본문을 붙여 주세요."
            )
        url = f.get("url_private_download") or f.get("url_private") or ""
        p = urlsplit(url)
        if p.scheme != "https" or p.netloc != "files.slack.com" or not p.path.startswith("/files-pri/"):
            raise ValueError("Slack에 직접 올린 파일을 선택하거나 본문을 붙여 주세요.")
        buf = bytearray()
        with httpx.stream(
            "GET", url, headers={"Authorization": "Bearer " + web.token}, timeout=6, follow_redirects=False
        ) as res:
            res.raise_for_status()
            for chunk in res.iter_bytes(chunk_size=65536):
                if len(buf) + len(chunk) > references.MAX_FILE:
                    raise ValueError("파일이 3 MiB보다 커요. 필요한 부분만 올려 주세요.")
                buf.extend(chunk)
        return references.reference(name, file_base64=base64.b64encode(buf).decode())
    except (SlackApiError, httpx.HTTPError, KeyError):
        raise ValueError(
            "Slack 파일을 열 수 없어요. 파일 읽기 권한을 확인하거나 본문을 붙여 주세요."
        ) from None


def collect(web, who, values):
    refs = []
    if text := values.get("body", "").strip():
        refs.append(references.reference("팀이 공유한 자료", text=text))
    if url := values.get("url", "").strip():
        link = references.reference("프로젝트 공지", url=url)
        if video_example.official_url(url) and not refs:
            try:
                official, _ = asyncio.run(video_example.official_reference())
            except ValueError:
                official = None
            if official and official["name"] == "공식 페이지":
                link = official
            else:
                link["name"] = "공식 공지 · 최신 본문 확인 필요"
        refs.append(link)
    files = values.get("files", [])
    if not isinstance(files, list) or len(files) > 3:
        raise ValueError("한 번에 파일 세 개까지 선택해 주세요.")
    refs.extend(selected_file(web, who, fid) for fid in files)
    if not refs:
        raise ValueError("파일·링크·본문 중 하나를 골라 주세요. 자료가 없으면 ‘자료 없이 시작’을 누르세요.")
    return refs


def save(state, refs):
    existing = state["references"]
    known = {r["id"] for r in existing}
    additions = {r["id"]: r for r in refs if r["id"] not in known}
    if len(existing) + len(additions) > 30:
        raise ValueError("한 프로젝트에서 보관할 자료는 30개까지예요.")
    existing.extend(additions.values())
    state["brief"]["reference_status"] = "provided"
