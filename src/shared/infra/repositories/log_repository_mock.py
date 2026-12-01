from typing import Dict, List, Optional, Tuple

from src.shared.domain.entities.log_event import LogEvent
from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.helpers.functions.log_level_parser import detect_level, extract_request_id

_REQ_1 = "6f1d6c0e-1b7a-4c53-9a58-2d8f1a0e9b11"
_REQ_2 = "0a9c3b52-7e41-4d0b-8c2e-55d1f3a7c204"


class LogRepositoryMock(ILogRepository):
    """Log groups e eventos fixos, no mesmo formato dos nomes reais do CloudWatch."""

    def __init__(self):
        self.log_groups = [
            "/aws/apigateway/welcome",
            "/aws/lambda/create_booking-ReservationStackApi-dev",
            "/aws/lambda/get_all_bookings-ReservationStackApi-dev",
            "/aws/lambda/auth_user-ReservationStackMssUser-dev",
            "/aws/lambda/AeroMssStackdev-AeroMssLambdasCreateCmSimulation02-vcQuOMn3T53i",
            "/aws/lambda/AeroMssStackdev-AeroMssLambdasDeleteCmSimulationD0-vgt6vbSkPgfgc",
            "/aws/lambda/AeroStackFront-CustomS3AutoDeleteObjectsCustomReso-WMZjY89IVLfN",
            "/aws/lambda/BattlesnakeSollerStackBat-BattleSnakeLambda20EE2AE-1FBdiYAepP8c",
        ]
        messages = [
            (1_700_000_000_000, f"START RequestId: {_REQ_1} Version: $LATEST"),
            (1_700_000_000_100, "In Controller"),
            (1_700_000_000_200, f"[WARNING]\t2023-11-14T22:13:20.200Z\t{_REQ_1}\tCourt is almost full"),
            (1_700_000_000_300, f"END RequestId: {_REQ_1}"),
            (1_700_000_060_000, f"START RequestId: {_REQ_2} Version: $LATEST"),
            (1_700_000_060_050, f"[ERROR]\t2023-11-14T22:14:20.050Z\t{_REQ_2}\tCourt not found"),
            (1_700_000_060_100, f"END RequestId: {_REQ_2}"),
        ]
        self.events: List[LogEvent] = [
            LogEvent(
                event_id=f"event-{index}",
                timestamp=timestamp,
                message=message,
                log_stream_name="2023/11/14/[$LATEST]abcdef0123456789",
                level=detect_level(message),
                request_id=extract_request_id(message),
            )
            for index, (timestamp, message) in enumerate(messages)
        ]

    def list_log_groups(self, environment: EnvironmentEnum) -> List[str]:
        # o mock devolve os mesmos log groups para os três ambientes, exceto HML (só uma Lambda)
        if environment == EnvironmentEnum.HML:
            return [self.log_groups[2]]
        return list(self.log_groups)

    def list_function_handlers(self, environment: EnvironmentEnum) -> Dict[str, str]:
        # só as funções com nome truncado pelo CloudFormation precisam do handler para achar o módulo
        return {
            "PortalInternoActionStackprod-Creat1A2B3C4D-AbCdEfGh1234": "app.create_action_presenter.lambda_handler",
        }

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
        if log_group_name not in self.list_log_groups(environment):
            return [], None

        matching = [
            event for event in self.events
            if start_time <= event.timestamp <= end_time
            and (filter_text is None or filter_text.lower() in event.message.lower())
        ]
        offset = int(next_token) if next_token else 0
        page = matching[offset: offset + limit]
        following = offset + limit
        return page, (str(following) if following < len(matching) else None)
