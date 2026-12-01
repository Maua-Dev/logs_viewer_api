from src.shared.helpers.external_interfaces.external_interface import IRequest, IResponse
from src.shared.helpers.external_interfaces.http_codes import OK, InternalServerError
from .list_projects_usecase import ListProjectsUsecase
from .list_projects_viewmodel import ListProjectsViewmodel


class ListProjectsController:

    def __init__(self, usecase: ListProjectsUsecase):
        self.ListProjectsUsecase = usecase

    def __call__(self, request: IRequest) -> IResponse:
        try:
            projects = self.ListProjectsUsecase()
            return OK(ListProjectsViewmodel(projects).to_dict())

        except Exception as err:
            return InternalServerError(body=err.args[0] if err.args else str(err))
