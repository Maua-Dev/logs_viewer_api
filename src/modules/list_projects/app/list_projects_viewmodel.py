from typing import List

from .list_projects_usecase import ProjectSummary


class ListProjectsViewmodel:
    def __init__(self, projects: List[ProjectSummary]):
        self.projects = projects

    def to_dict(self):
        return {
            "projects": [
                {
                    "project_id": project.project_id,
                    "name": project.name,
                    "components": project.components,
                    "lambdas_count": project.lambdas_count,
                }
                for project in self.projects
            ],
            "message": "projects have been retrieved",
        }
