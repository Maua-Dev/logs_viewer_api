from src.shared.helpers.errors.controller_errors import WrongTypeParameter
from src.shared.helpers.errors.domain_errors import EntityError
from src.shared.helpers.external_interfaces.external_interface import IRequest, IResponse
from src.shared.helpers.external_interfaces.http_codes import OK, BadRequest, InternalServerError
from src.shared.helpers.functions.environment_parser import parse_environment
from .list_projects_usecase import ListProjectsUsecase
from .list_projects_viewmodel import ListProjectsViewmodel


class ListProjectsController:

    def __init__(self, usecase: ListProjectsUsecase):
        self.ListProjectsUsecase = usecase

    def __call__(self, request: IRequest) -> IResponse:
        try:
            environment = parse_environment(request.data.get("environment"))
            projects = self.ListProjectsUsecase(environment=environment)
            return OK(ListProjectsViewmodel(projects).to_dict())

        except (WrongTypeParameter, EntityError) as err:
            return BadRequest(body=err.message)

        except Exception as err:
            return InternalServerError(body=err.args[0] if err.args else str(err))
