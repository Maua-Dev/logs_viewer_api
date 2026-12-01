import json
import os

os.environ["STAGE"] = "TEST"

from src.shared.helpers.auth.allowed_users import allowed_users_only, get_claims, is_user_allowed


def _event(email=None, verified="true"):
    claims = {}
    if email is not None:
        claims = {"email": email, "email_verified": verified}
    return {"requestContext": {"authorizer": {"claims": claims}}}


class Test_AllowedUsers:
    def test_get_claims(self):
        assert get_claims(_event("a@maua.br"))["email"] == "a@maua.br"
        assert get_claims(None) == {}
        assert get_claims({"requestContext": {"authorizer": {"claims": "x"}}}) == {}

    def test_allowed_email_case_insensitive(self):
        assert is_user_allowed(_event("Alice@maua.br"), "bob@maua.br, alice@maua.br") is True

    def test_unlisted_email_denied(self):
        assert is_user_allowed(_event("carol@maua.br"), "bob@maua.br") is False

    def test_empty_allowlist_denies_everyone(self):
        assert is_user_allowed(_event("alice@maua.br"), "") is False
        assert is_user_allowed(_event("alice@maua.br"), None) is False

    def test_unverified_email_denied(self):
        assert is_user_allowed(_event("alice@maua.br", verified="false"), "alice@maua.br") is False

    def test_missing_claims_denied(self):
        assert is_user_allowed({}, "alice@maua.br") is False
        assert is_user_allowed(_event(None), "alice@maua.br") is False

    def test_decorator_blocks_and_allows(self):
        @allowed_users_only
        def handler(event, context):
            return {"statusCode": 200}

        denied = handler(_event("intruder@maua.br"), None)
        assert denied["statusCode"] == 403
        assert json.loads(denied["body"]) == "User is not allowed to see the logs"

        assert handler(_event("tester@maua.br"), None) == {"statusCode": 200}  # allowlist do STAGE=TEST
