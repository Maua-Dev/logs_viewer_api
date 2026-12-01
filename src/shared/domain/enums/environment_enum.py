from enum import Enum


class EnvironmentEnum(Enum):
    """Conta AWS (ambiente) de onde os logs são lidos. A API roda em PRD e lê as três contas."""
    DEV = "DEV"
    HML = "HML"
    PRD = "PRD"
