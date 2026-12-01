import json
import os

os.environ["STAGE"] = "TEST"

from src.modules.list_projects.app.list_projects_presenter import lambda_handler


class Test_ListProjectsPresenter:
    def test_list_projects(self):
        event = {
            "version": "2.0",
            "rawPath": "/projects",
            "headers": {},
            "queryStringParameters": None,
            "pathParameters": None,
            "requestContext": {
                "http": {"method": "GET", "path": "/projects"},
                "authorizer": {"claims": {"email": "tester@maua.br", "email_verified": "true"}},
            },
            "body": None,
        }

        response = lambda_handler(event, None)
        body = json.loads(response["body"])

        assert response["statusCode"] == 200
        assert any(project["project_id"] == "reservation" for project in body["projects"])
