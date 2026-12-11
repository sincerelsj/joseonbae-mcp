# 선택 연동

프로젝트 정보 하단에서 연결용 프로젝트 ID를 확인할 수 있다. 프로젝트마다 접근 키를 따로 발급하며, 외부 계정은 서버 설정에 지정한 프로젝트에서만 사용한다. 현재 서버 한 개가 연결할 수 있는 외부 계정은 서비스별 한 팀이다.

| 기능 | 사용한 기존 도구 | 필요한 설정 |
| --- | --- | --- |
| 팀 채널 공지 | Slack Web API · chat.postMessage | SLACK_TEAM_PROJECT와 SLACK_CHANNEL_ID를 지정한다. SLACK_BOT_TOKEN은 서버 시크릿에만 넣는다. 대표가 채널과 내용을 보고 전송을 확인해야 한다. |
| 제출물 준비 | python-pptx, Markdown, SRT, Python unittest | 외부 계정이 없어도 제작 파일 ZIP을 받는다. 영상은 컷과 자막, 개발은 시작 코드와 테스트가 제공된다. |
| Google Drive 문서 읽기 | Google의 read_file_content MCP 도구 | GOOGLE_TEAM_PROJECT에 프로젝트 ID, GOOGLE_USER_CREDENTIALS에 사용자가 승인한 OAuth authorized_user JSON 파일 경로를 설정한다. 단기 테스트는 GOOGLE_MCP_ACCESS_TOKEN도 지원한다. |
| Google Calendar 회의 확정 | Google의 create_event, list_events MCP 도구 | 같은 OAuth 설정과 GOOGLE_TEAM_CALENDAR에 쓰기 권한이 있는 캘린더 ID가 필요하다. 전원 공통 후보를 대표가 확정하면 등록한다. |
| Notion에 승인본 기록 | Notion 공식 REST API의 하위 블록 조회와 페이지 생성 | NOTION_TEAM_PROJECT, NOTION_TOKEN, NOTION_PARENT_ID를 설정한다. 대상 상위 페이지를 내부 연결에 공유하고 읽기·콘텐츠 추가 권한을 부여한다. |

Google Cloud 프로젝트에서 사용할 Workspace API와 MCP 서비스를 활성화하고 해당 도구가 요구하는 사용자 OAuth 범위를 승인한다. 자격 증명은 서버 환경이나 별도 파일에서 읽는다. [Google Workspace MCP 설정](https://developers.google.com/workspace/guides/configure-mcp-servers) · [Drive 도구](https://developers.google.com/workspace/drive/api/reference/mcp/tools_list/read_file_content) · [Calendar 도구](https://developers.google.com/workspace/calendar/api/v3/reference/mcp/tools_list/create_event) · [Notion 연결](https://developers.notion.com/guides/connections-and-tokens/internal-connections)
