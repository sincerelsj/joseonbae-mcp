# 조선배가 카톡방에서 도울 일과 참고할 공개 스킬

2026년 12월 8일 조사 · 대학생 4인 팀의 첫 모임부터 제출까지

**조선배는 팀원이 지금 내릴 결정 하나를 묻고, 답을 받아 다음 행동까지 이어 주는 진행자다.** 단체방에서 팀원이 명단, 요강, 메모를 건네거나 짧게 대답하면 된다. 별도 투표 사이트, 개인 Claude 설치, Notion·Google 로그인은 이 흐름의 전제에서 뺐다. 현재의 외부 화면은 제휴 전에 조선배의 동작을 보여 주는 예시다.

## 팀플에 필요한 기능부터

[첫 모임](#1-첫-모임) → [주제 정하기](#2-주제-정하기) → [역할과 일정](#3-역할과-일정) → [진행과 조율](#4-진행과-조율) → [제작과 제출](#5-제작과-제출)

- 아래 26개는 기능 목록이다. 사용자가 거쳐야 하는 26단계 설문으로 만들지 않는다. 현재 대화에 맞는 한 가지만 보여 준다.
- **진행법 응용** 18개는 기존 스킬의 질문 방식, 정리 순서, 점검 절차를 쓸 수 있다. 원본이 다른 앱에 기대는 경우에도 조선배에서는 대화와 팀이 제공한 자료로 시작한다.
- **팀 규칙 필요** 8개는 실제 팀원의 의사, 투표권, 재확인, 취소, 버전 등 별도 판단과 상태 관리가 핵심이다. 인접 스킬은 참고용이다. 기존에 구현한 부분도 포함한다.
- 설치 수는 [skills.sh의 집계 방식](https://skills.sh/docs)에 따른 CLI 설치 지표다. K는 천, M은 백만이다. GitHub 별 수, 개별 사용자 수, 한국어 팀플 효과와는 구분한다. 아래 [출처 목록](#출처와선정근거)에서 설치 수와 저장소별 별 수를 따로 확인할 수 있다.

### 1. 첫 모임

| 번호 | 단체방에서 할 일 | 스킬 원문과 개별 설치 수 | 판단 | 카톡에 가져올 부분 |
|---|---|---|---|---|
| 01 | 팀원 소개와 참여 확인 | [create-team-charter](https://github.com/tomzx/agents/blob/main/skills/create-team-charter/SKILL.md) 미확인 · [memory-management](https://github.com/anthropics/knowledge-work-plugins/blob/main/productivity/skills/memory-management/SKILL.md) 8.0K | 팀 규칙 필요 | 명단이나 첫인사에서 별칭 후보만 뽑는다. 네 명이라는 정보가 있으면 인원수를 다시 묻지 않는다. |
| 02 | 시작할 일과 대화 순서 | [brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md) 458.3K · [grill-me](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) 1.7M · [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) 1.2M | 진행법 응용 | 먼저 정해야 다음 결정을 내릴 수 있는 질문 하나를 고른다. 자료가 있으면 먼저 확인하고 이미 답한 내용은 건너뛴다. |
| 03 | 과제 공지와 자료 읽기 | [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md) 111.1K · [pdf](https://github.com/anthropics/skills/blob/main/skills/pdf/SKILL.md) 246.5K · [notion-spec-to-implementation](https://github.com/openai/skills/blob/main/skills/.curated/notion-spec-to-implementation/SKILL.md) 3.6K | 진행법 응용 | 요강 링크·읽을 수 있는 첨부·붙여넣기에서 마감, 평가 기준, 전체 제출물, 우리 팀 범위를 분리한다. |
| 04 | 팀 목표와 완료 기준 | [brainstorm-okrs](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/brainstorm-okrs/SKILL.md) 3.3K · [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md) 111.1K | 진행법 응용 | 팀이 답할 질문 하나와 결과를 확인할 장면을 정한다. 공식 요건과 팀의 편집 목표를 나눈다. |
| 05 | 조장 선정과 운영 약속 | [create-team-charter](https://github.com/tomzx/agents/blob/main/skills/create-team-charter/SKILL.md) 미확인 · [internal-comms](https://github.com/anthropics/skills/blob/main/skills/internal-comms/SKILL.md) 93.4K | 팀 규칙 필요 | 조장이 맡을 결정과 조선배가 도울 공지·취합·진척 확인을 먼저 구분한다. 정해진 규칙이 있으면 그대로 쓴다. |

### 2. 주제 정하기

| 번호 | 단체방에서 할 일 | 스킬 원문과 개별 설치 수 | 판단 | 카톡에 가져올 부분 |
|---|---|---|---|---|
| 06 | 브레인스토밍과 의견 수집 | [brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md) 458.3K · [brainstorm-ideas-new](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/brainstorm-ideas-new/SKILL.md) 3.8K | 진행법 응용 | 기존 메모를 먼저 받고 없다면 경험을 여는 질문을 한다. 각자 의견을 먼저 듣고 막힐 때만 AI가 다른 관점을 제안한다. |
| 07 | 후보 비교와 범위 줄이기 | [prioritization-frameworks](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/prioritization-frameworks/SKILL.md) 10.6K · [pre-mortem](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/pre-mortem/SKILL.md) 11.0K | 진행법 응용 | 비슷한 아이디어를 묶고 공감도·실제 시연 가능성·제작 부담으로 두세 가지를 비교한다. 추천 이유와 포기하는 점을 함께 말한다. |
| 08 | 카톡방 투표와 동률 처리 | [live-polls](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/live-polls/SKILL.md) 235 · [prioritization-frameworks](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/prioritization-frameworks/SKILL.md) 10.6K | 팀 규칙 필요 | 결정할 질문, 후보, 마감, 동률 규칙을 미리 정한다. 카톡 기본 투표를 사람이 열면 결과만 확인한다. 봇 집계 방식도 별도 후보로 둔다. |
| 09 | 결정문과 이어 하기 | [summarize-meeting](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/summarize-meeting/SKILL.md) 3.5K · [handoff](https://github.com/mattpocock/skills/blob/main/skills/productivity/handoff/SKILL.md) 1.2M | 진행법 응용 | 무엇을 왜 골랐는지, 아직 안 정한 것, 다음 행동을 세 줄로 남긴다. 다시 부르면 최신 결정부터 이어 간다. |

### 3. 역할과 일정

| 번호 | 단체방에서 할 일 | 스킬 원문과 개별 설치 수 | 판단 | 카톡에 가져올 부분 |
|---|---|---|---|---|
| 10 | 강점·희망·가능 시간 | [create-team-charter](https://github.com/tomzx/agents/blob/main/skills/create-team-charter/SKILL.md) 미확인 · [sprint-plan](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/sprint-plan/SKILL.md) 3.1K | 팀 규칙 필요 | 기존 역할표를 받아 빈칸만 묻는다. 잘하는 일, 해 보고 싶은 일, 피하고 싶은 일, 쓸 수 있는 시간을 분리한다. |
| 11 | 공정한 분담과 변경 요청 | [sprint-plan](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/sprint-plan/SKILL.md) 3.1K · [senior-pm](https://github.com/borghei/Claude-Skills/blob/main/project-management/senior-pm/SKILL.md) 366 | 팀 규칙 필요 | 작업 개수만 세면 빠지는 공지·자료 취합·편집·검수까지 예상 소요 시간에 넣는다. 부담이 큰 사람부터 대안을 제시한다. |
| 12 | 아무도 못 맡는 일 보완 | [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md) 111.1K · [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/content-research-writer/SKILL.md) 9.5K | 팀 규칙 필요 | 빈 역할을 더 작은 작업으로 쪼갠다. AI가 자막이나 대본 초안을 맡고 사람이 검수하도록 제안한다. |
| 13 | 마감 역산과 일정 충돌 | [sprint-plan](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/sprint-plan/SKILL.md) 3.1K · [writing-plans](https://github.com/obra/superpowers/blob/main/skills/writing-plans/SKILL.md) 330.2K · [pre-mortem](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/pre-mortem/SKILL.md) 11.0K | 진행법 응용 | 기존 일정표를 읽고 첫 초안·중간 검토·최종 검수의 순서를 잡는다. 빠듯하면 범위를 줄이거나 병렬로 할 일을 제안한다. |
| 14 | 회의 시간 맞추기 | [recipe-find-free-time](https://github.com/googleworkspace/cli/blob/main/skills/recipe-find-free-time/SKILL.md) 33.1K · [running-meetings](https://github.com/RefoundAI/lenny-skills/blob/main/skills/running-meetings/SKILL.md) 275 | 진행법 응용 | 각자 가능한 구간을 받아 전원이 겹치는 시간을 먼저 찾는다. 안 맞으면 짧은 회의나 비동기 결정을 제안한다. |
| 15 | 알림과 정정·취소 | [recipe-schedule-recurring-event](https://github.com/googleworkspace/cli/blob/main/skills/recipe-schedule-recurring-event/SKILL.md) 29.0K · [daily-meeting-update](https://github.com/softaworks/agent-toolkit/blob/main/skills/daily-meeting-update/SKILL.md) 4.0K | 팀 규칙 필요 | 몇 시에 무엇을 알려 줄지 합의하고 같은 방의 일을 묶는다. 기한이 바뀌면 이전 알림을 취소한다. |

### 4. 진행과 조율

| 번호 | 단체방에서 할 일 | 스킬 원문과 개별 설치 수 | 판단 | 카톡에 가져올 부분 |
|---|---|---|---|---|
| 16 | 회의 준비와 진행 | [running-meetings](https://github.com/RefoundAI/lenny-skills/blob/main/skills/running-meetings/SKILL.md) 275 · [notion-meeting-intelligence](https://github.com/openai/skills/blob/main/skills/.curated/notion-meeting-intelligence/SKILL.md) 3.6K | 진행법 응용 | 이전 메모와 목적을 받아 오늘 결정할 안건을 하나로 좁힌다. 먼저 각자 생각을 듣고, 쟁점과 합의 내용을 구분한다. |
| 17 | 회의록과 할 일 추출 | [summarize-meeting](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/summarize-meeting/SKILL.md) 3.5K · [task-management](https://github.com/anthropics/knowledge-work-plugins/blob/main/productivity/skills/task-management/SKILL.md) 7.6K | 진행법 응용 | 전달한 대화나 메모에서 결정·보류·담당·기한을 뽑고 누락된 부분만 짚는다. |
| 18 | 진행 확인과 공지 | [daily-meeting-update](https://github.com/softaworks/agent-toolkit/blob/main/skills/daily-meeting-update/SKILL.md) 4.0K · [task-management](https://github.com/anthropics/knowledge-work-plugins/blob/main/productivity/skills/task-management/SKILL.md) 7.6K · [internal-comms](https://github.com/anthropics/skills/blob/main/skills/internal-comms/SKILL.md) 93.4K | 진행법 응용 | 각자 한 줄로 지금 상태와 다음 일을 받는다. 오늘 할 일, 막힌 일, 필요한 결정만 모아 안내한다. |
| 19 | 미응답·갈등·재분배 | [feedback-mastery](https://github.com/softaworks/agent-toolkit/blob/main/skills/feedback-mastery/SKILL.md) 4.0K · [retro](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/retro/SKILL.md) 3.0K | 팀 규칙 필요 | 관찰한 사실과 일정에 미칠 영향만 설명하고, 기한 조정·업무 축소·분담 지원 중 고르게 한다. |
| 20 | 파일 모으기와 버전 관리 | [file-organizer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/file-organizer/SKILL.md) 8.0K · [handoff](https://github.com/mattpocock/skills/blob/main/skills/productivity/handoff/SKILL.md) 1.2M | 진행법 응용 | 폴더가 없어도 파일명·링크·담당·버전을 받아 최신 후보를 보여 준다. 원본과 제출본을 구분한다. |
| 21 | 중간 점검과 내용 통일 | [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md) 111.1K · [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/content-research-writer/SKILL.md) 9.5K · [verification-before-completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md) 306.5K | 진행법 응용 | 공통 질문과 목차를 기준으로 주장과 출처, 웹툰 장면과 실제 화면을 대조한다. 한 번에 가장 큰 어긋남 한 건을 먼저 묻는다. |

### 5. 제작과 제출

| 번호 | 단체방에서 할 일 | 스킬 원문과 개별 설치 수 | 판단 | 카톡에 가져올 부분 |
|---|---|---|---|---|
| 22 | 자료 조사와 근거 관리 | [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/content-research-writer/SKILL.md) 9.5K · [notion-research-documentation](https://github.com/openai/skills/blob/main/skills/.curated/notion-research-documentation/SKILL.md) 4.1K | 진행법 응용 | 과제에 필요한 질문을 먼저 정한 뒤 자료명·원문 위치·근거·해석을 연결한다. 근거가 약하면 확인 질문을 남긴다. |
| 23 | 웹툰과 영상 시연 | [baoyu-comic](https://github.com/JimLiu/baoyu-skills/blob/main/skills/baoyu-comic/SKILL.md) 31.0K · [video-script](https://github.com/exiao/skills/blob/main/video/video-script/SKILL.md) 미확인 | 진행법 응용 | 문제 장면 → 조선배의 질문 → 팀원의 선택 → 달라진 결과를 컷으로 만든다. 콘티가 정해지면 녹화·내레이션·자막·편집 순서를 맞춘다. |
| 24 | 보고서·PPT·대본·리허설 | [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md) 111.1K · [pptx](https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md) 273.2K · [baoyu-slide-deck](https://github.com/JimLiu/baoyu-skills/blob/main/skills/baoyu-slide-deck/SKILL.md) 32.5K | 진행법 응용 | 발표가 있을 때만 청중과 시간을 확인한다. 목차, 슬라이드별 한 문장, 근거, 발표자와 예상 질문을 묶는다. |
| 25 | 최종 점검과 제출 확인 | [verification-before-completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md) 306.5K · [test-scenarios](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/test-scenarios/SKILL.md) 3.3K | 진행법 응용 | 필수 양식, 시간, 최신 버전, 공유 권한과 실제 실행 증거를 한 항목씩 검토한다. 미확인 항목을 먼저 말한다. |
| 26 | 회고와 다음 팀 인계 | [retro](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/retro/SKILL.md) 3.0K · [handoff](https://github.com/mattpocock/skills/blob/main/skills/productivity/handoff/SKILL.md) 1.2M | 진행법 응용 | 잘된 점, 막힌 점, 다음에 고칠 일 딱 하나를 남긴다. 공유할 요약은 팀이 고른다. |

## 조선배에 먼저 반영할 다섯 가지

1. **첫인사와 다음 질문** — [Superpowers의 brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md)은 이미 제공된 문맥을 먼저 읽는다. [grill-me](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md)가 호출하는 [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md)은 질문 사이의 선후 관계를 따진다. 둘을 결합해, 명단이 비었다면 이름만 묻고 브레인스토밍을 요청한 팀에는 바로 첫 장면을 묻는다.
2. **자료가 있을 때와 없을 때** — [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md)의 자유 입력을 명단, 주제 후보, 기존 분담표, 일정표, 회의 메모, 초안에 각각 적용한다. 받은 자료는 읽고 필요한 사실만 확인한다. “없어”라는 답을 받으면 같은 자료를 다시 요구하지 않는다.
3. **결정과 실제 행동 연결** — [summarize-meeting](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/summarize-meeting/SKILL.md)과 [sprint-plan](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/sprint-plan/SKILL.md)을 묶어 정해진 내용, 맡은 사람, 첫 초안 기한을 남긴다. 담당자 제안은 본인이 동의할 때까지 초안이다. 진행을 시작했다는 답을 받아야 실제 착수로 센다.
4. **한 사람에게 몰린 일과 공백** — [feedback-mastery](https://github.com/softaworks/agent-toolkit/blob/main/skills/feedback-mastery/SKILL.md)로 재촉 문구를 바꾸고 [task-management](https://github.com/anthropics/knowledge-work-plugins/blob/main/productivity/skills/task-management/SKILL.md)처럼 남의 응답을 기다리는 일과 실제로 진행 중인 일을 구분한다. 강점·희망·가용 시간·숨은 업무를 같이 보는 규칙은 조선배가 맡는다.
5. **웹툰에서 실제 시연까지** — [baoyu-comic](https://github.com/JimLiu/baoyu-skills/blob/main/skills/baoyu-comic/SKILL.md)의 컷 설계와 [verification-before-completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md)의 증거 확인을 이어 붙인다. 웹툰에서 보여 준 문제가 녹화한 조선배 화면에서 정말 해결되는지 확인한다.

**특히 투표는 카톡방 안에서 처리한다.** [live-polls 원문](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/live-polls/SKILL.md)은 외부 제품을 기본으로 안내하며 [개별 설치 수는 235건](https://www.skills.sh/phuryn/pm-skills)이다. 저장소 인지도와 개별 스킬의 보급 정도가 크게 달라서 질문 설계만 참고한다. 카톡 기본 투표를 팀원이 열고 결과를 알려 주는 경우, 조선배가 방 안의 공개 답을 각각 집계하는 경우를 구분한다. 두 경로의 표를 섞지 않는다.

[단체방용 진행안과 4인 영상팀 대화 예시](../builder/kakao-group-playbook.md)에서 각 질문, 보류 기준, 조선배 도구, 카카오톡 연동 전후 차이를 확인할 수 있다.

## 조사 범위와 판단 기준

- 팀의 기존 기획서, 퍼실리테이션 설계안, A~D조 문제 사례에서 필요한 일을 먼저 추출했다. 이후 GitHub의 개별 `SKILL.md`와 배포처, [Agent Skills 명세](https://agentskills.io/specification), [카카오톡 봇 문서](https://developers.kakao.com/docs/ko/bot/common)를 대조했다. 명세상의 스킬은 지시문과 선택적인 코드·자료를 묶은 단위다. 투표권이나 알림 발송 권한은 따로 구현하고 검증해야 한다.
- 최종 비교 대상은 GitHub 14개 저장소의 스킬 36개다. 34개에서 개별 설치 지표를 확인했고, 나머지는 미확인으로 적었다. 비교를 위해 설치 1만 건 이상을 널리 설치된 후보로 분류하면 16개다. 이 기준은 이번 조사에서 정한 참고선이다. 설치 수가 작아도 기능이 정확히 맞으면 보존했다.
- GitHub 저장소 메인 화면의 별 수와 skills.sh의 개별 **Installs** 표기를 사용했다. 상세 페이지가 열리지 않은 live-polls는 저장소별 목록에 나온 해당 스킬의 숫자를 썼다. 주간 설치 수와 저장소 전체 설치 수는 섞지 않았다. 페이지별 갱신 시점과 반올림 차이가 있고, 일괄 설치가 개별 수치에 영향을 줄 수 있다.
- 조장 수락, 개인 희망 반영, 미응답자의 대안 합의까지 한꺼번에 다루는 보급도 높은 단일 스킬은 조사한 범위에서 찾지 못했다. [Atlassian의 역할과 책임 정하기](https://www.atlassian.com/team-playbook/plays/roles-and-responsibilities)와 [협업 약속 만들기](https://www.atlassian.com/team-playbook/plays/working-agreements)는 워크숍 진행법을 보완하는 자료다. 이 둘은 GitHub 스킬 수에 넣지 않았다.
- [카카오 단체방 버튼과 명령어](https://developers.kakao.com/docs/ko/bot/common), [메시지 이벤트](https://developers.kakao.com/docs/ko/bot/gateway), [메시지 API](https://developers.kakao.com/docs/ko/bot/rest-api)를 기준으로 적용 범위를 좁혔다. [MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview)는 지원하는 호스트 안의 시연 수단이다. 카톡에서 같은 HTML 화면이 뜬다고 가정하지 않는다.
- 원문은 설계를 위한 참고 자료다. 패키지를 설치하거나 다른 서비스에 자료를 보내지 않았다. 향후 코드·문구를 실제로 편입할 때는 해당 버전의 라이선스, 저작권 고지, 도구 권한, 외부 전송을 다시 대조한다. 예를 들어 [Superpowers](https://github.com/obra/superpowers/blob/main/LICENSE), [PM Skills](https://github.com/phuryn/pm-skills/blob/main/LICENSE), [Baoyu](https://github.com/JimLiu/baoyu-skills/blob/main/LICENSE)는 확인한 원문에 MIT 조건이 있다.

<a id="출처와선정근거"></a>
## 출처와 선정 근거

### [tomzx/agents](https://github.com/tomzx/agents) · GitHub ★ 18

- [create-team-charter](https://github.com/tomzx/agents/blob/main/skills/create-team-charter/SKILL.md) · 설치 수 미확인 — 목적·책임·운영 약속을 한 장으로 정리한다. 긴 회사용 양식은 생략한다.

### [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) · GitHub ★ 37.7k

- [memory-management](https://github.com/anthropics/knowledge-work-plugins/blob/main/productivity/skills/memory-management/SKILL.md) · [설치 8.0K](https://www.skills.sh/anthropics/knowledge-work-plugins/memory-management) — 별칭과 프로젝트 용어를 기억하는 구조를 참고한다. 타 방의 인물 프로필을 섞지 않는다.
- [task-management](https://github.com/anthropics/knowledge-work-plugins/blob/main/productivity/skills/task-management/SKILL.md) · [설치 7.6K](https://skills.sh/anthropics/knowledge-work-plugins/task-management) — 진행 중·다른 사람 대기·나중에·완료를 구분한다. TASKS.md 관리 방식을 팀 상태로 옮긴다.

### [obra/superpowers](https://github.com/obra/superpowers) · GitHub ★ 334.4k

- [brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md) · [설치 458.3K](https://skills.sh/obra/superpowers/brainstorming) — 기존 자료 확인, 미결 질문, 대안 비교, 이해한 내용 되짚기 순서만 가져온다. 개발 승인 절차는 생략한다.
- [writing-plans](https://github.com/obra/superpowers/blob/main/skills/writing-plans/SKILL.md) · [설치 330.2K](https://skills.sh/obra/superpowers/writing-plans) — 작은 산출물과 검증 방법을 짝짓는다. 코드 작업이나 커밋 단위 지시는 가져오지 않는다.
- [verification-before-completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md) · [설치 306.5K](https://skills.sh/obra/superpowers/verification-before-completion) — 완료를 말하기 전에 직접 확인한 증거가 있는지 점검한다. 팀플에서는 열람·재생·접수 근거를 쓴다.

### [mattpocock/skills](https://github.com/mattpocock/skills) · GitHub ★ 342.0k

- [grill-me](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) · [설치 1.7M](https://www.skills.sh/mattpocock/skills/grill-me) — 인터뷰를 시작하는 짧은 진입점이다. 동작의 핵심은 아래 grilling에 있다.
- [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) · [설치 1.2M](https://www.skills.sh/mattpocock/skills/grilling) — 선행 결정이 끝난 질문만 고른다. 원문은 묶어서 묻지만 카톡에서는 한 번에 한 문항으로 줄인다.
- [handoff](https://github.com/mattpocock/skills/blob/main/skills/productivity/handoff/SKILL.md) · [설치 1.2M](https://www.skills.sh/mattpocock/skills/handoff) — 확정 내용·미결 사항·다음 행동을 넘긴다. 요약은 최신 상태와 다시 대조한다.

### [anthropics/skills](https://github.com/anthropics/skills) · GitHub ★ 205.5k

- [doc-coauthoring](https://github.com/anthropics/skills/blob/main/skills/doc-coauthoring/SKILL.md) · [설치 111.1K](https://skills.sh/anthropics/skills/doc-coauthoring) — 자유로운 자료 입력, 부분별 합의, 배경을 모르는 독자의 재검토를 연결한다.
- [pdf](https://github.com/anthropics/skills/blob/main/skills/pdf/SKILL.md) · [설치 246.5K](https://skills.sh/anthropics/skills/pdf) — 읽을 수 있는 PDF의 표와 본문을 구분한다. 카카오톡 파일 접근 권한을 주는 기능은 없다.
- [internal-comms](https://github.com/anthropics/skills/blob/main/skills/internal-comms/SKILL.md) · [설치 93.4K](https://skills.sh/anthropics/skills/internal-comms) — 상황에 맞게 진행·계획·문제를 짧은 공지로 쓴다. 작성과 실제 전송을 나눈다.
- [pptx](https://github.com/anthropics/skills/blob/main/skills/pptx/SKILL.md) · [설치 273.2K](https://skills.sh/anthropics/skills/pptx) — 편집 가능한 슬라이드 구성과 시각적 점검에 쓴다. 발표가 있는 경우에만 참고한다.

### [openai/skills](https://github.com/openai/skills) · GitHub ★ 29.4k

- [notion-spec-to-implementation](https://github.com/openai/skills/blob/main/skills/.curated/notion-spec-to-implementation/SKILL.md) · [설치 3.6K](https://skills.sh/openai/skills/notion-spec-to-implementation) — 요구사항을 검수 기준과 세부 작업으로 바꾼다. 실제 Notion 읽기·쓰기는 제외한다.
- [notion-meeting-intelligence](https://github.com/openai/skills/blob/main/skills/.curated/notion-meeting-intelligence/SKILL.md) · [설치 3.6K](https://skills.sh/openai/skills/notion-meeting-intelligence) — 참석자와 목표를 보고 사전 읽을거리와 시간별 안건을 준비한다. 원문의 Notion 탐색은 선택이다.
- [notion-research-documentation](https://github.com/openai/skills/blob/main/skills/.curated/notion-research-documentation/SKILL.md) · [설치 4.1K](https://skills.sh/openai/skills/notion-research-documentation) — 서로 다른 자료의 공통점·차이·출처를 묶는다. Notion 자료 없이도 같은 질문을 쓴다.

### [phuryn/pm-skills](https://github.com/phuryn/pm-skills) · GitHub ★ 28.6k

- [brainstorm-okrs](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/brainstorm-okrs/SKILL.md) · [설치 3.3K](https://www.skills.sh/phuryn/pm-skills/brainstorm-okrs) — 목표와 관찰할 수 있는 결과를 분리한다. 학생에게 기업용 OKR 작성을 요구하지 않는다.
- [brainstorm-ideas-new](https://github.com/phuryn/pm-skills/blob/main/pm-product-discovery/skills/brainstorm-ideas-new/SKILL.md) · [설치 3.8K](https://www.skills.sh/phuryn/pm-skills/brainstorm-ideas-new) — 관점을 바꿔 아이디어를 넓힌다. 학생·시청자·제작자 시점을 쓰고 가상 팀원 답변을 만들지 않는다.
- [prioritization-frameworks](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/prioritization-frameworks/SKILL.md) · [설치 10.6K](https://skills.sh/phuryn/pm-skills/prioritization-frameworks) — 효과와 노력으로 후보를 비교한다. 복잡한 점수표는 필요할 때만 쓴다.
- [pre-mortem](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/pre-mortem/SKILL.md) · [설치 11.0K](https://skills.sh/phuryn/pm-skills/pre-mortem) — 실패했다고 가정하고 이유를 찾는다. 편집 지연과 링크 접근 실패를 미리 막는 데 쓴다.
- [live-polls](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/live-polls/SKILL.md) · [설치 235 · 목록 기준](https://www.skills.sh/phuryn/pm-skills) — 질문·선택 수·결정 방식을 먼저 정한다. 원문의 AskOne 기본 설정은 도입하지 않는다.
- [summarize-meeting](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/summarize-meeting/SKILL.md) · [설치 3.5K](https://www.skills.sh/phuryn/pm-skills/summarize-meeting) — 회의에서 결정, 우려, 실행 항목, 담당, 기한을 분리한다. 동의하지 않은 담당자는 미정으로 둔다.
- [sprint-plan](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/sprint-plan/SKILL.md) · [설치 3.1K](https://skills.sh/phuryn/pm-skills/sprint-plan) — 가용 시간과 선행 작업을 반영하고 검수 여유를 남긴다. 학생 팀에서는 스토리 포인트를 분으로 바꾼다.
- [retro](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/retro/SKILL.md) · [설치 3.0K](https://skills.sh/phuryn/pm-skills/retro) — 잘된 일과 바꿀 일을 분리하고 개선 행동에 담당과 확인일을 붙인다.
- [test-scenarios](https://github.com/phuryn/pm-skills/blob/main/pm-execution/skills/test-scenarios/SKILL.md) · [설치 3.3K](https://www.skills.sh/phuryn/pm-skills/test-scenarios) — 정상 흐름 외에 경계·실패 조건을 검사한다. 마감 초과, 링크 권한, 최종본 혼동을 대입한다.

### [borghei/Claude-Skills](https://github.com/borghei/Claude-Skills) · GitHub ★ 1.3k

- [senior-pm](https://github.com/borghei/Claude-Skills/blob/main/project-management/senior-pm/SKILL.md) · [설치 366](https://skills.sh/borghei/claude-skills/senior-pm) — 수요가 가용 시간을 넘는 지점을 찾는다. 기업의 예산과 시급 기반 추정은 제외한다.

### [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) · GitHub ★ 81.2k

- [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/content-research-writer/SKILL.md) · [설치 9.5K](https://skills.sh/composiohq/awesome-claude-skills/content-research-writer) — 목차·주장·인용 근거를 연결하고 부분별 의견을 받는다. 출처는 직접 확인한다.
- [file-organizer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/file-organizer/SKILL.md) · [설치 8.0K](https://skills.sh/composiohq/awesome-claude-skills/file-organizer) — 파일 분류와 중복 확인을 참고한다. 원본을 자동 이동하거나 삭제하지 않는다.

### [googleworkspace/cli](https://github.com/googleworkspace/cli) · GitHub ★ 32.7k

- [recipe-find-free-time](https://github.com/googleworkspace/cli/blob/main/skills/recipe-find-free-time/SKILL.md) · [설치 33.1K](https://www.skills.sh/googleworkspace/cli/recipe-find-free-time) — 공통 가능 시간 계산 방식만 본다. 원본 실행은 Google Workspace CLI와 권한이 필요하다.
- [recipe-schedule-recurring-event](https://github.com/googleworkspace/cli/blob/main/skills/recipe-schedule-recurring-event/SKILL.md) · [설치 29.0K](https://skills.sh/googleworkspace/cli/recipe-schedule-recurring-event) — 반복 간격과 종료 조건을 참고한다. Google 일정 생성과 카톡 알림은 서로 별개다.

### [RefoundAI/lenny-skills](https://github.com/RefoundAI/lenny-skills) · GitHub ★ 1.6k

- [running-meetings](https://github.com/RefoundAI/lenny-skills/blob/main/skills/running-meetings/SKILL.md) · [설치 275](https://www.skills.sh/refoundai/lenny-skills/running-meetings) — 회의 목적, 어떤 결정을 누가 내릴지, 회의로 남겨야 할 결과를 묻는다.

### [softaworks/agent-toolkit](https://github.com/softaworks/agent-toolkit) · GitHub ★ 2.8k

- [daily-meeting-update](https://github.com/softaworks/agent-toolkit/blob/main/skills/daily-meeting-update/SKILL.md) · [설치 4.0K](https://skills.sh/softaworks/agent-toolkit/daily-meeting-update) — 한 일·할 일·막힌 일을 짧게 수집한다. Git 이력은 가져오지 않는다.
- [feedback-mastery](https://github.com/softaworks/agent-toolkit/blob/main/skills/feedback-mastery/SKILL.md) · [설치 4.0K](https://skills.sh/softaworks/agent-toolkit/feedback-mastery) — 상황, 관찰한 행동, 영향, 후속 대화로 구성한다. 의도나 인성을 평가하지 않는다.

### [JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills) · GitHub ★ 28.3k

- [baoyu-comic](https://github.com/JimLiu/baoyu-skills/blob/main/skills/baoyu-comic/SKILL.md) · [설치 31.0K](https://skills.sh/jimliu/baoyu-skills/baoyu-comic) — 주인공과 장면의 일관성을 잡고 컷별 구도·대사를 정한다. 이미지 생성은 별도 환경에서 수행한다.
- [baoyu-slide-deck](https://github.com/JimLiu/baoyu-skills/blob/main/skills/baoyu-slide-deck/SKILL.md) · [설치 32.5K](https://skills.sh/jimliu/baoyu-skills/baoyu-slide-deck) — 청중과 발표 목표에 맞춰 장표별 핵심과 시각 흐름을 잡는다. 이미지 생성은 별도다.

### [exiao/skills](https://github.com/exiao/skills) · GitHub ★ 40

- [video-script](https://github.com/exiao/skills/blob/main/video/video-script/SKILL.md) · 설치 수 미확인 — 컷별 시간, 화면, 소리, 자막의 짝을 잡는다. 특정 영상 생성 도구나 광고 문법은 제외한다.

## 시연에서 제외한 후보

- [Remotion의 제작 스킬](https://github.com/remotion-dev/skills/blob/main/skills/remotion-best-practices/SKILL.md)은 [설치 규모](https://skills.sh/remotion-dev/skills/remotion-best-practices)가 크지만 코드 기반 영상 제작 절차가 중심이다. 이번 시연은 팀플 문제를 웹툰으로 구성하고 촬영·편집에 넘기는 과정까지 다룬다.
- [MCP Apps의 add-app-to-server](https://github.com/modelcontextprotocol/ext-apps/blob/main/plugins/mcp-apps/skills/add-app-to-server/SKILL.md)는 기존 도구에 화면을 붙이는 개발자용 참고 자료다. 카톡방 이용자가 설치할 기능에서 제외했다.
- [회의 발화 분석](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/meeting-insights-analyzer/SKILL.md)은 발언량이나 대화 습관을 다룬다. 명시적으로 전달된 일부 발화만 가지고 팀원의 성실도나 기여도를 판단하기에는 근거가 부족하다.
