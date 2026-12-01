from src.modules.list_projects.app.list_projects_controller import ListProjectsController
from src.modules.list_projects.app.list_projects_usecase import ListProjectsUsecase
from src.shared.helpers.external_interfaces.http_models import HttpRequest
from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock


class Test_ListProjectsController:
    def test_list_projects(self):
        controller = ListProjectsController(ListProjectsUsecase(LogRepositoryMock(), ProjectRepositoryMock()))

        response = controller(HttpRequest())

        assert response.status_code == 200
        assert response.body["message"] == "projects have been retrieved"
        assert {"reservation", "aero"} <= {project["project_id"] for project in response.body["projects"]}

    def test_list_projects_internal_error(self):
        class BrokenRepo(LogRepositoryMock):
            def list_log_groups(self):
                raise Exception("cloudwatch down")

        controller = ListProjectsController(ListProjectsUsecase(BrokenRepo(), ProjectRepositoryMock()))

        response = controller(HttpRequest())

        assert response.status_code == 500
        assert response.body == "cloudwatch down"
