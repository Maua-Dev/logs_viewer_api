# logs_viewer_api 🔎📜

Microsserviço (Clean Arch + AWS Lambda) que **lê os logs das Lambdas no CloudWatch** e os organiza por **projeto → repositório (back/front) → módulo/rota**.
Alimenta o [`logs_viewer_front`](https://github.com/Maua-Dev/logs_viewer_front), onde o time escolhe o projeto, a Lambda e vê os logs numa tabela com filtros.

## Como funciona

1. A API roda **só na conta PRD** e lista os log groups `/aws/lambda/*` da conta escolhida no parâmetro `environment` (`DEV`, `HML` ou `PRD`, padrão `PRD`). Para ler DEV e HML ela assume, via STS, a role somente-leitura `LogsViewerReaderRole` de cada conta.
2. Cada log group é associado a um projeto pelo **prefixo do `STACK_NAME`** do repositório que criou a Lambda (catálogo em [`projects_catalog.json`](src/shared/infra/catalog/projects_catalog.json)).
3. O módulo vem, de preferência, do **handler** da função (`app.{module}_presenter.lambda_handler`, via `lambda:ListFunctions`), que é exato. Isso é necessário porque o CloudFormation **trunca** o nome das funções sem `function_name` (ex: `download_members` vira `Downl…`). Sem o handler, o módulo é extraído do nome, nos formatos que existem hoje:

| Formato do nome | Exemplo | Módulo |
|---|---|---|
| `function_name` explícito do CDK: `{module}-{STACK_NAME}-{stage}` | `create_booking-ReservationStackApi-dev` | `create_booking` |
| Gerado pelo CloudFormation: `{STACK_NAME}{stage}-{ConstructId}{hash}-{sufixo}` | `AeroMssStackdev-AeroMssLambdasCreateCmSimulation02-vcQuOMn3T53i` | `create_cm_simulation` |
| Prefixo fixo: `portal-interno-{module}` | `portal-interno-create_action` | `create_action` |

Log groups que não batem com nenhum projeto aparecem em **"Outros"** — nada fica escondido.

## Rotas

Todas exigem o **ID token do Cognito** no header `Authorization` (sem `Bearer`, igual ao `port_mss_action`).
O API Gateway valida o token com `CognitoUserPoolsAuthorizer` no **user pool que já existe** na conta (os usuários do Portal Interno). Qualquer usuário do pool consegue ver os logs (mesma decisão do `devmaua_go`); se o pool permitir auto-cadastro, isso vale para quem se cadastrar — restrinja desligando o auto-cadastro no pool ou filtrando por grupo (`cognito:groups`).

| Método | Rota | Descrição |
|---|---|---|
| GET | `/projects` | Projetos com Lambdas na conta, com os repositórios e a quantidade de Lambdas |
| GET | `/projects/{project_id}/lambdas` | Lambdas do projeto (módulo, repo, back/front, stage, log group) |
| GET | `/logs` | Eventos de log (ver filtros abaixo) |

Filtros do `GET /logs` (query string):

| Parâmetro | Obrigatório | Descrição |
|---|---|---|
| `environment` | não | `DEV`, `HML` ou `PRD` (padrão `PRD`). Vale também para `/projects` e `/projects/{id}/lambdas` |
| `log_group_name` | um dos dois | Log group de uma Lambda (vem de `/projects/{id}/lambdas`) |
| `project_id` | um dos dois | Busca no projeto inteiro (até 20 log groups; resposta marca `truncated` se cortou) |
| `start_time` / `end_time` | não | Epoch (s ou ms) ou ISO 8601. Padrão: última hora |
| `filter` | não | Texto literal (inclusive request id) |
| `level` | não | `DEBUG`, `INFO`, `WARNING`, `ERROR` ou `PLATFORM` (START/END/REPORT) |
| `limit` | não | 1–500 (padrão 100) |
| `next_token` | não | Token devolvido na resposta anterior, para a próxima página |

Só log groups de Lambdas descobertos são aceitos em `log_group_name`: a API não é um leitor genérico do CloudWatch.

## Estrutura de pastas

```bash
.
├── iac                       # CDK (API Gateway, Lambdas, SSM)
├── src
│   ├── modules
│   │   ├── get_logs
│   │   ├── list_project_lambdas
│   │   └── list_projects
│   └── shared
│       ├── domain            # entities, enums, interfaces de repositório
│       ├── helpers           # errors, http, parsers (log group, nível, datas)
│       └── infra
│           ├── catalog       # projects_catalog.json
│           ├── external      # observability
│           └── repositories  # CloudWatch (prod) e mock (STAGE=TEST)
└── tests
```

Cada módulo segue `presenter → controller → usecase → repositório` (+ `viewmodel`), igual aos demais MSS da Dev. Community.

## Cadastrando um projeto novo

Edite [`projects_catalog.json`](src/shared/infra/catalog/projects_catalog.json) e adicione o projeto com o(s) repo(s) e o **prefixo do `STACK_NAME`** do CD de cada um:

```json
{
  "project_id": "meu_projeto",
  "name": "Meu Projeto",
  "components": [
    {"repo": "meu_projeto_api", "kind": "back", "match": ["MeuProjetoStackApi"]},
    {"repo": "meu_projeto_front", "kind": "front", "match": ["MeuProjetoStackFront"]}
  ]
}
```

O match é por prefixo (sem diferenciar maiúsculas) e o prefixo mais longo vence — por isso `DevMediasStackV2` não é confundido com `DevMediasStack`.

## Rodando localmente

```bash
cp .env.example .env      # STAGE=TEST usa mocks, sem acessar a AWS
pip install -r requirements-dev.txt
pytest
```

## Deploy (CD)

Uma única branch: **`prod`**. Push em `prod` roda testes e `cdk synth` e depois:

1. **`DeployReaderRoles`** (DEV, HML e PRD): cria a stack `LogsViewerStackReader` em cada conta, que contém **apenas** a role `LogsViewerReaderRole` (somente leitura de logs em `/aws/lambda/*`). Só a role de execução das Lambdas da API (`LogsViewerApiLambdaRole`, conta PRD) pode assumi-la. A API **não** é deployada em DEV nem HML.
2. **`DeployToAWS`** (PRD): stack `LogsViewerStackApi` (API Gateway + Lambdas + app client no user pool existente).

Configuração no GitHub:

- **Environment:** `prod`
- **Vars do repositório:** `AWS_DEPLOY_ROLE_ARN_DEV`, `AWS_DEPLOY_ROLE_ARN_HML` e `AWS_DEPLOY_ROLE_ARN_PRD` (ARN da `GithubActionsRole` de cada conta; os ids de conta são extraídos daí)
- **Vars do environment `prod`:** `COGNITO_USER_POOL_ID` (`us-east-1_FyCN8bYwh`) e `LOGS_VIEWER_COGNITO_CALLBACK_URLS` (`https://devwatch.devmaua.com/login`)

A URL da API é publicada no SSM em `/logsviewerstackapi/prod/api/url`, e o id do app client em `/logsviewerstackapi/prod/cognito/client_id`; o CD do front lê os dois, então **nenhuma URL fica no código**.

### Permissões

- Lambdas da API: só escrevem os próprios logs/traces e podem **assumir** as três `LogsViewerReaderRole`.
- `LogsViewerReaderRole` (por conta): `logs:DescribeLogGroups`, `logs:FilterLogEvents`/`GetLogEvents` em `arn:aws:logs:<região>:<conta>:log-group:/aws/lambda/*:*` e `lambda:ListFunctions` (para ler o handler de cada função).
