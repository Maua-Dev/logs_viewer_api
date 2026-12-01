from typing import List

from pydantic import BaseModel, ValidationError

from src.shared.domain.enums.component_kind_enum import ComponentKindEnum
from src.shared.helpers.errors.domain_errors import EntityError


class ProjectComponent(BaseModel):
    """
    Um repositório que faz parte de um projeto (ex: reservation_api é o back do projeto reservation).
    `match` guarda os prefixos de STACK_NAME / function_name usados para achar os log groups dele.
    """

    def __init__(self, **data):
        try:
            super().__init__(**data)
        except ValidationError as err:
            raise EntityError(str(err.errors()[0]["loc"][0])) from err

    repo: str
    kind: ComponentKindEnum
    match: List[str]


class Project(BaseModel):
    def __init__(self, **data):
        try:
            super().__init__(**data)
        except ValidationError as err:
            raise EntityError(str(err.errors()[0]["loc"][0])) from err

    project_id: str
    name: str
    components: List[ProjectComponent]
