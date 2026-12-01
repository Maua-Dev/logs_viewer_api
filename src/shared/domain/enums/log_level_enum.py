from enum import Enum


class LogLevelEnum(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    PLATFORM = "PLATFORM"  # START / END / REPORT emitidos pelo runtime do Lambda
