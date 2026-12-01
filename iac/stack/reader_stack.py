from aws_cdk import (
    CfnOutput,
    Stack,
    aws_iam as iam,
)
from constructs import Construct

# nomes fixos: a stack da API (conta PRD) precisa conhecer os dois sem depender de outputs de outras contas
READER_ROLE_NAME = "LogsViewerReaderRole"
API_LAMBDA_ROLE_NAME = "LogsViewerApiLambdaRole"


class ReaderStack(Stack):
    """
    Deployada em CADA conta (DEV, HML, PRD): cria a role somente-leitura de logs que a API
    (rodando na conta PRD) assume para ler o CloudWatch daquela conta.
    """

    def __init__(self, scope: Construct, stack_id: str, prod_account_id: str, **kwargs) -> None:
        super().__init__(scope, stack_id, **kwargs)

        # só a role de execução das Lambdas da API, na conta PRD, pode assumir esta role
        # (a condição por PrincipalArn dispensa a role já existir no momento do deploy)
        self.reader_role = iam.Role(
            self,
            "LogsViewerReaderRole",
            role_name=READER_ROLE_NAME,
            description="Leitura de logs das Lambdas para o DevWatch (logs_viewer_api)",
            assumed_by=iam.AccountPrincipal(prod_account_id).with_conditions(
                {
                    "ArnEquals": {
                        "aws:PrincipalArn": f"arn:aws:iam::{prod_account_id}:role/{API_LAMBDA_ROLE_NAME}"
                    }
                }
            ),
        )

        # ListFunctions (também só "*") dá o handler de cada função: é dele que sai o nome exato do módulo,
        # já que o CloudFormation trunca o nome da função e do log group
        self.reader_role.add_to_policy(
            iam.PolicyStatement(effect=iam.Effect.ALLOW, actions=["lambda:ListFunctions"], resources=["*"])
        )

        # DescribeLogGroups não aceita restrição por recurso (só "*"); a leitura dos eventos fica limitada a /aws/lambda/*
        self.reader_role.add_to_policy(
            iam.PolicyStatement(effect=iam.Effect.ALLOW, actions=["logs:DescribeLogGroups"], resources=["*"])
        )
        self.reader_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["logs:FilterLogEvents", "logs:GetLogEvents"],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/lambda/*:*"],
            )
        )

        CfnOutput(self, "ReaderRoleArn", value=self.reader_role.role_arn)
