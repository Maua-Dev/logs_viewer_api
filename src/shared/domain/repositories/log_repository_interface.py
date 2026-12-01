from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple

from src.shared.domain.entities.log_event import LogEvent
from src.shared.domain.enums.environment_enum import EnvironmentEnum


class ILogRepository(ABC):
    """Acesso de leitura aos logs (CloudWatch Logs)."""

    @abstractmethod
    def list_log_groups(self, environment: EnvironmentEnum) -> List[str]:
        """Nomes completos dos log groups das Lambdas do ambiente (ex: /aws/lambda/minha-funcao)."""
        pass

    @abstractmethod
    def list_function_handlers(self, environment: EnvironmentEnum) -> Dict[str, str]:
        """
        {function_name: handler} das Lambdas do ambiente (ex: app.create_action_presenter.lambda_handler).
        O handler guarda o nome exato do módulo, que o CloudFormation pode truncar no nome da função.
        """
        pass

    @abstractmethod
    def get_log_events(
        self,
        environment: EnvironmentEnum,
        log_group_name: str,
        start_time: int,
        end_time: int,
        filter_text: Optional[str] = None,
        limit: int = 100,
        next_token: Optional[str] = None,
    ) -> Tuple[List[LogEvent], Optional[str]]:
        """
        Eventos de um log group entre start_time e end_time (epoch ms), em ordem cronológica.
        Retorna (eventos, next_token); next_token é None quando não há mais páginas.
        """
        pass
