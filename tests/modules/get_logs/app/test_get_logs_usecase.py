from src.shared.domain.enums.environment_enum import EnvironmentEnum
import pytest

from src.modules.get_logs.app.get_logs_usecase import GetLogsUsecase
from src.shared.domain.enums.log_level_enum import LogLevelEnum
from src.shared.helpers.errors.usecase_errors import InvalidTimeRange, NoLogGroupFound, NoProjectFound
from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock

GROUP = "/aws/lambda/create_booking-ReservationStackApi-dev"
ENV = EnvironmentEnum.PRD
START = 1_699_999_999_000
END = 1_700_000_100_000


class Test_GetLogsUsecase:
    def setup_method(self):
        self.usecase = GetLogsUsecase(LogRepositoryMock(), ProjectRepositoryMock())

    def test_get_all_events_of_a_log_group(self):
        page = self.usecase(environment=ENV, log_group_name=GROUP, start_time=START, end_time=END)

        assert len(page.events) == 7
        assert page.next_token is None
        assert page.truncated is False

    def test_time_range_filters_events(self):
        page = self.usecase(environment=ENV, log_group_name=GROUP, start_time=1_700_000_050_000, end_time=END)

        assert len(page.events) == 3

    def test_filter_text(self):
        page = self.usecase(environment=ENV, log_group_name=GROUP, start_time=START, end_time=END, filter_text="court not found")

        assert [event.level for event in page.events] == [LogLevelEnum.ERROR]

    def test_level_filter(self):
        page = self.usecase(environment=ENV, log_group_name=GROUP, start_time=START, end_time=END, level=LogLevelEnum.PLATFORM)

        assert len(page.events) == 4
        assert all(event.level == LogLevelEnum.PLATFORM for event in page.events)

    def test_pagination_with_next_token(self):
        first = self.usecase(environment=ENV, log_group_name=GROUP, start_time=START, end_time=END, limit=3)
        second = self.usecase(environment=ENV, log_group_name=GROUP, start_time=START, end_time=END, limit=3, next_token=first.next_token)

        assert len(first.events) == 3 and first.next_token == "3"
        assert len(second.events) == 3
        assert first.events[-1].timestamp < second.events[0].timestamp

    def test_project_fan_out(self):
        page = self.usecase(environment=ENV, project_id="reservation", start_time=START, end_time=END, limit=100)

        # 3 Lambdas do projeto no mock x 7 eventos cada (mock devolve os mesmos eventos)
        assert len(page.events) == 21
        assert page.next_token is None
        assert [event.timestamp for event in page.events] == sorted(event.timestamp for event in page.events)

    def test_project_fan_out_keeps_latest_and_flags_truncation(self):
        page = self.usecase(environment=ENV, project_id="reservation", start_time=START, end_time=END, limit=5)

        assert len(page.events) == 5
        assert page.truncated is True

    def test_default_window_is_last_hour(self):
        page = self.usecase(environment=ENV, log_group_name=GROUP)

        assert page.events == []  # eventos do mock são de 2023

    def test_invalid_time_range(self):
        with pytest.raises(InvalidTimeRange):
            self.usecase(environment=ENV, log_group_name=GROUP, start_time=END, end_time=START)

    def test_unknown_log_group(self):
        with pytest.raises(NoLogGroupFound):
            self.usecase(environment=ENV, log_group_name="/aws/lambda/not-a-known-one", start_time=START, end_time=END)

    def test_non_lambda_group_is_not_readable_when_not_listed(self):
        with pytest.raises(NoLogGroupFound):
            self.usecase(environment=ENV, log_group_name="/aws/rds/instance/secret/postgresql", start_time=START, end_time=END)

    def test_unknown_project(self):
        with pytest.raises(NoProjectFound):
            self.usecase(environment=ENV, project_id="nope", start_time=START, end_time=END)

    def test_log_group_must_exist_in_the_selected_environment(self):
        # create_booking existe em PRD, mas não em HML (no mock, HML só tem get_all_bookings)
        with pytest.raises(NoLogGroupFound):
            self.usecase(environment=EnvironmentEnum.HML, log_group_name=GROUP, start_time=START, end_time=END)
