import json
import os
from typing import List

from src.shared.domain.entities.project import Project
from src.shared.domain.repositories.project_repository_interface import IProjectRepository

_CATALOG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "catalog", "projects_catalog.json"
)


class ProjectRepositoryJson(IProjectRepository):
    """Lê o catálogo de projetos de projects_catalog.json (editável via PR quando nascer um projeto novo)."""

    def __init__(self, catalog_path: str = _CATALOG_PATH):
        with open(catalog_path, encoding="utf-8") as catalog_file:
            raw_projects = json.load(catalog_file)["projects"]
        self.projects: List[Project] = [Project(**raw_project) for raw_project in raw_projects]

    def get_all_projects(self) -> List[Project]:
        return list(self.projects)
