from datetime import datetime, timezone
from typing import Any

from src.shared.helpers.errors.domain_errors import EntityError

# abaixo disso o valor está em segundos (epoch ms só chega a 1e11 no ano 1973)
_SECONDS_THRESHOLD = 100_000_000_000


def parse_time_to_epoch_ms(value: Any, field_name: str) -> int:
    """
    Aceita epoch em ms, epoch em segundos ou ISO 8601 (ex: 2026-12-01T10:00:00Z) e devolve epoch em ms.
    Datas ISO sem fuso são tratadas como UTC.
    """
    if isinstance(value, bool):
        raise EntityError(field_name)

    if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip().lstrip("-").isdigit()):
        number = int(float(value))
        if number < 0:
            raise EntityError(field_name)
        return number * 1000 if number < _SECONDS_THRESHOLD else number

    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as err:
            raise EntityError(field_name) from err
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return int(parsed.timestamp() * 1000)

    raise EntityError(field_name)
