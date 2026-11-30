# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

import json

import jubilant
import pytest

# Maps a --scenario to the deployment model name, the Terraform root module to
# apply (relative to the repository root), the extra `-var` arguments, and the
# applications that must be present in the deployment.
SCENARIOS = {
    "kserve-knative": {
        "model": "kserve",
        "module_path": "terraform/products/kserve",
        "tf_vars": ["-var", "kserve_mode=knative"],
        "apps": ["kserve-controller"],
    },
    "kserve-standard": {
        "model": "kserve",
        "module_path": "terraform/products/kserve",
        "tf_vars": ["-var", "kserve_mode=standard"],
        "apps": ["kserve-controller"],
    },
    "llm-cos": {
        "model": "kserve-llm",
        "module_path": "terraform/deployments/llm-cos",
        "tf_vars": [],
        "apps": [
            "envoy-controller-k8s",
            "envoy-ai-controller-k8s",
            "envoy-ingress-k8s",
            "kserve-controller",
            "kserve-llmisvc",
            "lws-controller",
            "keda-controller",
            "self-signed-certificates",
            "opentelemetry-collector-k8s",
        ],
    },
}


def pytest_addoption(parser):
    """Add CLI options to pytest."""
    parser.addoption(
        "--scenario",
        choices=list(SCENARIOS),
        default="kserve-knative",
        help="Deployment scenario to test.",
    )
    parser.addoption(
        "--use-existing-model",
        action="store_true",
        default=False,
        help=(
            "Test a scenario that is already deployed (e.g. by a CI pipeline): "
            "do not create the model and do not apply Terraform."
        ),
    )


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """Let tests run without the deselected Terraform apply dependency.

    Runs before pytest-dependency reads the option in its own pytest_configure.
    """
    if config.getoption("--use-existing-model"):
        config.option.ignore_unknown_dependency = True


def pytest_collection_modifyitems(config, items):
    """Deselect the Terraform apply test when testing an existing deployment."""
    if not config.getoption("--use-existing-model"):
        return
    deselected = [item for item in items if item.name == "test_apply_terraform_solution"]
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = [item for item in items if item not in deselected]


@pytest.fixture(scope="module")
def scenario(request) -> str:
    """Return the selected deployment scenario."""
    return request.config.getoption("--scenario")


@pytest.fixture(scope="module")
def juju(request, scenario):
    """Create a jubilant.Juju handle bound to the scenario's model.

    The model is created fresh unless --use-existing-model is given, in which
    case the handle attaches to the already deployed model.
    """
    model = SCENARIOS[scenario]["model"]
    if request.config.getoption("--use-existing-model"):
        yield jubilant.Juju(model=model)
        return
    juju_instance = jubilant.Juju()
    juju_instance.add_model(model)
    yield juju_instance


@pytest.fixture(scope="module")
def model_uuid(juju, scenario) -> str:
    """Return the UUID of the pre-created deployment model."""
    model = SCENARIOS[scenario]["model"]
    # `juju show-model` takes the model as a positional, so suppress jubilant's
    # automatic `--model` injection.
    out = juju.cli("show-model", model, "--format=json", include_model=False)
    return json.loads(out)[model]["model-uuid"]


@pytest.fixture(scope="module")
def solution_module_path(scenario) -> str:
    """Return the path to the Terraform root module for the selected scenario."""
    return SCENARIOS[scenario]["module_path"]


@pytest.fixture(scope="module")
def expected_apps(scenario) -> list[str]:
    """Return the applications that must be present in the deployment."""
    return SCENARIOS[scenario]["apps"]


@pytest.fixture(scope="module")
def tf_vars(scenario, model_uuid) -> list[str]:
    """Build the Terraform `-var` arguments for the selected scenario.

    The deployment model is pre-created by the `juju` fixture and referenced by
    its UUID, so every scenario deploys with `create_model=false`. kserve
    scenarios also pass `model_name` (used to configure Knative's gateway
    namespace).
    """
    common = ["-var", f"model_uuid={model_uuid}"]
    if scenario.startswith("kserve-"):
        common += [
            "-var",
            "create_model=false",
            "-var",
            f"model_name={SCENARIOS[scenario]['model']}",
        ]
    return common + SCENARIOS[scenario]["tf_vars"]
