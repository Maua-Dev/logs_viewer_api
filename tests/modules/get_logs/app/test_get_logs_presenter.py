import json
import os

os.environ["STAGE"] = "TEST"

from src.modules.get_logs.app.get_logs_presenter import lambda_handler


class Test_GetLogsPresenter:
    def test_get_logs(self):
        event = {
            "version": "2.0",
            "rawPath": "/logs",
            "headers": {},
            "queryStringParameters": {
                "log_group_name": "/aws/lambda/create_booking-ReservationStackApi-dev",
                "start_time": "1699999999000",
                "end_time": "1700000100000",
            },
            "pathParameters": None,
            "requestContext": {
                "http": {"method": "GET", "path": "/logs"},
                "authorizer": {"claims": {"email": "tester@maua.br", "email_verified": "true"}},
            },
            "body": None,
        }

        response = lambda_handler(event, None)
        body = json.loads(response["body"])

        assert response["statusCode"] == 200
        assert body["count"] == 7
