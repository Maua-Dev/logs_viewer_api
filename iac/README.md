# IaC — logs_viewer_api

AWS CDK (Python). Stacks: `LogsViewerStackReader` (role de leitura, uma por conta) e `LogsViewerStackApi` (só PRD) (API Gateway + 3 Lambdas + app client no user pool Cognito existente + parâmetros SSM com a URL da API e o client id).

```bash
cd iac
pip install -r requirements-infra.txt -r ../requirements-app.txt
AWS_REGION=sa-east-1 AWS_ACCOUNT_ID=<conta> STACK_NAME=LogsViewerStackApi STAGE=dev COGNITO_USER_POOL_ID=<id do pool> cdk synth
```

- `components/apigw_construct.py`: REST API (path `logs-viewer-api`) e respostas 401/403 com CORS.
- `components/lambda_construct.py`: layer (`src/shared` + dependências), uma Lambda por módulo, todas atrás do `CognitoUserPoolsAuthorizer`.
- `components/ssm_construct.py`: publica `/{stack_name em minúsculas}/{stage}/api/url` para o CD do front.

`DEPLOY_TARGET=reader|api` escolhe qual stack o `app.py` monta. A reader exige `ACCOUNT_ID_PRD`; a api exige `ACCOUNT_ID_DEV`, `ACCOUNT_ID_HML` e `ACCOUNT_ID_PRD`.
