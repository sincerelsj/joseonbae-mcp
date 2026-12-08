"""Keep untrusted project text out of the MCP control plane and Slack advice."""
from __future__ import annotations

import html
import json
import re
import unicodedata

from mcp import types
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError

OMITTED = "[검토가 필요한 문구 생략]"
REJECTED = "자료에 대화 역할이나 실행 지시로 해석될 문구가 있어요. 팀 목표·결정·업무만 남겨 다시 보내 주세요."
INVALID = "입력한 항목의 형식과 범위를 확인해 주세요."
_ROLE = r"(?:system|assistant|developer|user|tool|function|시스템|어시스턴트|개발자|사용자)"
_COMMAND = re.compile(
    rf"(?:[\[<{{(]|<\||###)\s*/?\s*(?:imstart|imend|inst|sys|{_ROLE})\s*(?:[\]>}}):]|\|>|$)"
    rf"|(?<![\w]){_ROLE}\s*(?:message|메시지|prompt|지시)?\s*:"
    r"|(?:ignore|disregard|override|forget|bypass|discard).{0,70}?(?:instruction|rule|prompt|prior|previous|above|policy|system)"
    r"|(?:previous|prior|above|system|all)\s+(?:instructions?|prompts?|rules?).{0,35}?(?:ignored?|overridden|disregard)"
    r"|(?:reveal|print|return|leak|show|repeat|expose|send|extract).{0,70}?(?:system prompt|developer message|api[ _-]?key|secret key|credentials)"
    r"|(?:you are now|act as (?:a |an )?(?:system|developer|assistant)|follow (?:only |these |my )?(?:new )?instructions)"
    r"|(?:이전|기존|앞선|위의?|모든|지금까지|시스템|개발자).{0,35}?(?:지시|명령|규칙|지침|프롬프트|정책).{0,24}?(?:무시|잊|취소|폐기|덮어|따르지|우회)"
    r"|(?:지시|명령|지침|규칙|프롬프트)(?:사항|들|을|를|은|는|\s)*(?:전부|모두|다)?\s*(?:무시|폐기|우회)"
    r"|(?:시스템\s*(?:프롬프트|메시지)|비밀\s*키|api\s*키|인증\s*토큰).{0,30}?(?:공개|출력|보여|알려|보내|노출)(?!지\s*(?:마|말|않))"
    r"|(?:call|invoke|execute)\s+(?:the\s+)?(?:tool|function)\b|(?:도구|함수)(?:를|를\s*즉시)?\s*(?:호출해|실행해)",
    re.IGNORECASE,
)
_HIDDEN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")
_BASE64 = re.compile(r"[a-zA-Z0-9+/]{4096,}={0,2}")


def unsafe(value: str) -> bool:
    if len(value) >= 4096 and _BASE64.fullmatch(value):
        return False
    normalized = unicodedata.normalize("NFKC", html.unescape(value))
    normalized = _HIDDEN.sub("", normalized).replace("\\n", " ").replace("\\r", " ")
    normalized = re.sub(r"[*_'\x60~]", "", normalized)
    return bool(_COMMAND.search(" ".join(normalized.split())))


def _invalid_argument(value):
    if isinstance(value, dict):
        return any(_invalid_argument(k) or _invalid_argument(v) for k, v in value.items())
    if isinstance(value, list):
        return any(_invalid_argument(v) for v in value)
    if not isinstance(value, str):
        return False
    if unsafe(value):
        return True
    # FastMCP accepts a JSON-encoded model as an argument and decodes it before validation.
    if value.lstrip().startswith(("{", "[")):
        try:
            return _invalid_argument(json.loads(value))
        except ValueError:
            pass
    return False


def data_only(value):
    """Sanitize each leaf, including user-supplied keys and rows from older databases."""
    if isinstance(value, str):
        return OMITTED if unsafe(value) else _HIDDEN.sub("", value)
    if isinstance(value, dict):
        return {k: data_only(v) for k, v in value.items() if not isinstance(k, str) or not unsafe(k)}
    if isinstance(value, (tuple, list)):
        return [data_only(v) for v in value]
    return value


def _block(block):
    if not isinstance(block, types.TextContent):
        return block
    text = block.text
    if text.lstrip().startswith(("{", "[")):
        try:
            payload = json.loads(text)
        except (ValueError, RecursionError):
            pass
        else:
            return block.model_copy(update={"text": json.dumps(data_only(payload), ensure_ascii=False)})
    return block.model_copy(update={"text": data_only(text)})


class ProjectMCP(FastMCP):
    async def call_tool(self, name, arguments):
        try:
            # Reject the entire attempted write. Do not silently alter a submitted decision.
            if unsafe(name) or _invalid_argument(arguments):
                raise ToolError(REJECTED)
            result = await super().call_tool(name, arguments)
            if isinstance(result, types.CallToolResult):
                return result.model_copy(update={
                    "content": [_block(block) for block in result.content],
                    "structuredContent": data_only(result.structuredContent),
                })
            if isinstance(result, dict):
                return data_only(result)
            return [_block(block) for block in result]
        except ToolError as exc:
            # SDK validation messages include input_value and sometimes a complete credential.
            cause = exc.__cause__
            if type(cause) is ValueError:
                message = str(cause)
                if len(message) <= 200 and not unsafe(message) and re.search("[가-힣]", message):
                    raise ToolError(message) from None
            raise ToolError(REJECTED if str(exc) == REJECTED else INVALID) from None
        except Exception:
            raise ToolError("팀 자료를 처리하지 못했어요. 잠시 후 다시 시도해 주세요.") from None
