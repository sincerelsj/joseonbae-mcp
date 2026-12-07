import base64
import binascii
import hashlib
from datetime import date
from io import BytesIO
from pathlib import Path
import re
from urllib.parse import urlsplit
from zipfile import ZipFile, BadZipFile

from defusedxml import ElementTree
from docx import Document
from pptx import Presentation
from pypdf import PdfReader

from .workflow import NO_ORAL


MAX_FILE = 3 * 1024 * 1024
MAX_TEXT = 32000
EXTENSIONS = (".pdf", ".docx", ".pptx", ".hwpx", ".txt", ".md")
HINTS_VERSION = 4
DATE_FIELDS = ("start_date", "due_date", "presentation_date")
DATE_TEXT = r"20\d{2}\s*[년./-]\s*\d{1,2}\s*[월./-]\s*\d{1,2}(?!\d)(?:\s*일)?"
DATE_LABELS = {
    "start_date": r"(?:프로젝트\s*)?시작(?:일자|일|날짜)?",
    "due_date": r"(?:제출\s*)?마감(?:일시|일자|일)?|제출\s*(?:기한|일자|일시|일|날짜)|제출",
    "presentation_date": r"(?:구두\s*)?발표(?:\s*(?:예정일|일시|일자|날짜|일))?",
}
AUDIENCE = r"(?:[가-힣A-Za-z]+[ \t]+){0,2}(?:수강생|학우|학생|교수님|심사위원|팀원)"
ORAL_EVENT = (rf"(?:(?P<audience>{AUDIENCE})[ \t]*(?:앞에서|대상으로|에게)[ \t]*)?"
              r"(?:\d{1,3}[ \t]*분(?:간)?[ \t]*)?(?:구두[ \t]*)?발표(?:를[ \t]*)?"
              r"(?:합니다|한다|하세요|해요)(?=[.!? \t\n]|$)")
SUBMIT_VERB = r"제출(?:하세요|하시오|합니다|한다|해요|해[ \t]*주세요)(?=[.!? \t\n]|$)"


def public_link(value):
    p = urlsplit(value.strip())
    if p.scheme not in {"https", "http"} or not p.hostname or p.username or p.password or len(value) > 2000:
        raise ValueError("http 또는 https 자료 주소를 입력해 주세요.")
    return value.strip()


