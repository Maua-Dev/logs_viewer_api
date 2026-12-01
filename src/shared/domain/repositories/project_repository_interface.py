from abc import ABC, abstractmethod
from typing import List

from src.shared.domain.entities.project import Project


class IProjectRepository(ABC):
    """Catálogo dos projetos da Dev. Community (qual repo gera quais Lambdas)."""

    @abstractmethod
    def get_all_projects(self) -> List[Project]:
        pass
