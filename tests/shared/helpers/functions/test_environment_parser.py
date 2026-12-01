import pytest

from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.helpers.errors.controller_errors import WrongTypeParameter
from src.shared.helpers.errors.domain_errors import EntityError
from src.shared.helpers.functions.environment_parser import parse_environment


class Test_EnvironmentParser:
    def test_default_is_prd(self):
        assert parse_environment(None) == EnvironmentEnum.PRD
        assert parse_environment("") == EnvironmentEnum.PRD

    @pytest.mark.parametrize("value,expected", [
        ("DEV", EnvironmentEnum.DEV), ("hml", EnvironmentEnum.HML), (" prd ", EnvironmentEnum.PRD),
    ])
    def test_valid_values(self, value, expected):
        assert parse_environment(value) == expected

    def test_invalid_value(self):
        with pytest.raises(EntityError):
            parse_environment("STAGING")

    def test_wrong_type(self):
        with pytest.raises(WrongTypeParameter):
            parse_environment(1)
