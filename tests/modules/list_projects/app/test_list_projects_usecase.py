from src.modules.list_projects.app.list_projects_usecase import ListProjectsUsecase
from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock


class Test_ListProjectsUsecase:
    def test_list_projects_counts_lambdas_and_adds_others(self):
        usecase = ListProjectsUsecase(LogRepositoryMock(), ProjectRepositoryMock())

        projects = {project.project_id: project for project in usecase()}

        assert projects["reservation"].lambdas_count == 3
        assert projects["aero"].lambdas_count == 3  # 2 Lambdas do back + 1 do stack do front
        assert projects["others"].lambdas_count == 2  # apigateway/welcome + battlesnake (fora do mock de catálogo)

    def test_projects_without_lambdas_are_hidden(self):
        log_repo = LogRepositoryMock()
        log_repo.log_groups = ["/aws/lambda/create_booking-ReservationStackApi-dev"]
        usecase = ListProjectsUsecase(log_repo, ProjectRepositoryMock())

        ids = [project.project_id for project in usecase()]

        assert ids == ["reservation"]
