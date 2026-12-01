from typing import Optional

from aws_cdk import (
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    Duration,
)
from constructs import Construct
from aws_cdk.aws_apigateway import Resource, LambdaIntegration, CognitoUserPoolsAuthorizer


class LambdaConstruct(Construct):

    stage: str
    stack_name: str
    functions_that_need_cloudwatch_logs_access: list[lambda_.Function]
    lambda_layer: lambda_.LayerVersion

    def create_lambda_function(
        self,
        module_name: str,
        environment_variables: dict = {"STAGE": "TEST"},
        subfolder: str = "",
    ) -> lambda_.Function:
        """Cria a Lambda do módulo (uma pasta = uma função)."""
        code = (
            lambda_.Code.from_asset(f"../src/modules/{subfolder}/{module_name}")
            if subfolder
            else lambda_.Code.from_asset(f"../src/modules/{module_name}")
        )
        return lambda_.Function(
            self,
            module_name.title().replace("_", ""),
            code=code,
            handler=f"app.{module_name}_presenter.lambda_handler",
            function_name=f"{module_name}-{self.stack_name}-{self.stage}"[:63],
            runtime=lambda_.Runtime.PYTHON_3_13,
            layers=[self.lambda_layer],
            environment=environment_variables,
            timeout=Duration.seconds(60),
            memory_size=512,
            tracing=lambda_.Tracing.ACTIVE,
        )

    def add_method_to_resource(
        self,
        resource: Resource,
        method: str,
        function: lambda_.Function,
        authorizer: Optional[CognitoUserPoolsAuthorizer] = None,
        api_key_required: bool = False,
    ) -> None:
        """Anexa um HTTP method a um resource já criado (REST path)."""
        method_options = {
            "integration": LambdaIntegration(function),
            "api_key_required": api_key_required,
        }
        if authorizer is not None:
            method_options["authorization_type"] = apigw.AuthorizationType.COGNITO
            method_options["authorizer"] = authorizer
        else:
            method_options["authorization_type"] = apigw.AuthorizationType.NONE

        resource.add_method(method, **method_options)

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        stage: str,
        stack_name: str,
        api_gateway_resource: Resource,
        environment_variables: dict,
        authorizer: CognitoUserPoolsAuthorizer,
        **kargs,
    ) -> None:

        super().__init__(scope, construct_id, **kargs)

        self.stage = stage
        self.stack_name = stack_name
        self.functions_that_need_cloudwatch_logs_access = []

        self.lambda_layer = lambda_.LayerVersion(
            self,
            id=f"{stack_name}_LambdaLayer_{stage}",
            layer_version_name=f"{stack_name}-LambdaLayer-{self.stage}",
            code=lambda_.Code.from_asset("./build"),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_13],
        )

        # --- REST resources (criados uma vez) ---
        # GET /projects
        # GET /projects/{project_id}/lambdas
        # GET /logs
        projects_resource = api_gateway_resource.add_resource("projects")
        project_id_resource = projects_resource.add_resource("{project_id}")
        project_lambdas_resource = project_id_resource.add_resource("lambdas")
        logs_resource = api_gateway_resource.add_resource("logs")

        self.list_projects = self.create_lambda_function(
            module_name="list_projects",
            environment_variables=environment_variables,
        )
        self.add_method_to_resource(
            projects_resource, "GET", self.list_projects, authorizer=authorizer
        )
        self.functions_that_need_cloudwatch_logs_access.append(self.list_projects)

        self.list_project_lambdas = self.create_lambda_function(
            module_name="list_project_lambdas",
            environment_variables=environment_variables,
        )
        self.add_method_to_resource(
            project_lambdas_resource, "GET", self.list_project_lambdas, authorizer=authorizer
        )
        self.functions_that_need_cloudwatch_logs_access.append(self.list_project_lambdas)

        self.get_logs = self.create_lambda_function(
            module_name="get_logs",
            environment_variables=environment_variables,
        )
        self.add_method_to_resource(
            logs_resource, "GET", self.get_logs, authorizer=authorizer
        )
        self.functions_that_need_cloudwatch_logs_access.append(self.get_logs)
