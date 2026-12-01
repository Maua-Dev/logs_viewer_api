#!/usr/bin/env python3
import os
import re

import aws_cdk as cdk

from adjust_layer_directory import adjust_layer_directory
from stack.iac_stack import IacStack
from stack.reader_stack import ReaderStack

_ALLOWED_STAGES = frozenset({"dev", "homolog", "prod", "ci", "test"})


def resolve_stage() -> str:
    """
    STAGE preferencial; GITHUB_REF_NAME só como fallback.
    Normaliza para dev|homolog|prod|ci|test sem barras (evita refs de PR tipo N/merge).
    """
    raw = (os.environ.get("STAGE") or os.environ.get("GITHUB_REF_NAME") or "dev").strip().lower()
    # "123/merge", "infra/foo" → segmento seguro
    if "/" in raw:
        head, _, tail = raw.partition("/")
        if head in _ALLOWED_STAGES:
            return head
        if head == "infra":
            return "ci"
        if tail in _ALLOWED_STAGES:
            return tail
        return "ci"
    if raw in _ALLOWED_STAGES:
        return raw
    # branch feature / nome inválido → ci (seguro para synth; CD só roda em dev|homolog|prod)
    sanitized = re.sub(r"[^a-z0-9-]", "-", raw).strip("-") or "ci"
    return sanitized if sanitized in _ALLOWED_STAGES else "ci"


print("Starting the CDK")

# DEPLOY_TARGET=api    -> API (API Gateway + Lambdas), só na conta PRD
# DEPLOY_TARGET=reader -> role de leitura de logs, em cada conta (DEV, HML, PRD)
deploy_target = os.environ.get("DEPLOY_TARGET", "api")

if deploy_target == "api":
    print("Adjusting the layer directory")
    adjust_layer_directory()
    print("Finished adjusting the layer directory")


app = cdk.App()

aws_region = os.environ.get("AWS_REGION")
aws_account_id = os.environ.get("AWS_ACCOUNT_ID")
stack_name = os.environ.get("STACK_NAME")
stage = resolve_stage()

tags = {
    # nome do MSS (o deployGuard bloqueia o deploy enquanto continuar 'Template')
    'project': 'LogsViewer',
    'stage': stage,
    'stack': stack_name,
    'owner': 'DevCommunity',
}

environment = cdk.Environment(account=aws_account_id, region=aws_region)

if deploy_target == "reader":
    ReaderStack(
        app,
        stack_id=stack_name,
        prod_account_id=os.environ["ACCOUNT_ID_PRD"],
        env=environment,
        tags=tags,
    )
else:
    IacStack(
        app,
        stack_id=stack_name,
        stack_name=stack_name,
        stage=stage,
        env=environment,
        tags=tags,
    )

app.synth()
