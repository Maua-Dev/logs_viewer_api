from enum import Enum
import os
from typing import Optional

from src.shared.domain.observability.observability_interface import IObservability
from src.shared.domain.repositories.log_repository_interface import ILogRepository
from src.shared.domain.repositories.project_repository_interface import IProjectRepository


class STAGE(Enum):
    DOTENV = "DOTENV"
    DEV = "DEV"
    HOMOLOG = "HOMOLOG"
    PROD = "PROD"
    TEST = "TEST"


class Environments:
    """
    Defines the environment variables for the application. You should not instantiate this class directly. Please use Environments.get_envs() method instead.

    Usage:

    """
    # essenciais
    stage: STAGE
    region: str
    mss_name: str
    # essenciais

    # prefixo dos log groups que a API enxerga (as Lambdas escrevem em /aws/lambda/<function_name>)
    log_group_prefix: str
    # e-mails (separados por vírgula) autorizados a ver os logs; vazio = ninguém entra
    allowed_emails: Optional[str] = None

    def _configure_local(self):
        from dotenv import load_dotenv
        load_dotenv()
        os.environ["STAGE"] = os.environ.get("STAGE") or STAGE.DOTENV.value

    def load_envs(self):
        if "STAGE" not in os.environ or os.environ["STAGE"] == STAGE.DOTENV.value:
            self._configure_local()

        self.stage = STAGE[os.environ.get("STAGE")]
        self.mss_name = os.environ.get("MSS_NAME")

        if self.stage == STAGE.TEST:
            self.region = "sa-east-1"
            self.log_group_prefix = "/aws/"
            self.allowed_emails = "tester@maua.br"

        else:
            # todas essas variáveis vem de ENVIRONMENT_VARIABLES em iac_stack_template.py
            self.region = os.environ.get("REGION")
            self.log_group_prefix = os.environ.get("LOG_GROUP_PREFIX") or "/aws/lambda/"
            self.allowed_emails = os.environ.get("ALLOWED_EMAILS")

    @staticmethod
    def get_log_repo() -> ILogRepository:
        if Environments.get_envs().stage == STAGE.TEST:
            from src.shared.infra.repositories.log_repository_mock import LogRepositoryMock
            return LogRepositoryMock
        elif Environments.get_envs().stage in [STAGE.DEV, STAGE.HOMOLOG, STAGE.PROD]:
            from src.shared.infra.repositories.log_repository_cloudwatch import LogRepositoryCloudWatch
            return LogRepositoryCloudWatch
        else:
            raise Exception("No log repository found for this stage")

    @staticmethod
    def get_project_repo() -> IProjectRepository:
        if Environments.get_envs().stage == STAGE.TEST:
            from src.shared.infra.repositories.project_repository_mock import ProjectRepositoryMock
            return ProjectRepositoryMock
        elif Environments.get_envs().stage in [STAGE.DEV, STAGE.HOMOLOG, STAGE.PROD]:
            from src.shared.infra.repositories.project_repository_json import ProjectRepositoryJson
            return ProjectRepositoryJson
        else:
            raise Exception("No project repository found for this stage")

    @staticmethod
    def get_observability() -> IObservability:
        if Environments.get_envs().stage == STAGE.TEST:
            from src.shared.infra.external.observability.observability_mock import ObservabilityMock
            return ObservabilityMock
        elif Environments.get_envs().stage in [STAGE.DEV, STAGE.HOMOLOG, STAGE.PROD]:
            from src.shared.infra.external.observability.observability_aws import ObservabilityAWS
            return ObservabilityAWS
        else:
            raise Exception("No observability class found for this stage")

    @staticmethod
    def get_envs() -> "Environments":
        """
        Returns the Environments object. This method should be used to get the Environments object instead of instantiating it directly.
        :return: Environments (stage={self.stage}, region={self.region}, log_group_prefix={self.log_group_prefix})

        """
        envs = Environments()
        envs.load_envs()
        return envs

    def __repr__(self):
        return self.__dict__
