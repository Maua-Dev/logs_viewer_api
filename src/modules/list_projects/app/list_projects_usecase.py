from typing import Dict, List

from src.shared.domain.entities.project import Project
from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.domain.repositories.project_repository_interface import IProjectRepository
from src.shared.helpers.functions.log_group_parser import (
    OTHERS_PROJECT_ID,
    OTHERS_PROJECT_NAME,
    classify_log_groups,
)


class ProjectSummary:
    def __init__(self, project_id: str, name: str, components: List[dict], lambdas_count: int):
        self.project_id = project_id
        self.name = name
        self.components = components
        self.lambdas_count = lambdas_count


class ListProjectsUsecase:
    def __init__(self, log_repo: ILogRepository, project_repo: IProjectRepository):
        self.log_repo = log_repo
        self.project_repo = project_repo

    def __call__(self, environment: EnvironmentEnum) -> List[ProjectSummary]:
        projects = self.project_repo.get_all_projects()
        lambdas = classify_log_groups(
            self.log_repo.list_log_groups(environment),
            projects,
            self.log_repo.list_function_handlers(environment),
        )

        counts: Dict[str, int] = {}
        for lambda_log_group in lambdas:
            counts[lambda_log_group.project_id] = counts.get(lambda_log_group.project_id, 0) + 1

        summaries = [self._summarize(project, counts.get(project.project_id, 0)) for project in projects]
        # só mostra projetos que realmente têm Lambdas na conta onde a API está rodando
        summaries = [summary for summary in summaries if summary.lambdas_count > 0]
        summaries.sort(key=lambda summary: summary.name.lower())

        if counts.get(OTHERS_PROJECT_ID):
            summaries.append(ProjectSummary(OTHERS_PROJECT_ID, OTHERS_PROJECT_NAME, [], counts[OTHERS_PROJECT_ID]))
        return summaries

    @staticmethod
    def _summarize(project: Project, lambdas_count: int) -> ProjectSummary:
        components = [{"repo": component.repo, "kind": component.kind.value} for component in project.components]
        return ProjectSummary(project.project_id, project.name, components, lambdas_count)
