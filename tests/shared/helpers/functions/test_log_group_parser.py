import pytest

from src.shared.domain.enums.component_kind_enum import ComponentKindEnum
from src.shared.helpers.functions.log_group_parser import (
    module_from_handler,
    OTHERS_PROJECT_ID,
    classify_log_group,
    classify_log_groups,
    function_name_from_log_group,
)
from src.shared.infra.repositories.project_repository_json import ProjectRepositoryJson


class Test_LogGroupParser:
    def setup_method(self):
        self.projects = ProjectRepositoryJson().get_all_projects()

    def test_function_name_from_log_group(self):
        assert function_name_from_log_group("/aws/lambda/abc") == "abc"
        assert function_name_from_log_group("/aws/apigateway/welcome") == "/aws/apigateway/welcome"

    def test_explicit_function_name(self):
        result = classify_log_group("/aws/lambda/create_booking-ReservationStackApi-dev", self.projects)

        assert result.project_id == "reservation"
        assert result.component_repo == "reservation_api"
        assert result.component_kind == ComponentKindEnum.BACK
        assert result.module == "create_booking"
        assert result.stage == "dev"

    def test_cloudformation_generated_name_with_truncated_hash(self):
        name = "/aws/lambda/AeroMssStackdev-AeroMssLambdasCreateCmSimulation02-vcQuOMn3T53i"
        result = classify_log_group(name, self.projects)

        assert result.project_id == "aero"
        assert result.component_repo == "aero_mss"
        assert result.module == "create_cm_simulation"
        assert result.stage == "dev"

    @pytest.mark.parametrize("name,module", [
        ("/aws/lambda/AeroMssStackdev-AeroMssLambdasDeleteCmSimulationD0-vgt6vbSkPgfgc", "delete_cm_simulation"),
        ("/aws/lambda/AeroMssStackdev-AeroMssLambdasGetAllCmSimulation69-Kui6zrsry16v", "get_all_cm_simulation"),
        ("/aws/lambda/AeroMssStackdev-AeroMssLambdasGetCmSimulationFABFC-lzCLokAoNhi7", "get_cm_simulation"),
        ("/aws/lambda/AeroMssStackdev-AeroMssLambdasUpdateCmSimulation5B-I4uQtKUEQtNd", "update_cm_simulation"),
    ])
    def test_cloudformation_generated_names(self, name, module):
        assert classify_log_group(name, self.projects).module == module

    def test_front_stack_lambda(self):
        name = "/aws/lambda/AeroStackFront-CustomS3AutoDeleteObjectsCustomReso-WMZjY89IVLfN"
        result = classify_log_group(name, self.projects)

        assert result.project_id == "aero"
        assert result.component_repo == "aero_front"
        assert result.component_kind == ComponentKindEnum.FRONT

    def test_longest_prefix_wins(self):
        v2 = classify_log_group("/aws/lambda/calculate_mean-DevMediasStackV2-dev", self.projects)
        assert v2.project_id == "dev_medias"
        assert v2.module == "calculate_mean"

    def test_prefix_inside_function_name(self):
        result = classify_log_group("/aws/lambda/portal-interno-create_action", self.projects)

        assert result.project_id == "portal_interno"
        assert result.module == "create_action"

    def test_unknown_goes_to_others(self):
        result = classify_log_group("/aws/lambda/something-completely-unknown", self.projects)

        assert result.project_id == OTHERS_PROJECT_ID
        assert result.component_repo is None
        assert result.module == "something-completely-unknown"

    def test_classify_log_groups_is_sorted(self):
        names = ["/aws/lambda/b-ReservationStackApi-dev", "/aws/lambda/a-ReservationStackApi-dev"]
        assert [item.module for item in classify_log_groups(names, self.projects)] == ["a", "b"]

    def test_module_from_handler(self):
        assert module_from_handler("app.download_members_presenter.lambda_handler") == "download_members"
        assert module_from_handler("index.handler") is None
        assert module_from_handler(None) is None

    def test_handler_gives_the_exact_module_when_the_name_is_truncated(self):
        # o CloudFormation corta o nome da função: "download_members" vira "Downl"
        name = "/aws/lambda/PortalInternoActionStackprod-Downl1A2B3C4D-AbCdEfGh1234"
        function_name = "PortalInternoActionStackprod-Downl1A2B3C4D-AbCdEfGh1234"
        handlers = {function_name: "app.download_members_presenter.lambda_handler"}

        without_handler = classify_log_group(name, self.projects)
        with_handler = classify_log_group(name, self.projects, handlers)

        assert without_handler.project_id == with_handler.project_id == "portal_interno"
        assert without_handler.module == "downl"
        assert with_handler.module == "download_members"

    def test_handler_also_names_functions_outside_the_catalog(self):
        name = "/aws/lambda/some-unknown-fn"
        result = classify_log_group(name, self.projects, {"some-unknown-fn": "app.do_thing_presenter.lambda_handler"})

        assert result.project_id == OTHERS_PROJECT_ID
        assert result.module == "do_thing"
