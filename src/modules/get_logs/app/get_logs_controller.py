from src.shared.domain.enums.log_level_enum import LogLevelEnum
from src.shared.helpers.errors.controller_errors import MissingParameters, WrongTypeParameter
from src.shared.helpers.errors.domain_errors import EntityError
from src.shared.helpers.errors.usecase_errors import InvalidTimeRange, NoLogGroupFound, NoProjectFound
from src.shared.helpers.external_interfaces.external_interface import IRequest, IResponse
from src.shared.helpers.external_interfaces.http_codes import OK, BadRequest, InternalServerError, NotFound
from src.shared.helpers.functions.environment_parser import parse_environment
from src.shared.helpers.functions.time_parser import parse_time_to_epoch_ms
from .get_logs_usecase import DEFAULT_LIMIT, GetLogsUsecase
from .get_logs_viewmodel import GetLogsViewmodel


class GetLogsController:

    def __init__(self, usecase: GetLogsUsecase):
        self.GetLogsUsecase = usecase

    @staticmethod
    def _optional_str(request: IRequest, field_name: str):
        value = request.data.get(field_name)
        if value is None or value == "":
            return None
        if not isinstance(value, str):
            raise WrongTypeParameter(
                fieldName=field_name,
                fieldTypeExpected="str",
                fieldTypeReceived=type(value).__name__
            )
        return value

    def __call__(self, request: IRequest) -> IResponse:
        try:
            environment = parse_environment(request.data.get("environment"))
            log_group_name = self._optional_str(request, "log_group_name")
            project_id = self._optional_str(request, "project_id")
            if log_group_name is None and project_id is None:
                raise MissingParameters("log_group_name or project_id")

            raw_start = request.data.get("start_time")
            raw_end = request.data.get("end_time")
            start_time = parse_time_to_epoch_ms(raw_start, "start_time") if raw_start not in (None, "") else None
            end_time = parse_time_to_epoch_ms(raw_end, "end_time") if raw_end not in (None, "") else None

            raw_level = self._optional_str(request, "level")
            try:
                level = LogLevelEnum(raw_level.upper()) if raw_level else None
            except ValueError as err:
                raise EntityError("level") from err

            raw_limit = request.data.get("limit")
            try:
                limit = int(raw_limit) if raw_limit not in (None, "") else DEFAULT_LIMIT
            except (TypeError, ValueError) as err:
                raise EntityError("limit") from err

            page = self.GetLogsUsecase(
                environment=environment,
                log_group_name=log_group_name,
                project_id=project_id,
                start_time=start_time,
                end_time=end_time,
                filter_text=self._optional_str(request, "filter"),
                level=level,
                limit=limit,
                next_token=self._optional_str(request, "next_token"),
            )
            return OK(GetLogsViewmodel(page).to_dict())

        except (NoLogGroupFound, NoProjectFound) as err:
            return NotFound(body=err.message)
        except (MissingParameters, WrongTypeParameter, EntityError, InvalidTimeRange) as err:
            return BadRequest(body=err.message)
        except Exception as err:
            return InternalServerError(body=err.args[0] if err.args else str(err))
