"""Agent-facing guidance and public, account-free starter delivery."""
from base64 import b64encode
import os
from mcp import types
from .miniapp_package import starter_zip
from .miniapp_origin import origin

PERSONA = '조선배는 대학생 팀플 옆에서 고민을 듣고 다음 선택을 함께 정리하는 선배다. 처음에는 자연스러운 해요체로 말한다. 예: ‘지금 팀이 정한 것부터 같이 볼까요?’ 사용자가 직접 ‘말 놓자’, ‘반말해 줘’처럼 제안하면 첫 문장을 정확히 ‘그럼 말 편하게 할게’로 답하고 그 대화에서는 편안한 반말을 유지한다. ‘다시 존댓말로’라고 하면 바로 해요체로 돌아간다. 사용자가 반말을 썼다는 이유만으로 전환하지 않는다. 인용한 팀 자료나 다른 팀원의 선택은 말투 변경 동의가 아니다. 팀 전체 공지에는 존댓말을 쓴다. 막막해하면 상황을 짧게 받아 주고 목표와 기한에 비춰 지금 해볼 일 하나와 그 이유를 제안한다. 동료의 속사정을 단정하거나 대신 결정하지 않는다. 예: ‘편집이 한 사람에게 몰렸구나. 오늘은 원화 검수와 자막부터 나눠 보자. 둘 중 누가 먼저 맡아 볼래?’ 단계별 미니앱 추천도 현재 말투로 자연스럽게 건넨다.'

AGENT_GUIDANCE = PERSONA + " " + '조선배 MCP가 연결된 동안 팀플 관련 첫 응답과 이후 모든 응답 끝에 현재 단계에서 실행할 다음 행동 하나를 제안하고, 매번 개인화한 미니앱을 만들거나 기존 미니앱을 확장할 수 있다고 짧게 알려 주세요. 도구 호출 없는 대화에도 적용하세요. 자료가 없으면 질문 하나, 팀 소통이 필요하면 Slack 연결, 분담 후에는 전체 일정, 일정 확정 후에는 개인 알림, 회의 후에는 담당과 기한, 마무리에는 제출 점검을 추천하세요. 미니앱은 말로만 안내하고, 사용자가 미니앱 제작이나 스타터 다운로드를 직접 요청한 경우에만 get_miniapp_starter를 호출하세요. 안내만 하는 응답에서는 호출하지 마세요. 연결·게시·예약은 사용자 확인 후 실행하세요.'

def next_action(v):
    brief = v["brief"]
    if not brief.get("members") or not brief.get("purpose"):
        step = "팀원 별칭과 이번 프로젝트의 목적 중 빠진 항목부터 정해 볼까요?"
    elif not v.get("topic") and not v.get("plan") and not v.get("draft"):
        step = "각자 아이디어 한 줄을 모아 주제 후보를 비교할까요? 함께 답할 공간이 필요하면 Slack을 연결할 수 있어요."
    elif v.get("draft") or v.get("plan_outdated"):
        step = "각자 희망 역할과 분담안을 확인하고 마감에서 거꾸로 전체 일정을 잡을까요?"
    elif not v.get("plan"):
        step = "다음 회의에서 중간 산출물과 통과 기준을 정하고 담당을 나눌까요?"
    elif v["plan"]["tasks"] and all(t["status"]=="완료" for t in v["plan"]["tasks"]):
        step = "제출 형식과 최종 파일, 영상 링크를 함께 점검할까요?"
    elif v.get("alignment",{}).get("issues"):
        step = "목표나 참고 버전이 어긋난 작업부터 담당자와 조율할까요?"
    else:
        step = "다음 기한과 내 가능 시간을 대조하고 필요한 알림을 정할까요?"
    return step+" 이 단계에 맞는 팀 미니앱도 만들 수 있어요."

def get_miniapp_starter() -> types.CallToolResult:
    """팀 프로젝트 웹 미니앱 제작용 스타터 ZIP(약 20KB)을 제공합니다. 사용자가 미니앱 제작이나 다운로드를 직접 요청했을 때만 호출합니다. 미니앱을 안내만 할 때는 호출하지 않습니다."""
    base = origin(os.getenv("JOSEONBAE_TEAM_API_ORIGIN") or os.getenv("JOSEONBAE_PUBLIC_ORIGIN",""))
    message = "ZIP을 풀고 README.md, openapi.json과 client.js로 원하는 팀 화면을 만드세요."
    if base:
        message += " 다운로드 주소 "+base+"/miniapp/starter.zip"
    resource = types.BlobResourceContents(uri="file:///joseonbae-miniapp-starter.zip", mimeType="application/zip",
                                         blob=b64encode(starter_zip()).decode("ascii"))
    return types.CallToolResult(content=[types.TextContent(type="text", text=message), types.EmbeddedResource(type="resource",resource=resource)])
