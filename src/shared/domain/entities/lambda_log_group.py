from typing import Optional

from pydantic import BaseModel, ValidationError

from src.shared.domain.enums.component_kind_enum import ComponentKindEnum
from src.shared.helpers.errors.domain_errors import EntityError


class LambdaLogGroup(BaseModel):
    """Log group de uma Lambda, já associado ao projeto/componente (repo) dono dela."""

    def __init__(self, **data):
        try:
            super().__init__(**data)
        except ValidationError as err:
            raise EntityError(str(err.errors()[0]["loc"][0])) from err

    log_group_name: str  # ex: /aws/lambda/create_booking-ReservationStackApi-dev
    function_name: str  # log_group_name sem o prefixo /aws/lambda/
    project_id: str
    component_repo: Optional[str] = None  # repo dono (ex: reservation_api); None para "others"
    component_kind: Optional[ComponentKindEnum] = None
    module: str  # módulo/rota (ex: create_booking)
    stage: Optional[str] = None  # dev | homolog | prod, quando dá para inferir pelo nome
