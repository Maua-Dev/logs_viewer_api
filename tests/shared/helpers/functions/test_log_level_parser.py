from src.shared.domain.enums.log_level_enum import LogLevelEnum
from src.shared.helpers.functions.log_level_parser import detect_level, extract_request_id

REQ = "6f1d6c0e-1b7a-4c53-9a58-2d8f1a0e9b11"


class Test_LogLevelParser:
    def test_platform_lines(self):
        assert detect_level(f"START RequestId: {REQ} Version: $LATEST") == LogLevelEnum.PLATFORM
        assert detect_level(f"REPORT RequestId: {REQ}\tDuration: 3.2 ms") == LogLevelEnum.PLATFORM

    def test_text_levels(self):
        assert detect_level("[ERROR]\tsomething broke") == LogLevelEnum.ERROR
        assert detect_level("Traceback (most recent call last):") == LogLevelEnum.ERROR
        assert detect_level("Task timed out after 60.00 seconds") == LogLevelEnum.ERROR
        assert detect_level("[WARNING]\tcareful") == LogLevelEnum.WARNING
        assert detect_level("[DEBUG] details") == LogLevelEnum.DEBUG
        assert detect_level("In Controller") == LogLevelEnum.INFO

    def test_structured_json_level_wins(self):
        assert detect_level('{"level": "WARNING", "message": "ERROR in text"}') == LogLevelEnum.WARNING
        assert detect_level('{"level": "ERROR", "message": "x"}') == LogLevelEnum.ERROR

    def test_extract_request_id(self):
        assert extract_request_id(f"START RequestId: {REQ} Version: $LATEST") == REQ
        assert extract_request_id(f"[INFO]\t2026-01-01T00:00:00Z\t{REQ}\tmessage") == REQ
        assert extract_request_id(f'{{"function_request_id": "{REQ}"}}') == REQ
        assert extract_request_id("no id here") is None
