from .get_logs_usecase import LogsPage


class GetLogsViewmodel:
    def __init__(self, page: LogsPage):
        self.page = page

    def to_dict(self):
        return {
            "events": [event.model_dump(mode="json") for event in self.page.events],
            "count": len(self.page.events),
            "next_token": self.page.next_token,
            "truncated": self.page.truncated,
            "message": "logs have been retrieved",
        }
