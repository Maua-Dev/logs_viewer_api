from typing import List

from src.shared.domain.entities.project import Project, ProjectComponent
from src.shared.domain.enums.component_kind_enum import ComponentKindEnum
from src.shared.domain.repositories.project_repository_interface import IProjectRepository


class ProjectRepositoryMock(IProjectRepository):
    def __init__(self):
        self.projects: List[Project] = [
            Project(
                project_id="reservation",
                name="Reservation",
                components=[
                    ProjectComponent(repo="reservation_api", kind=ComponentKindEnum.BACK, match=["ReservationStackApi"]),
                    ProjectComponent(repo="reservation_mss_user", kind=ComponentKindEnum.BACK, match=["ReservationStackMssUser"]),
                    ProjectComponent(repo="reservation_front", kind=ComponentKindEnum.FRONT, match=["ReservationStackFront"]),
                ],
            ),
            Project(
                project_id="aero",
                name="Aero",
                components=[
                    ProjectComponent(repo="aero_mss", kind=ComponentKindEnum.BACK, match=["AeroMssStack"]),
                    ProjectComponent(repo="aero_front", kind=ComponentKindEnum.FRONT, match=["AeroStackFront"]),
                ],
            ),
        ]

    def get_all_projects(self) -> List[Project]:
        return list(self.projects)
