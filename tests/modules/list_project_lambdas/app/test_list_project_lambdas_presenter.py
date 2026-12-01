import json
import os

os.environ["STAGE"] = "TEST"

from src.modules.list_project_lambdas.app.list_project_lambdas_presenter import lambda_handler


class Test_ListProjectLambdasPresenter:
    def test_list_project_lambdas(self):
        event = {
            "version": "2.0",
            "rawPath": "/projects/reservation/lambdas",
            "headers": {},
            "queryStringParameters": None,
            "pathParameters": {"project_id": "reservation"},
            "requestContext": {
                "http": {"method": "GET", "path": "/projects/reservation/lambdas"},
                "authorizer": {"claims": {"email": "tester@maua.br", "email_verified": "true"}},
            },
            "body": None,
        }

        response = lambda_handler(event, None)
        body = json.loads(response["body"])

        assert response["statusCode"] == 200
        assert {item["module"] for item in body["lambdas"]} == {"create_booking", "get_all_bookings", "auth_user"}
