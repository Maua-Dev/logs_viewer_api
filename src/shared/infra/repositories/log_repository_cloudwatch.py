import time
from typing import List, Optional, Tuple

import boto3

from src.shared.domain.entities.log_event import LogEvent
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.helpers.functions.log_group_parser import LAMBDA_LOG_GROUP_PREFIX
from src.shared.helpers.functions.log_level_parser import detect_level, extract_request_id

_LOG_GROUPS_CACHE_TTL_SECONDS = 60


class LogRepositoryCloudWatch(ILogRepository):
    """
    Lê os logs via API do CloudWatch Logs (boto3), na conta/região onde a Lambda roda.
    Cada stage (dev / homolog / prod) enxerga os logs da própria conta.
    """

    def __init__(self, region: Optional[str] = None, log_group_prefix: str = LAMBDA_LOG_GROUP_PREFIX):
        from src.shared.environments import Environments

        self.region = region or Environments.get_envs().region
        self.log_group_prefix = log_group_prefix
        self.client = boto3.client("logs", region_name=self.region)
        # a instância vive entre invocações "quentes" da Lambda, então o cache evita
        # varrer centenas de log groups a cada clique no dropdown
        self._log_groups_cache: List[str] = []
        self._log_groups_cached_at: float = 0.0

    def list_log_groups(self) -> List[str]:
        if self._log_groups_cache and time.monotonic() - self._log_groups_cached_at < _LOG_GROUPS_CACHE_TTL_SECONDS:
            return list(self._log_groups_cache)

        names: List[str] = []
        paginator = self.client.get_paginator("describe_log_groups")
        for page in paginator.paginate(logGroupNamePrefix=self.log_group_prefix):
            names.extend(group["logGroupName"] for group in page.get("logGroups", []))

        self._log_groups_cache = names
        self._log_groups_cached_at = time.monotonic()
        return list(names)

    def get_log_events(
        self,
        log_group_name: str,
        start_time: int,
        end_time: int,
        filter_text: Optional[str] = None,
        limit: int = 100,
        next_token: Optional[str] = None,
    ) -> Tuple[List[LogEvent], Optional[str]]:
        params = {
            "logGroupName": log_group_name,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit,
        }
        if filter_text:
            # entre aspas = busca literal (sem interpretar a sintaxe de filter pattern)
            escaped = filter_text.replace("\\", "\\\\").replace('"', '\\"')
            params["filterPattern"] = f'"{escaped}"'
        if next_token:
            params["nextToken"] = next_token

        response = self.client.filter_log_events(**params)

        events = [
            LogEvent(
                event_id=raw_event["eventId"],
                timestamp=raw_event["timestamp"],
                message=raw_event["message"].rstrip("\n"),
                log_stream_name=raw_event["logStreamName"],
                level=detect_level(raw_event["message"]),
                request_id=extract_request_id(raw_event["message"]),
                log_group_name=log_group_name,
            )
            for raw_event in response.get("events", [])
        ]
        return events, response.get("nextToken")
