import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from src.shared.domain.entities.lambda_log_group import LambdaLogGroup
from src.shared.domain.entities.project import Project, ProjectComponent
from src.shared.domain.enums.component_kind_enum import ComponentKindEnum

LAMBDA_LOG_GROUP_PREFIX = "/aws/lambda/"
OTHERS_PROJECT_ID = "others"
OTHERS_PROJECT_NAME = "Outros (sem projeto mapeado)"

_KNOWN_STAGES = ("dev", "homolog", "hml", "prod", "ci", "test")
# CFN trunca o logical id e deixa a cauda do hash (hex maiúsculo), ex: ...CmSimulation02, ...GetCmSimulationFABFC
_TRAILING_HASH_REGEX = re.compile(r"(?<=[a-z])[0-9A-F]{1,8}$")
# "AeroMssLambdasCreateCmSimulation" -> "CreateCmSimulation"
_CONSTRUCT_PREFIX_REGEX = re.compile(r"^[A-Za-z0-9]*?Lambdas?(?=[A-Z])")
_CAMEL_BOUNDARY_REGEX = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
# handler padrão dos MSS: app.{module}_presenter.lambda_handler
_HANDLER_MODULE_REGEX = re.compile(r"^app\.(?P<module>.+)_presenter\.lambda_handler$")


@dataclass(frozen=True)
class _Match:
    project: Project
    component: ProjectComponent
    prefix: str
    index: int


def function_name_from_log_group(log_group_name: str) -> str:
    if log_group_name.startswith(LAMBDA_LOG_GROUP_PREFIX):
        return log_group_name[len(LAMBDA_LOG_GROUP_PREFIX):]
    return log_group_name


def _find_match(function_name: str, projects: List[Project]) -> Optional[_Match]:
    """O prefixo mais longo vence (ex: DevMediasStackV2 ganha de DevMediasStack)."""
    lowered = function_name.lower()
    best: Optional[_Match] = None

    for project in projects:
        for component in project.components:
            for prefix in component.match:
                index = lowered.find(prefix.lower())
                if index < 0:
                    continue
                # o prefixo precisa começar no início do nome ou depois de um '-'
                if index > 0 and function_name[index - 1] != "-":
                    continue
                if best is None or len(prefix) > len(best.prefix):
                    best = _Match(project, component, prefix, index)
    return best


def _camel_to_snake(value: str) -> str:
    return _CAMEL_BOUNDARY_REGEX.sub("_", value).lower()


def _extract_module(function_name: str, match: _Match) -> str:
    # 1) nome explícito: {module}-{StackName}-{stage}  (function_name definido no CDK)
    if match.index > 0:
        return function_name[: match.index - 1]

    # 2) prefixo que já é parte do nome da função: portal-interno-{module}
    if match.prefix.endswith("-"):
        return function_name[len(match.prefix):]

    # 3) nome gerado pelo CloudFormation: {StackName}{stage}-{ConstructId}{hash}-{sufixo}
    parts = function_name.split("-")
    construct = parts[1] if len(parts) >= 3 else parts[-1]
    construct = _TRAILING_HASH_REGEX.sub("", construct)
    construct = _CONSTRUCT_PREFIX_REGEX.sub("", construct)
    return _camel_to_snake(construct) or function_name


def _extract_stage(function_name: str, match: _Match) -> Optional[str]:
    if match.index > 0:
        candidate = function_name.rsplit("-", 1)[-1].lower()
    else:
        candidate = function_name.split("-")[0][len(match.prefix):].lower()
    return candidate if candidate in _KNOWN_STAGES else None


def module_from_handler(handler: Optional[str]) -> Optional[str]:
    match = _HANDLER_MODULE_REGEX.match(handler or "")
    return match.group("module") if match else None


def classify_log_group(
    log_group_name: str,
    projects: List[Project],
    function_handlers: Optional[Dict[str, str]] = None,
) -> LambdaLogGroup:
    """
    Associa um log group ao projeto/repo dono dele (ou ao projeto 'others').
    Quando o handler da função é conhecido, o módulo vem dele (exato); senão, do nome da função.
    """
    function_name = function_name_from_log_group(log_group_name)
    match = _find_match(function_name, projects)
    handler_module = module_from_handler((function_handlers or {}).get(function_name))

    if match is None:
        return LambdaLogGroup(
            log_group_name=log_group_name,
            function_name=function_name,
            project_id=OTHERS_PROJECT_ID,
            module=handler_module or function_name,
        )

    return LambdaLogGroup(
        log_group_name=log_group_name,
        function_name=function_name,
        project_id=match.project.project_id,
        component_repo=match.component.repo,
        component_kind=ComponentKindEnum(match.component.kind),
        module=handler_module or _extract_module(function_name, match),
        stage=_extract_stage(function_name, match),
    )


def classify_log_groups(
    log_group_names: List[str],
    projects: List[Project],
    function_handlers: Optional[Dict[str, str]] = None,
) -> List[LambdaLogGroup]:
    return [classify_log_group(name, projects, function_handlers) for name in sorted(log_group_names)]
