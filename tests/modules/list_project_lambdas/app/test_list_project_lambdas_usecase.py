from src.shared.domain.enums.environment_enum import EnvironmentEnum
import pytest

from src.modules.list_project_lambdas.app.list_project_lambdas_usecase import ListProjectLambdasUsecase
from src.shared.helpers.errors.usecase_errors import NoProjectFound
from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock


class Test_ListProjectLambdasUsecase:
    def setup_method(self):
        self.usecase = ListProjectLambdasUsecase(LogRepositoryMock(), ProjectRepositoryMock())

    def test_list_reservation_lambdas(self):
        lambdas = self.usecase("reservation", EnvironmentEnum.PRD)

        assert {item.module for item in lambdas} == {"create_booking", "get_all_bookings", "auth_user"}
        assert {item.component_repo for item in lambdas} == {"reservation_api", "reservation_mss_user"}
        assert all(item.project_id == "reservation" for item in lambdas)

    def test_list_others(self):
        lambdas = self.usecase("others", EnvironmentEnum.PRD)

        assert "/aws/apigateway/welcome" in {item.log_group_name for item in lambdas}

    def test_unknown_project(self):
        with pytest.raises(NoProjectFound):
            self.usecase("does_not_exist", EnvironmentEnum.PRD)

    def test_environment_filters_lambdas(self):
        lambdas = self.usecase("reservation", EnvironmentEnum.HML)

        assert [item.module for item in lambdas] == ["get_all_bookings"]

    def test_project_without_lambdas_in_environment(self):
        with pytest.raises(NoProjectFound):
            self.usecase("aero", EnvironmentEnum.HML)


class Test_ListProjectLambdasUsecaseHandlers:
    def test_module_comes_from_the_handler_when_available(self):
        from src.shared.domain.entities.project import Project, ProjectComponent
        from src.shared.domain.enums.component_kind_enum import ComponentKindEnum
        from src.shared.domain.repositories.project_repository_interface import IProjectRepository

        class Repo(IProjectRepository):
            def get_all_projects(self):
                return [Project(project_id="portal_interno", name="Portal Interno", components=[
                    ProjectComponent(repo="port_mss_action", kind=ComponentKindEnum.BACK, match=["PortalInternoActionStack"])])]

        log_repo = LogRepositoryMock()
        log_repo.log_groups = ["/aws/lambda/PortalInternoActionStackprod-Creat1A2B3C4D-AbCdEfGh1234"]
        usecase = ListProjectLambdasUsecase(log_repo, Repo())

        lambdas = usecase("portal_interno", EnvironmentEnum.PRD)

        assert [item.module for item in lambdas] == ["create_action"]
