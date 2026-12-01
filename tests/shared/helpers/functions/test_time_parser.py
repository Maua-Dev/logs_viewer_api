import pytest

from src.shared.helpers.errors.domain_errors import EntityError
from src.shared.helpers.functions.time_parser import parse_time_to_epoch_ms


class Test_TimeParser:
    def test_epoch_ms_and_seconds(self):
        assert parse_time_to_epoch_ms(1_700_000_000_000, "start_time") == 1_700_000_000_000
        assert parse_time_to_epoch_ms("1700000000", "start_time") == 1_700_000_000_000

    def test_iso_with_and_without_timezone(self):
        assert parse_time_to_epoch_ms("2023-11-14T22:13:20Z", "start_time") == 1_700_000_000_000
        assert parse_time_to_epoch_ms("2023-11-14T22:13:20", "start_time") == 1_700_000_000_000
        assert parse_time_to_epoch_ms("2023-11-14T19:13:20-03:00", "start_time") == 1_700_000_000_000

    @pytest.mark.parametrize("value", ["yesterday", "-5", True, [], {}])
    def test_invalid(self, value):
        with pytest.raises(EntityError):
            parse_time_to_epoch_ms(value, "start_time")
