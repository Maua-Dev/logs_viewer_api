import time
from typing import List, Optional

from src.shared.domain.entities.log_event import LogEvent
from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.domain.enums.log_level_enum import LogLevelEnum
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.domain.repositories.project_repository_interface import IProjectRepository
from src.shared.helpers.errors.usecase_errors import InvalidTimeRange, NoLogGroupFound, NoProjectFound
from src.shared.helpers.functions.log_group_parser import classify_log_groups

DEFAULT_LIMIT = 100
MAX_LIMIT = 500
DEFAULT_WINDOW_MS = 60 * 60 * 1000  # última hora
MAX_FANOUT_GROUPS = 20  # busca por projeto inteiro consulta no máximo N log groups
MAX_PAGES_PER_CALL = 5  # páginas do CloudWatch lidas quando o filtro de nível descarta eventos


class LogsPage:
    def __init__(self, events: List[LogEvent], next_token: Optional[str], truncated: bool):
        self.events = events
        self.next_token = next_token
        self.truncated = truncated


class GetLogsUsecase:
    def __init__(self, log_repo: ILogRepository, project_repo: IProjectRepository):
        self.log_repo = log_repo
        self.project_repo = project_repo

    def __call__(
        self,
        environment: EnvironmentEnum,
        log_group_name: Optional[str] = None,
        project_id: Optional[str] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        filter_text: Optional[str] = None,
        level: Optional[LogLevelEnum] = None,
        limit: int = DEFAULT_LIMIT,
        next_token: Optional[str] = None,
    ) -> LogsPage:
        end_time = end_time if end_time is not None else int(time.time() * 1000)
        start_time = start_time if start_time is not None else end_time - DEFAULT_WINDOW_MS
        if start_time >= end_time:
            raise InvalidTimeRange()
        limit = max(1, min(limit, MAX_LIMIT))

        projects = self.project_repo.get_all_projects()
        lambdas = classify_log_groups(
            self.log_repo.list_log_groups(environment),
            projects,
            self.log_repo.list_function_handlers(environment),
        )

        if log_group_name is not None:
            # só libera log groups de Lambdas descobertos: a API não vira um leitor genérico do CloudWatch
            if log_group_name not in {item.log_group_name for item in lambdas}:
                raise NoLogGroupFound(log_group_name)
            return self._get_from_single_group(environment, log_group_name, start_time, end_time, filter_text, level, limit, next_token)

        project_groups = [item.log_group_name for item in lambdas if item.project_id == project_id]
        if not project_groups:
            raise NoProjectFound(str(project_id))
        return self._get_from_many_groups(environment, project_groups, start_time, end_time, filter_text, level, limit)

    def _get_from_single_group(
        self,
        environment: EnvironmentEnum,
        log_group_name: str,
        start_time: int,
        end_time: int,
        filter_text: Optional[str],
        level: Optional[LogLevelEnum],
        limit: int,
        next_token: Optional[str],
    ) -> LogsPage:
        collected: List[LogEvent] = []
        token = next_token

        for _ in range(MAX_PAGES_PER_CALL):
            events, token = self.log_repo.get_log_events(
                environment, log_group_name, start_time, end_time, filter_text, limit, token
            )
            collected.extend(event for event in events if level is None or event.level == level)
            if token is None or len(collected) >= limit:
                break

        return LogsPage(events=collected, next_token=token, truncated=False)

    def _get_from_many_groups(
        self,
        environment: EnvironmentEnum,
        log_group_names: List[str],
        start_time: int,
        end_time: int,
        filter_text: Optional[str],
        level: Optional[LogLevelEnum],
        limit: int,
    ) -> LogsPage:
        selected = log_group_names[:MAX_FANOUT_GROUPS]
        truncated = len(log_group_names) > MAX_FANOUT_GROUPS
        merged: List[LogEvent] = []

        for group_name in selected:
            page = self._get_from_single_group(environment, group_name, start_time, end_time, filter_text, level, limit, None)
            merged.extend(page.events)
            truncated = truncated or page.next_token is not None

        merged.sort(key=lambda event: event.timestamp)
        if len(merged) > limit:
            merged = merged[-limit:]  # mantém os mais recentes
            truncated = True
        return LogsPage(events=merged, next_token=None, truncated=truncated)
