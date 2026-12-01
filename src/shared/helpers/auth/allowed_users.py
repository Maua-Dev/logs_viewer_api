"""
Controle de acesso por e-mail, depois do CognitoUserPoolsAuthorizer do API Gateway.

O user pool da Dev. Community aceita auto-cadastro, então estar logado não basta para ver logs.
O authorizer do API Gateway valida o ID token; aqui conferimos se o e-mail (claim do token) está em
ALLOWED_EMAILS. Lista vazia = ninguém entra.
"""
from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Optional

from src.shared.environments import Environments
from src.shared.helpers.external_interfaces.http_lambda_requests import LambdaHttpResponse


def get_claims(event: Optional[dict]) -> dict:
    """Claims do ID token: event["requestContext"]["authorizer"]["claims"] (REST API + Cognito authorizer)."""
    authorizer = ((event or {}).get("requestContext") or {}).get("authorizer") or {}
    claims = authorizer.get("claims")
    return claims if isinstance(claims, dict) else {}


def is_user_allowed(event: Optional[dict], allowed_emails: Optional[str]) -> bool:
    allowed = {email.strip().lower() for email in (allowed_emails or "").split(",") if email.strip()}
    claims = get_claims(event)

    email = str(claims.get("email") or "").strip().lower()
    # API Gateway entrega os claims como string ("true"), não bool
    email_verified = str(claims.get("email_verified", "false")).lower() == "true"

    return bool(email) and email_verified and email in allowed


def allowed_users_only(handler: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator para o lambda_handler dos presenters (aplicar por baixo de @observed_handler)."""

    @wraps(handler)
    def inner(event: Any, context: Any) -> Any:
        if not is_user_allowed(event, Environments.get_envs().allowed_emails):
            return LambdaHttpResponse(
                status_code=403, body="User is not allowed to see the logs"
            ).toDict()
        return handler(event, context)

    return inner
