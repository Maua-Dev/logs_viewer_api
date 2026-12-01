import os
import time
from datetime import datetime, timedelta, timezone

import pytest

os.environ["STAGE"] = "TEST"

from src.shared.domain.enums.environment_enum import EnvironmentEnum
from src.shared.infra.repositories.log_repository_cloudwatch import LogRepositoryCloudWatch

ROLES = {
    EnvironmentEnum.DEV: "arn:aws:iam::111111111111:role/LogsViewerReaderRole",
    EnvironmentEnum.HML: "arn:aws:iam::222222222222:role/LogsViewerReaderRole",
    EnvironmentEnum.PRD: "arn:aws:iam::333333333333:role/LogsViewerReaderRole",
}


class FakeSts:
    def __init__(self, ttl_seconds=3600):
        self.calls = []
        self.ttl_seconds = ttl_seconds

    def assume_role(self, RoleArn, RoleSessionName, DurationSeconds):
        self.calls.append(RoleArn)
        return {"Credentials": {
            "AccessKeyId": "AKIA", "SecretAccessKey": "secret", "SessionToken": f"token-{RoleArn[13:25]}",
            "Expiration": datetime.now(timezone.utc) + timedelta(seconds=self.ttl_seconds),
        }}


class FakePaginator:
    def __init__(self, names):
        self.names = names

    def paginate(self, logGroupNamePrefix):
        yield {"logGroups": [{"logGroupName": name} for name in self.names[:1]]}
        yield {"logGroups": [{"logGroupName": name} for name in self.names[1:]]}


class FakeLogs:
    def __init__(self, token):
        self.token = token
        self.params = None
        self.describe_calls = 0

    def get_paginator(self, name):
        assert name == "describe_log_groups"
        self.describe_calls += 1
        return FakePaginator([f"/aws/lambda/fn-a-{self.token}", f"/aws/lambda/fn-b-{self.token}"])

    def filter_log_events(self, **params):
        self.params = params
        return {
            "events": [{"eventId": "1", "timestamp": 1700000000000, "message": "[ERROR]\tboom\n", "logStreamName": "s"}],
            "nextToken": "next",
        }


def _repo(sts=None):
    created = []

    def factory(credentials):
        client = FakeLogs(credentials["SessionToken"])
        created.append(client)
        return client

    repo = LogRepositoryCloudWatch(region="us-east-1", reader_role_arns=ROLES, sts_client=sts or FakeSts(), logs_client_factory=factory)
    return repo, created


class Test_LogRepositoryCloudWatch:
    def test_each_environment_assumes_its_own_role(self):
        sts = FakeSts()
        repo, _ = _repo(sts)

        dev = repo.list_log_groups(EnvironmentEnum.DEV)
        hml = repo.list_log_groups(EnvironmentEnum.HML)

        assert sts.calls == [ROLES[EnvironmentEnum.DEV], ROLES[EnvironmentEnum.HML]]
        assert dev == ["/aws/lambda/fn-a-token-111111111111", "/aws/lambda/fn-b-token-111111111111"]
        assert hml[0].endswith("token-222222222222")

    def test_credentials_and_listing_are_cached(self):
        sts = FakeSts()
        repo, clients = _repo(sts)

        repo.list_log_groups(EnvironmentEnum.PRD)
        repo.list_log_groups(EnvironmentEnum.PRD)
        repo.get_log_events(EnvironmentEnum.PRD, "/aws/lambda/x", 1, 2)

        assert len(sts.calls) == 1
        assert clients[0].describe_calls == 1

    def test_expiring_credentials_are_renewed(self):
        sts = FakeSts(ttl_seconds=60)  # abaixo da margem de renovação
        repo, _ = _repo(sts)

        repo.get_log_events(EnvironmentEnum.DEV, "/aws/lambda/x", 1, 2)
        repo.get_log_events(EnvironmentEnum.DEV, "/aws/lambda/x", 1, 2)

        assert len(sts.calls) == 2

    def test_missing_role_for_environment(self):
        repo = LogRepositoryCloudWatch(region="us-east-1", reader_role_arns={}, sts_client=FakeSts(), logs_client_factory=lambda c: FakeLogs("x"))

        with pytest.raises(Exception, match="not configured for environment DEV"):
            repo.list_log_groups(EnvironmentEnum.DEV)

    def test_get_log_events_builds_literal_filter_and_parses_events(self):
        repo, clients = _repo()

        events, token = repo.get_log_events(
            EnvironmentEnum.PRD, "/aws/lambda/x", 10, 20, filter_text='say "hi"', limit=5, next_token="abc"
        )

        params = clients[0].params
        assert params["filterPattern"] == '"say \\"hi\\""'
        assert params["nextToken"] == "abc" and params["limit"] == 5
        assert token == "next"
        assert events[0].level.value == "ERROR" and events[0].message == "[ERROR]\tboom"
        assert events[0].log_group_name == "/aws/lambda/x"
