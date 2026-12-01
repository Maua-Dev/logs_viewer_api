from typing import Optional

from pydantic import BaseModel, ValidationError

from src.shared.domain.enums.log_level_enum import LogLevelEnum
from src.shared.helpers.errors.domain_errors import EntityError


class LogEvent(BaseModel):
    """Uma linha de log do CloudWatch já interpretada (nível e request id extraídos)."""

    def __init__(self, **data):
        try:
            super().__init__(**data)
        except ValidationError as err:
            raise EntityError(str(err.errors()[0]["loc"][0])) from err

    event_id: str
    timestamp: int  # epoch em milissegundos
    message: str
    log_stream_name: str
    level: LogLevelEnum
    request_id: Optional[str] = None
    log_group_name: Optional[str] = None
