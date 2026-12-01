from src.modules.get_logs.app.get_logs_controller import GetLogsController
from src.modules.get_logs.app.get_logs_usecase import GetLogsUsecase
from src.shared.helpers.external_interfaces.http_models import HttpRequest
from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock

GROUP = "/aws/lambda/create_booking-ReservationStackApi-dev"


class Test_GetLogsController:
    def setup_method(self):
        self.controller = GetLogsController(GetLogsUsecase(LogRepositoryMock(), ProjectRepositoryMock()))

    def _request(self, **params):
        return HttpRequest(query_params=params)

    def test_ok_with_iso_dates_and_level(self):
        response = self.controller(self._request(
            log_group_name=GROUP,
            start_time="2023-11-14T22:00:00Z",
            end_time="2023-11-14T23:00:00Z",
            level="error",
            limit="50",
        ))

        assert response.status_code == 200
        assert response.body["count"] == 1
        assert response.body["events"][0]["level"] == "ERROR"
        assert response.body["events"][0]["request_id"] == "0a9c3b52-7e41-4d0b-8c2e-55d1f3a7c204"

    def test_ok_by_project(self):
        response = self.controller(self._request(
            project_id="aero", start_time="1700000000", end_time="1700000100", limit="10"
        ))

        assert response.status_code == 200
        assert response.body["truncated"] is True

    def test_missing_log_group_and_project(self):
        response = self.controller(self._request())

        assert response.status_code == 400
        assert response.body == "Field log_group_name or project_id is missing"

    def test_wrong_type(self):
        response = self.controller(self._request(log_group_name=10))

        assert response.status_code == 400

    def test_invalid_level(self):
        response = self.controller(self._request(log_group_name=GROUP, level="LOUD"))

        assert response.status_code == 400
        assert response.body == "Field level is not valid"

    def test_invalid_date(self):
        response = self.controller(self._request(log_group_name=GROUP, start_time="ontem"))

        assert response.status_code == 400
        assert response.body == "Field start_time is not valid"

    def test_invalid_limit(self):
        response = self.controller(self._request(log_group_name=GROUP, limit="many"))

        assert response.status_code == 400

    def test_invalid_range(self):
        response = self.controller(self._request(
            log_group_name=GROUP, start_time="1700000100", end_time="1700000000"
        ))

        assert response.status_code == 400

    def test_log_group_not_found(self):
        response = self.controller(self._request(log_group_name="/aws/lambda/nope"))

        assert response.status_code == 404

    def test_project_not_found(self):
        response = self.controller(self._request(project_id="nope"))

        assert response.status_code == 404

    def test_environment_param_and_not_found_in_other_environment(self):
        ok = self.controller(self._request(log_group_name=GROUP, environment="prd", start_time="1699999999", end_time="1700000100"))
        other = self.controller(self._request(log_group_name=GROUP, environment="HML"))

        assert ok.status_code == 200
        assert other.status_code == 404

    def test_invalid_environment(self):
        response = self.controller(self._request(log_group_name=GROUP, environment="QA"))

        assert response.status_code == 400
        assert response.body == "Field environment is not valid"
