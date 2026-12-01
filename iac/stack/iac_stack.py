import os
from aws_cdk import (
    Duration,
    Stack,
    aws_apigateway as apigw,
    aws_cognito as cognito,
    aws_iam as iam,
)
from constructs import Construct

from components.apigw_construct import ApigwConstruct
from components.lambda_construct import LambdaConstruct
from components.ssm_construct import SsmConstruct


class IacStack(Stack):

    def __init__(
        self,
        scope: Construct,
        stack_id: str,
        stack_name: str,
        stage: str,
        **kwargs
    ) -> None:

        super().__init__(scope, stack_id, **kwargs)

        self.github_ref_name = os.environ.get("GITHUB_REF_NAME", "")
        self.aws_region = os.environ.get("AWS_REGION")

        self.apigw_construct = ApigwConstruct(
            self,
            construct_id=f"Apigw",
            stack_name=stack_name,
            stage=stage
        )

        # alinhado com Environments.load_envs() (stages DEV/HOMOLOG/PROD)
        ENVIRONMENT_VARIABLES = {
            "STAGE": stage.upper(),
            "REGION": self.region,
            "MSS_NAME": stack_name,
            "LOG_GROUP_PREFIX": "/aws/lambda/",
            # e-mails (separados por vírgula) que podem ver os logs; vazio = ninguém entra
            "ALLOWED_EMAILS": os.environ.get("ALLOWED_EMAILS", ""),
        }

        # --- Cognito: reaproveita o user pool que já existe na conta (usuários do Portal Interno) ---
        # o pool NÃO é criado aqui; só ganhamos um app client próprio (SPA, sem secret, code + PKCE)
        # e um authorizer nativo do API Gateway (mesmo padrão do port_mss_action)
        user_pool_id = os.environ.get("COGNITO_USER_POOL_ID", "")
        if not user_pool_id:
            raise ValueError("COGNITO_USER_POOL_ID é obrigatório (var do GitHub com o id do user pool)")
        self.user_pool = cognito.UserPool.from_user_pool_id(self, "ExistingUserPool", user_pool_id)

        # URLs do front (callback do Hosted UI), separadas por vírgula. Ex: https://logs.dev.devmaua.com/login
        callback_urls = [
            url.strip()
            for url in os.environ.get("COGNITO_CALLBACK_URLS", "http://localhost:3000/login").split(",")
            if url.strip()
        ]
        logout_urls = [url.rsplit("/login", 1)[0] + "/" for url in callback_urls]

        self.user_pool_client = cognito.UserPoolClient(
            self,
            f"LogsViewerUserPoolClient-{stage}",
            user_pool=self.user_pool,
            user_pool_client_name=f"{stack_name}-{stage}"[:128],
            generate_secret=False,  # SPA: o segredo não pode ir no bundle; o fluxo usa PKCE
            prevent_user_existence_errors=True,
            supported_identity_providers=[cognito.UserPoolClientIdentityProvider.COGNITO],
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=[cognito.OAuthScope.OPENID, cognito.OAuthScope.EMAIL, cognito.OAuthScope.PROFILE],
                callback_urls=callback_urls,
                logout_urls=logout_urls,
            ),
            access_token_validity=Duration.hours(1),
            id_token_validity=Duration.hours(1),
            refresh_token_validity=Duration.days(30),
        )

        self.cognito_authorizer = apigw.CognitoUserPoolsAuthorizer(
            self,
            f"LogsViewerCognitoAuthorizer-{stage}",
            cognito_user_pools=[self.user_pool],
            authorizer_name=f"cognito-authorizer-{stack_name}-{stage}"[:63],
            results_cache_ttl=Duration.seconds(0),
        )

        self.lambda_construct = LambdaConstruct(
            self,
            construct_id=f"Lambda",
            api_gateway_resource=self.apigw_construct.api_gateway_resource,
            stage=stage,
            stack_name=stack_name,
            environment_variables=ENVIRONMENT_VARIABLES,
            authorizer=self.cognito_authorizer,
        )

        # instância SSM manager para passar automaticamente variáveis a um hub de "segredos"
        # da própria conta, evitando ter que manualmente passa-las para o github secrets
        # isso evita problemas de discrepância nos endpoints
        # path SSM: /{stack_name}/{stage}/api/url  (o CD do logs_viewer_front lê esse parâmetro)

        self.ssm_construct = SsmConstruct(
            self,
            stage=stage,
            construct_id=f"{stack_name}SystemsManager",
            stack_name=stack_name,
            api=self.apigw_construct.rest_api,
            api_gateway_resource=self.apigw_construct.api_gateway_resource,
            buckets=None,
            # o CD do logs_viewer_front lê: /logsviewerstackapi/{stage}/cognito/client_id
            extra_params={"cognito/client_id": self.user_pool_client.user_pool_client_id},
        )

        # somente LEITURA nos logs das Lambdas da própria conta/região:
        # - DescribeLogGroups não aceita restrição por recurso (só "*")
        # - FilterLogEvents fica limitado aos log groups /aws/lambda/*
        for function in self.lambda_construct.functions_that_need_cloudwatch_logs_access:
            function.add_to_role_policy(
                iam.PolicyStatement(
                    effect=iam.Effect.ALLOW,
                    actions=["logs:DescribeLogGroups"],
                    resources=["*"],
                )
            )
            function.add_to_role_policy(
                iam.PolicyStatement(
                    effect=iam.Effect.ALLOW,
                    actions=["logs:FilterLogEvents", "logs:GetLogEvents"],
                    resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/lambda/*:*"],
                )
            )