def extract_file(filename, encoded):
    ext = Path(filename).suffix.lower()
    if ext not in EXTENSIONS:
        raise ValueError("PDF, DOCX, PPTX, HWPX, TXT, MD 파일이나 복사한 본문을 주세요.")
    if len(encoded) > 4 * ((MAX_FILE + 2) // 3):
        raise ValueError("파일은 3 MiB까지 받을 수 있습니다. 필요한 부분만 발췌해도 됩니다.")
    try:
        data = base64.b64decode(encoded, validate=True)
        buf = BytesIO(data)
        if ext in {".docx", ".pptx", ".hwpx"}:
            with ZipFile(buf) as archive:
                if len(archive.infolist()) > 4000 or sum(x.file_size for x in archive.infolist()) > 40 * 1024**2:
                    raise ValueError("압축 해제한 문서가 너무 큽니다. 필요한 부분을 나눠 주세요.")
                if ext == ".hwpx":
                    parts = sorted(n for n in archive.namelist() if re.fullmatch(r"Contents/section\d+\.xml", n))
                    text = "\n".join(" ".join(e.text or "" for e in ElementTree.fromstring(archive.read(n)).iter()
                                               if e.tag.rsplit("}", 1)[-1] == "t") for n in parts)
            buf.seek(0)
        if ext == ".docx":
            doc = Document(buf)
            text = "\n".join([p.text for p in doc.paragraphs] + [" | ".join(c.text for c in row.cells) for t in doc.tables for row in t.rows])
        elif ext == ".pptx":
            text = "\n".join(s.text for slide in Presentation(buf).slides for s in slide.shapes if s.has_text_frame)
        elif ext == ".pdf":
            doc = PdfReader(buf)
            if doc.is_encrypted:
                raise ValueError("암호 없는 PDF 또는 복사한 본문을 주세요.")
            if len(doc.pages) > 80:
                raise ValueError("과제 안내에 해당하는 80쪽 이내로 나눠 주세요.")
            text = "\n".join(page.extract_text() or "" for page in doc.pages)
        elif ext in {".txt", ".md"}:
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = data.decode("cp949")
    except (binascii.Error, BadZipFile, UnicodeError) as e:
        raise ValueError("파일을 읽지 못했습니다. 원본 파일이나 본문을 다시 주세요.") from e
    except ValueError:
        raise
    except Exception as e:
        raise ValueError("이 문서에서 텍스트를 추출하지 못했습니다. 본문을 붙여 넣을 수 있습니다.") from e
    if not text.strip():
        raise ValueError("추출할 텍스트가 없습니다. 스캔 자료는 OCR 본문이나 과제 설명을 붙여 넣어 주세요.")
    return text


def date_candidates(text):
    dates = {field: set() for field in DATE_FIELDS}
    periods = {field: set() for field in ("start_date", "due_date")}

    def collect(target, field, match):
        try:
            target[field].add(date(*map(int, re.findall(r"\d+", match))).isoformat())
        except ValueError:
            pass

    # Stay on the same line and next to the date's own label, including in table rows.
    gap = r"[ \t]*(?:은|는)?[ \t]*[:：|]?[ \t]*"
    for line in text.splitlines():
        for field, label in DATE_LABELS.items():
            for match in re.finditer(r"(?:" + label + ")" + gap + "(" + DATE_TEXT + ")", line):
                collect(dates, field, match[1])
        period = re.search("기간" + gap + "(" + DATE_TEXT + r")\s*(?:[~～–—−-]|부터|에서)\s*(" + DATE_TEXT + ")", line)
        if period:
            collect(periods, "start_date", period[1])
            collect(periods, "due_date", period[2])
        for span in re.finditer(rf"({DATE_TEXT})[ \t]*부터[ \t]*({DATE_TEXT})[ \t]*까지[ \t]*(?:프로젝트를?[ \t]*|과제를?[ \t]*)?(?:진행|수행)", line):
            collect(periods, "start_date", span[1])
            collect(periods, "due_date", span[2])
        for event in re.finditer(rf"({DATE_TEXT})[ \t]*에(?:는)?[ \t]*{ORAL_EVENT}", line):
            collect(dates, "presentation_date", event[1])
        for deadline in re.finditer(rf"({DATE_TEXT})[ \t]*까지(?:는)?[ \t]+[^.!?;:,\d\n]{{0,35}}(?:\d+[ \t]*(?:쪽|장|페이지|개))?(?:을|를)?[ \t]*{SUBMIT_VERB}", line):
            collect(dates, "due_date", deadline[1])
    return {field: sorted(dates[field] or periods.get(field, set())) for field in DATE_FIELDS}


def suggestions(text, dates=None):
    hints = {}
    labels = {
        "title": r"과제명|프로젝트명|과제\s*제목|프로젝트\s*제목|주제",
        "purpose": r"과제\s*목표|프로젝트\s*목적|목적|목표",
        "submission_format": r"제출\s*양식|제출\s*형식|제출\s*방법",
        "requirements": r"평가\s*기준|필수\s*요건|유의\s*사항",
        "audience": r"발표\s*대상|청중",
        "target_user": r"사용\s*대상|목표\s*사용자|이용\s*대상",
        "success_criteria": r"성공\s*기준|검증\s*방법|완료\s*기준",
    }
    for key, label in labels.items():
        match = re.search(r"(?im)^\s*(?:" + label + r")\s*[:：]\s*([^\n]{1,360})", text)
        if match:
            hints[key] = match[1].strip()
    if "title" not in hints:
        topic = re.search(r"(?:^|[.!?\n][ \t]*)(?:이번[ \t]+)?(?:과제|프로젝트)의[ \t]+주제는[ \t]+([^.!?\n]{1,100}?)입니다(?=[.!?\n]|$)", text)
        if topic:
            hints["title"] = topic[1].strip()
    if "submission_format" not in hints:
        # Only capture a complete, explicit submission instruction. Other requested work may appear elsewhere.
        formats = set(re.findall(r"(?:^|[.!?\n][ \t]*|까지[ \t]+)((?:(?:LMS|이메일|메일|클래스룸)(?:에|로|으로)[ \t]+)?"
                                 r"(?:PDF|PPTX?|DOCX|HWPX?)[ \t]+(?:보고서|슬라이드|발표[ \t]*자료|기획서|제안서)"
                                 rf"(?:[ \t]*\d+[ \t]*(?:쪽|장|페이지))?)(?:을|를)?[ \t]+{SUBMIT_VERB}", text, re.I))
        if len(formats) == 1:
            hints["submission_format"] = formats.pop()
    deliver = re.search(r"(?im)^\s*(?:최종\s*)?(?:산출물|제출물)\s*[:：]\s*([^\n]+)", text)
    if deliver:
        hints["deliverables"] = [x.strip()[:60] for x in re.split(r"[,·/，]", deliver[1]) if x.strip()][:12]
    if dates is None:
        dates = date_candidates(text)
    hints.update({field: values[0] for field, values in dates.items() if len(values) == 1})
    videos = re.findall(r"(?:영상|동영상|비디오)(?:[ \t]*(?:분량|길이|시간))?[ \t]*[:：]?[ \t]*(\d{1,4})[ \t]*(분|초)(?![ \t]*\d)", text)
    videos += re.findall(r"(?<!\d)(\d{1,4})[ \t]*(분|초)(?:짜리|[ \t]*분량의)?[ \t]*(?:시연[ \t]*)?(?:영상|동영상|비디오)", text)
    lengths = {int(amount) * (60 if unit == "분" else 1) for amount,unit in videos}
    if len(lengths) == 1 and 5 <= next(iter(lengths)) <= 7200 and not re.search(r"\d[ \t]*분[ \t]*\d+[ \t]*초", text):
        hints["video_seconds"] = lengths.pop()
    if NO_ORAL.search(text):
        hints["presentation_required"] = False
        return hints
    if "audience" not in hints:
        oral = re.search(rf"(?:^|[.!?\n][ \t]*|{DATE_TEXT}[ \t]*에(?:는)?[ \t]*){ORAL_EVENT}", text)
        if oral and oral["audience"]:
            hints["audience"] = oral["audience"]
    duration = re.search(r"발표\s*(?:시간)?\s*[:：]?\s*(\d{1,3})\s*분", text)
    if not duration:
        duration = re.search(r"(?<!\d)(\d{1,3})\s*분(?:간)?\s*(?:구두\s*)?발표(?!\s*(?:영상|자료|슬라이드|대본|파일))", text)
    if duration and 0 < int(duration[1]) <= 240:
        hints["presentation_minutes"] = int(duration[1])
        hints["presentation_required"] = True
    return hints


def reference(filename, text="", url="", file_base64=""):
    if sum(bool(x and x.strip()) for x in (text, url, file_base64)) != 1:
        raise ValueError("파일·본문·링크 중 하나를 선택해 주세요.")
    if file_base64:
        text = extract_file(filename, file_base64)
    if url:
        url = public_link(url)
    text = text.strip()
    if not (text or url):
        raise ValueError("자료가 비어 있습니다.")
    digest = hashlib.sha256((url or text).encode()).hexdigest()[:16]
    stored = text[:MAX_TEXT]
    dates = date_candidates(stored)
    return {"id": digest, "name": filename.strip()[:120] or "참고 자료", "url": url,
            "text": stored, "truncated": len(text) > MAX_TEXT, "hints": suggestions(stored, dates),
            "hints_version": HINTS_VERSION, "date_candidates": dates}


def preview_reference(ref):
    summary = {key: value for key, value in ref.items() if key != "text"}
    summary["excerpt"] = ref["text"][:600]
    if ref.get("hints_version") != HINTS_VERSION:
        summary["date_candidates"] = date_candidates(ref["text"])
        summary["hints"] = suggestions(ref["text"], summary["date_candidates"])
    return summary


def conflicting_dates(brief, references):
    conflicts = {}
    for field in DATE_FIELDS:
        sources = {}
        for ref in references:
            for value in ref["date_candidates"].get(field, []):
                sources.setdefault(value, []).append(ref["name"])
        current = brief.get(field)
        if len(sources) > 1 or (current and sources and current not in sources):
            conflicts[field] = {"current": current, "sources": sources}
    return conflicts
