from .list_project_lambdas_controller import ListProjectLambdasController
from .list_project_lambdas_usecase import ListProjectLambdasUsecase
from src.shared.environments import Environments
from src.shared.helpers.auth.allowed_users import allowed_users_only
from src.shared.helpers.external_interfaces.http_lambda_requests import LambdaHttpRequest, LambdaHttpResponse
from src.shared.helpers.observability.wrap_handler import observed_handler

log_repo = Environments.get_log_repo()()
project_repo = Environments.get_project_repo()()
usecase = ListProjectLambdasUsecase(log_repo, project_repo)
controller = ListProjectLambdasController(usecase)


@observed_handler("list_project_lambdas")
@allowed_users_only
def lambda_handler(event, context):
    http_request = LambdaHttpRequest(data=event)
    response = controller(http_request)
    http_response = LambdaHttpResponse(
        status_code=response.status_code,
        body=response.body,
        headers=response.headers
    )
    return http_response.toDict()
