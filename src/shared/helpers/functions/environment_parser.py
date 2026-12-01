from typing import Any

from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.helpers.errors.controller_errors import WrongTypeParameter
from src.shared.helpers.errors.domain_errors import EntityError

DEFAULT_ENVIRONMENT = EnvironmentEnum.PRD


def parse_environment(value: Any) -> EnvironmentEnum:
    """Lê o parâmetro `environment` (DEV, HML ou PRD, sem diferenciar maiúsculas). Ausente = PRD."""
    if value is None or value == "":
        return DEFAULT_ENVIRONMENT
    if not isinstance(value, str):
        raise WrongTypeParameter(
            fieldName="environment",
            fieldTypeExpected="str",
            fieldTypeReceived=type(value).__name__,
        )
    try:
        return EnvironmentEnum(value.strip().upper())
    except ValueError as err:
        raise EntityError("environment") from err
