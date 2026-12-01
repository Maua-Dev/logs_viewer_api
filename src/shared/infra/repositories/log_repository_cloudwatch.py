import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import boto3

from src.shared.domain.entities.log_event import LogEvent
from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.helpers.functions.log_group_parser import LAMBDA_LOG_GROUP_PREFIX
from src.shared.helpers.functions.log_level_parser import detect_level, extract_request_id

_LOG_GROUPS_CACHE_TTL_SECONDS = 60
# renova as credenciais assumidas antes de expirarem
_CREDENTIALS_REFRESH_MARGIN_SECONDS = 300


class LogRepositoryCloudWatch(ILogRepository):
    """
    Lê os logs via API do CloudWatch Logs (boto3).

    A API roda na conta PRD e lê as contas DEV, HML e PRD assumindo a role
    `LogsViewerReaderRole` de cada uma (somente leitura em /aws/lambda/*).
    """

    def __init__(
        self,
        region: Optional[str] = None,
        reader_role_arns: Optional[Dict[EnvironmentEnum, str]] = None,
        log_group_prefix: str = LAMBDA_LOG_GROUP_PREFIX,
        sts_client: Any = None,
        logs_client_factory: Any = None,
        lambda_client_factory: Any = None,
    ):
        from src.shared.environments import Environments

        envs = Environments.get_envs()
        self.region = region or envs.region
        self.reader_role_arns = reader_role_arns if reader_role_arns is not None else envs.reader_role_arns
        self.log_group_prefix = log_group_prefix
        self._sts_client = sts_client
        self._logs_client_factory = logs_client_factory or self._build_logs_client
        self._lambda_client_factory = lambda_client_factory or self._build_lambda_client

        # a instância vive entre invocações "quentes" da Lambda: reaproveita clients e listagens
        self._clients: Dict[EnvironmentEnum, Tuple[Any, float, Any]] = {}
        self._handlers_cache: Dict[EnvironmentEnum, Tuple[Dict[str, str], float]] = {}
        self._log_groups_cache: Dict[EnvironmentEnum, Tuple[List[str], float]] = {}

    # ---------- clients por ambiente (AssumeRole) ----------

    @property
    def sts_client(self):
        if self._sts_client is None:
            self._sts_client = boto3.client("sts", region_name=self.region)
        return self._sts_client

    def _build_logs_client(self, credentials: Dict[str, Any]):
        return boto3.client(
            "logs",
            region_name=self.region,
            aws_access_key_id=credentials["AccessKeyId"],
            aws_secret_access_key=credentials["SecretAccessKey"],
            aws_session_token=credentials["SessionToken"],
        )

    def _build_lambda_client(self, credentials: Dict[str, Any]):
        return boto3.client(
            "lambda",
            region_name=self.region,
            aws_access_key_id=credentials["AccessKeyId"],
            aws_secret_access_key=credentials["SecretAccessKey"],
            aws_session_token=credentials["SessionToken"],
        )

    def _session_clients(self, environment: EnvironmentEnum) -> Tuple[Any, Any]:
        """(logs_client, lambda_client) da conta, com as credenciais da role de leitura (renovadas antes de expirar)."""
        cached = self._clients.get(environment)
        if cached and cached[1] - time.time() > _CREDENTIALS_REFRESH_MARGIN_SECONDS:
            return cached[0], cached[2]

        role_arn = self.reader_role_arns.get(environment)
        if not role_arn:
            raise Exception(f"Reader role is not configured for environment {environment.value}")

        response = self.sts_client.assume_role(
            RoleArn=role_arn,
            RoleSessionName=f"logs-viewer-{environment.value.lower()}",
            DurationSeconds=3600,
        )
        credentials = response["Credentials"]
        expiration = credentials["Expiration"]
        expires_at = (
            expiration.astimezone(timezone.utc).timestamp()
            if isinstance(expiration, datetime)
            else float(expiration)
        )

        logs_client = self._logs_client_factory(credentials)
        lambda_client = self._lambda_client_factory(credentials)
        self._clients[environment] = (logs_client, expires_at, lambda_client)
        return logs_client, lambda_client

    def _logs_client(self, environment: EnvironmentEnum):
        return self._session_clients(environment)[0]

    # ---------- ILogRepository ----------

    def list_log_groups(self, environment: EnvironmentEnum) -> List[str]:
        cached = self._log_groups_cache.get(environment)
        if cached and time.monotonic() - cached[1] < _LOG_GROUPS_CACHE_TTL_SECONDS:
            return list(cached[0])

        names: List[str] = []
        paginator = self._logs_client(environment).get_paginator("describe_log_groups")
        for page in paginator.paginate(logGroupNamePrefix=self.log_group_prefix):
            names.extend(group["logGroupName"] for group in page.get("logGroups", []))

        self._log_groups_cache[environment] = (names, time.monotonic())
        return list(names)

    def list_function_handlers(self, environment: EnvironmentEnum) -> Dict[str, str]:
        cached = self._handlers_cache.get(environment)
        if cached and time.monotonic() - cached[1] < _LOG_GROUPS_CACHE_TTL_SECONDS:
            return dict(cached[0])

        handlers: Dict[str, str] = {}
        try:
            lambda_client = self._session_clients(environment)[1]
            paginator = lambda_client.get_paginator("list_functions")
            for page in paginator.paginate():
                for function in page.get("Functions", []):
                    if function.get("Handler"):
                        handlers[function["FunctionName"]] = function["Handler"]
        except Exception as err:
            # sem permissão (role de leitura antiga) ou falha de rede: segue só com o nome do log group
            print(f"Could not list lambda handlers for {environment.value}: {err}")
            return {}

        self._handlers_cache[environment] = (handlers, time.monotonic())
        return dict(handlers)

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

        response = self._logs_client(environment).filter_log_events(**params)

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
