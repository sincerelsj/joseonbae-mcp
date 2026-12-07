"""Offline wording check for the Korean guides. No embedding or model call."""
from argparse import ArgumentParser
from collections import Counter
from math import log, sqrt
from pathlib import Path
import re


GUIDES = Path(__file__).resolve().parents[1] / "builder" / "knowledge"
CASES = [
    ("personal", "내 클로드 데스크탑 채팅에 조선배 UI를 띄우고 싶어. Claude Desktop에서 어떻게 해?"),
    ("personal", "계정 연결 없이 브레인스토밍하고 칸반 보드 아티팩트도 만들어 줘."),
    ("personal", "개인 Claude 앱에서 매일 아침 9시에 반복 작업 예약하려면?"),
    ("production", "웹앱을 코딩하고 시연 영상이랑 PPT도 내야 해. 뭐부터 만들까?"),
    ("production", "콘티를 60초로 맞추고 SRT 자막을 어떻게 편집해?"),
    ("production", "노션에 작업표를 올리고 슬랙에 팀 공지를 보내려면 뭘 확인해?"),
    ("production", "아직 목표가 너무 막연해. 누구를 위한 건지 성공 기준을 정해 볼까?"),
    ("meetings", "첫 모임이 20분밖에 없는데 얘기만 하다 끝날까 봐. 뭘 남기면 돼?"),
    ("meetings", "민지가 다음 주에 해볼까 했다는 말도 회의록 담당자 자리에 넣어?"),
    ("roles", "민지는 디자인을 제일 잘하지만 이번엔 발표하고 싶대. 누가 뭘 맡지?"),
    ("roles", "공지 올리고 파일 모으는 시간이 빠졌어. 한 사람한테 일이 몰렸는지 어떻게 세?"),
    ("brainstorming", "다들 눈치만 보고 첫 아이디어를 못 내. 말 안 하고 먼저 적어도 돼?"),
    ("brainstorming", "주제 후보 둘이 두 표씩 나왔어. 정하는 사람 없으면 아무거나 고를까?"),
    ("schedule", "보고서는 금요일까지고 발표는 다음 주 월요일이야. 리허설은 언제 해?"),
    ("schedule", "한 명은 이번 주 안 된다고 했고 다른 한 명은 아직 시간을 안 냈어. 언제 모여?"),
    ("participation", "어제 여섯 시까지 답 달랬는데 읽씹이야. 바로 다른 사람한테 넘겨도 돼?"),
    ("participation", "마감까지 반나절인데 조사 맡은 친구가 계속 연락이 안 돼. 나머지는 지금 뭐 하지?"),
    ("research", "학생 인터뷰 세 명 했는데 학내 전체 이용률이라고 발표해도 돼?"),
    ("research", "학교 근처에서 시제품을 써 볼 카페 명단을 만들고 싶어. 자료 어디서 찾아?"),
    ("review", "조사 결과랑 결론이 서로 안 맞는 것 같아. 지금 초안은 링크만 있어."),
    ("review", "발표 없이 피피티랑 보고서 파일만 내래. 제출 전에 뭐 확인해?"),
    ("interaction", "카드가 하얗게 떠. 채팅으로 내 분담 수락하려면 어떻게 해?"),
    ("interaction", "노션 안 쓰는데 내 컴퓨터에 회의록이랑 자료는 어떻게 모아?"),
]


def terms(text):
    return Counter(word[i:i+n] for word in re.findall(r"[가-힣a-z0-9]+", text.lower())
                   for n in (2, 3) for i in range(len(word) - n + 1))


def check(cases):
    chunks = []
    for path in sorted(GUIDES.glob("*.md")):
        parts = re.split(r"(?m)^## ", path.read_text(encoding="utf-8"))
        for part in parts:
            # Source URLs and tool names do not simulate a student's vocabulary.
            body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", part)
            chunks.append((path.stem, terms(re.sub(r"\x60[^\x60]+\x60", "", body))))
    frequency = Counter(term for _, counts in chunks for term in counts)
    idf = {term: 1 + log((len(chunks) + 1) / (count + 1)) for term, count in frequency.items()}

    def vector(counts):
        weighted = {t: (1 + log(n)) * idf[t] for t, n in counts.items() if t in idf}
        norm = sqrt(sum(w*w for w in weighted.values())) or 1
        return {t: w/norm for t, w in weighted.items()}

    chunks = [(topic, vector(counts)) for topic, counts in chunks]
    first = top_three = 0
    for expected, question in cases:
        query = vector(terms(question))
        scores = {}
        for topic, chunk in chunks:
            similarity = sum(w * chunk.get(t, 0) for t, w in query.items())
            scores[topic] = max(scores.get(topic, 0), similarity)
        ranked = sorted((topic for topic in scores if scores[topic] > 0), key=scores.get, reverse=True)
        first += ranked[:1] == [expected]
        top_three += expected in ranked[:3]
        print(f"{question} | {expected} | {', '.join(ranked[:3])}")
    print(f"Korean character TF-IDF: top-1 {first}/{len(cases)}, top-3 {top_three}/{len(cases)}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--acceptance", action="store_true", help="use the builder rehearsal questions")
    if parser.parse_args().acceptance:
        sheet = (GUIDES.parent / "acceptance.md").read_text(encoding="utf-8")
        rows = re.findall(r'(?m)^\| “([^”]+)” \| `([a-z]+)\.md` \|', sheet)
        if sorted(topic for _, topic in rows) != sorted(path.stem for path in GUIDES.glob("*.md")):
            raise ValueError("각 운영 가이드에 대응하는 심사 리허설 질문 한 개가 필요합니다.")
        check([(topic, question) for question, topic in rows])
    else:
        check(CASES)
