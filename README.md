# logs_viewer_api 🔎📜

Microsserviço (Clean Arch + AWS Lambda) que **lê os logs das Lambdas no CloudWatch** e os organiza por **projeto → repositório (back/front) → módulo/rota**.
Alimenta o [`logs_viewer_front`](https://github.com/Maua-Dev/logs_viewer_front), onde o time escolhe o projeto, a Lambda e vê os logs numa tabela com filtros.

## Como funciona

1. A API lista os log groups `/aws/lambda/*` da **conta onde ela está deployada** (dev, homolog ou prod — cada stage enxerga a sua própria conta).
2. Cada log group é associado a um projeto pelo **prefixo do `STACK_NAME`** do repositório que criou a Lambda (catálogo em [`projects_catalog.json`](src/shared/infra/catalog/projects_catalog.json)).
3. O módulo é extraído do nome da função, nos dois formatos que existem hoje:

| Formato do nome | Exemplo | Módulo |
|---|---|---|
| `function_name` explícito do CDK: `{module}-{STACK_NAME}-{stage}` | `create_booking-ReservationStackApi-dev` | `create_booking` |
| Gerado pelo CloudFormation: `{STACK_NAME}{stage}-{ConstructId}{hash}-{sufixo}` | `AeroMssStackdev-AeroMssLambdasCreateCmSimulation02-vcQuOMn3T53i` | `create_cm_simulation` |
| Prefixo fixo: `portal-interno-{module}` | `portal-interno-create_action` | `create_action` |

Log groups que não batem com nenhum projeto aparecem em **"Outros"** — nada fica escondido.

## Rotas

Todas exigem o **ID token do Cognito** no header `Authorization` (sem `Bearer`, igual ao `port_mss_action`).
O API Gateway valida o token com `CognitoUserPoolsAuthorizer` no **user pool que já existe** na conta (os usuários do Portal Interno) e, depois, a API só libera e-mails verificados listados em `ALLOWED_EMAILS`. Como o pool aceita auto-cadastro, logar não basta: **lista vazia = ninguém entra** (resposta 403).

| Método | Rota | Descrição |
|---|---|---|
| GET | `/projects` | Projetos com Lambdas na conta, com os repositórios e a quantidade de Lambdas |
| GET | `/projects/{project_id}/lambdas` | Lambdas do projeto (módulo, repo, back/front, stage, log group) |
| GET | `/logs` | Eventos de log (ver filtros abaixo) |

Filtros do `GET /logs` (query string):

| Parâmetro | Obrigatório | Descrição |
|---|---|---|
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

Push em `dev`, `homolog` ou `prod` roda os testes, o `cdk synth` e o deploy na conta do stage (`GithubActionsRole` via OIDC).

- **Secrets (organização):** `AWS_ACCOUNT_ID_DEV`, `AWS_ACCOUNT_ID_HOML`, `AWS_ACCOUNT_ID_PROD`
- **Vars (organização ou repo):** `AWS_REGION`
- **Vars (por Environment `dev`/`homolog`/`prod`):**
  - `COGNITO_USER_POOL_ID` — id do user pool existente naquela conta (output `UserPoolId-{stage}` da stack do `port_mss_action`)
  - `LOGS_VIEWER_COGNITO_CALLBACK_URLS` — URLs do front separadas por vírgula, ex: `https://logs.dev.devmaua.com/login` (o localhost `http://localhost:3000/login` é incluído quando a var está vazia)
  - `LOGS_VIEWER_ALLOWED_EMAILS` — e-mails que podem ver os logs, separados por vírgula
- **Environments:** `dev`, `homolog`, `prod`

O CD cria um **app client próprio** no pool existente (SPA, sem secret, authorization code + PKCE) e publica o id dele no SSM em `/logsviewerstackapi/{stage}/cognito/client_id`. O pool em si não é criado nem alterado.

A URL da API é publicada no SSM em `/logsviewerstackapi/{stage}/api/url`; o CD do front lê esse parâmetro, então **nenhuma URL fica no código**.

### Permissões na AWS

As Lambdas recebem somente leitura: `logs:DescribeLogGroups` e `logs:FilterLogEvents`/`GetLogEvents` em `arn:aws:logs:<região>:<conta>:log-group:/aws/lambda/*:*`.
