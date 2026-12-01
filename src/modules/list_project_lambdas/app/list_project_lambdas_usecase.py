from typing import List

from src.shared.domain.entities.lambda_log_group import LambdaLogGroup
from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.domain.repositories.project_repository_interface import IProjectRepository
from src.shared.helpers.errors.usecase_errors import NoProjectFound
from src.shared.helpers.functions.log_group_parser import OTHERS_PROJECT_ID, classify_log_groups


class ListProjectLambdasUsecase:
    def __init__(self, log_repo: ILogRepository, project_repo: IProjectRepository):
        self.log_repo = log_repo
        self.project_repo = project_repo

    def __call__(self, project_id: str, environment: EnvironmentEnum) -> List[LambdaLogGroup]:
        projects = self.project_repo.get_all_projects()
        known_ids = {project.project_id for project in projects} | {OTHERS_PROJECT_ID}
        if project_id not in known_ids:
            raise NoProjectFound(project_id)

        lambdas = classify_log_groups(
            self.log_repo.list_log_groups(environment),
            projects,
            self.log_repo.list_function_handlers(environment),
        )
        project_lambdas = [item for item in lambdas if item.project_id == project_id]
        if not project_lambdas and project_id != OTHERS_PROJECT_ID:
            raise NoProjectFound(project_id)

        project_lambdas.sort(key=lambda item: (item.component_repo or "", item.module, item.log_group_name))
        return project_lambdas
