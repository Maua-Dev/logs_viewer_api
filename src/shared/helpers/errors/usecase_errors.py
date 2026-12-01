from src.shared.helpers.errors.base_error import BaseError



class NoProjectFound(BaseError):
    def __init__(self, message: str):
        super().__init__(f'No project found for {message}')


class NoLogGroupFound(BaseError):
    def __init__(self, message: str):
        super().__init__(f'No lambda log group found for {message}')


class InvalidTimeRange(BaseError):
    def __init__(self, message: str = "start_time must be before end_time"):
        super().__init__(message)
