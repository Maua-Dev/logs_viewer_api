from typing import List

from src.shared.domain.entities.lambda_log_group import LambdaLogGroup


class ListProjectLambdasViewmodel:
    def __init__(self, lambdas: List[LambdaLogGroup]):
        self.lambdas = lambdas

    def to_dict(self):
        return {
            "lambdas": [item.model_dump(mode="json") for item in self.lambdas],
            "message": "project lambdas have been retrieved",
        }
