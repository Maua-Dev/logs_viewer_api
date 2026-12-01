from src.shared.helpers.errors.controller_errors import MissingParameters, WrongTypeParameter
from src.shared.helpers.errors.domain_errors import EntityError
from src.shared.helpers.errors.usecase_errors import NoProjectFound
from src.shared.helpers.external_interfaces.external_interface import IRequest, IResponse
from src.shared.helpers.functions.environment_parser import parse_environment
from src.shared.helpers.external_interfaces.http_codes import OK, BadRequest, InternalServerError, NotFound
from .list_project_lambdas_usecase import ListProjectLambdasUsecase
from .list_project_lambdas_viewmodel import ListProjectLambdasViewmodel


class ListProjectLambdasController:

    def __init__(self, usecase: ListProjectLambdasUsecase):
        self.ListProjectLambdasUsecase = usecase

    def __call__(self, request: IRequest) -> IResponse:
        try:
            project_id = request.data.get("project_id")

            if project_id is None:
                raise MissingParameters("project_id")
            if not isinstance(project_id, str):
                raise WrongTypeParameter(
                    fieldName="project_id",
                    fieldTypeExpected="str",
                    fieldTypeReceived=type(project_id).__name__
                )

            environment = parse_environment(request.data.get("environment"))
            lambdas = self.ListProjectLambdasUsecase(project_id=project_id, environment=environment)
            return OK(ListProjectLambdasViewmodel(lambdas).to_dict())

        except NoProjectFound as err:
            return NotFound(body=err.message)
        except MissingParameters as err:
            return BadRequest(body=err.message)
        except WrongTypeParameter as err:
            return BadRequest(body=err.message)
        except EntityError as err:
            return BadRequest(body=err.message)
        except Exception as err:
            return InternalServerError(body=err.args[0] if err.args else str(err))
