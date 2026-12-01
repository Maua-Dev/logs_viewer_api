import json
import re
from typing import Optional

from src.shared.domain.enums.log_level_enum import LogLevelEnum

_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_REQUEST_ID_REGEXES = (
    re.compile(rf"RequestId:\s*({_UUID})"),  # START / END / REPORT RequestId: <uuid>
    re.compile(rf"\t({_UUID})\t"),  # [INFO]\t<data>\t<uuid>\t<mensagem> (logger do runtime)
)
_PLATFORM_REGEX = re.compile(r"^(START|END|REPORT|INIT_START|RESTORE_START) ")
_ERROR_REGEX = re.compile(r"\[ERROR\]|\bERROR\b|\bCRITICAL\b|\bFATAL\b|Traceback \(most recent call last\)|Task timed out|Runtime\.|\bException\b")
_WARNING_REGEX = re.compile(r"\[WARN(ING)?\]|\bWARN(ING)?\b")
_DEBUG_REGEX = re.compile(r"\[DEBUG\]|\bDEBUG\b")

_JSON_LEVELS = {
    "DEBUG": LogLevelEnum.DEBUG,
    "INFO": LogLevelEnum.INFO,
    "WARN": LogLevelEnum.WARNING,
    "WARNING": LogLevelEnum.WARNING,
    "ERROR": LogLevelEnum.ERROR,
    "CRITICAL": LogLevelEnum.ERROR,
    "FATAL": LogLevelEnum.ERROR,
}


def _try_json(message: str) -> Optional[dict]:
    stripped = message.strip()
    if not stripped.startswith("{"):
        return None
    try:
        parsed = json.loads(stripped)
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def detect_level(message: str) -> LogLevelEnum:
    """Deduz o nível do log: JSON estruturado (Powertools) primeiro, depois heurística por texto."""
    parsed = _try_json(message)
    if parsed is not None:
        raw_level = str(parsed.get("level") or parsed.get("levelname") or "").upper()
        if raw_level in _JSON_LEVELS:
            return _JSON_LEVELS[raw_level]

    if _PLATFORM_REGEX.match(message):
        return LogLevelEnum.PLATFORM
    if _ERROR_REGEX.search(message):
        return LogLevelEnum.ERROR
    if _WARNING_REGEX.search(message):
        return LogLevelEnum.WARNING
    if _DEBUG_REGEX.search(message):
        return LogLevelEnum.DEBUG
    return LogLevelEnum.INFO


def extract_request_id(message: str) -> Optional[str]:
    """Extrai o request id do Lambda (útil para seguir uma invocação específica)."""
    parsed = _try_json(message)
    if parsed is not None:
        for key in ("function_request_id", "request_id", "requestId", "aws_request_id"):
            value = parsed.get(key)
            if isinstance(value, str) and value:
                return value

    for regex in _REQUEST_ID_REGEXES:
        match = regex.search(message)
        if match:
            return match.group(1)
    return None
