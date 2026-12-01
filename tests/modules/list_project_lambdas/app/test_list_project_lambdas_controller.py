from src.modules.list_project_lambdas.app.list_project_lambdas_controller import ListProjectLambdasController
from src.modules.list_project_lambdas.app.list_project_lambdas_usecase import ListProjectLambdasUsecase
from src.shared.helpers.external_interfaces.http_models import HttpRequest
from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock


class Test_ListProjectLambdasController:
    def setup_method(self):
        self.controller = ListProjectLambdasController(
            ListProjectLambdasUsecase(LogRepositoryMock(), ProjectRepositoryMock())
        )

    def test_ok(self):
        response = self.controller(HttpRequest(query_params={"project_id": "aero"}))

        assert response.status_code == 200
        assert len(response.body["lambdas"]) == 3
        assert response.body["lambdas"][0]["project_id"] == "aero"

    def test_missing_project_id(self):
        response = self.controller(HttpRequest(query_params={}))

        assert response.status_code == 400
        assert response.body == "Field project_id is missing"

    def test_wrong_type_project_id(self):
        response = self.controller(HttpRequest(query_params={"project_id": 10}))

        assert response.status_code == 400

    def test_project_not_found(self):
        response = self.controller(HttpRequest(query_params={"project_id": "nope"}))

        assert response.status_code == 404

    def test_environment_param(self):
        response = self.controller(HttpRequest(query_params={"project_id": "reservation", "environment": "HML"}))

        assert response.status_code == 200
        assert [item["module"] for item in response.body["lambdas"]] == ["get_all_bookings"]

    def test_invalid_environment(self):
        response = self.controller(HttpRequest(query_params={"project_id": "reservation", "environment": "x"}))

        assert response.status_code == 400
