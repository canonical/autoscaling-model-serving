# Autoscaling Model Serving Solution

The autoscaling model serving solution deploys KServe on any Kubernetes cluster.
It ships two product configurations:

* **KServe serving** — the KServe control plane, in either of the two modes
  KServe supports (`kserve_mode`): `knative` (Knative behind an Istio sidecar
  gateway) or `standard` (RawDeployment behind an ambient Istio gateway, no
  Knative). No LLM charms.
* **LLM serving** — the Envoy Gateway plus the KServe LLM stack
  (`kserve-controller` in standard mode, `kserve-llmisvc`, `lws-controller`),
  with COS observability available on request. You bring the models: deploy
  `llm-integrator` or apply `LLMInferenceService` resources on top.

## Install

This repository contains a Terraform solution for the `autoscaling-model-serving`, for more information on usage, please refer to the [solution README.md](https://github.com/canonical/autoscaling-model-serving/tree/track/0.1/terraform).

## Testing an existing deployment (SQA)

`./sqa_tests` runs the integration suite against an already deployed scenario
and writes a JUnit report to `test_results.xml`. It installs its own
dependencies (needs `python3` with `venv`) and uses the current Juju
controller. Arguments are forwarded to pytest; without arguments it runs:

```bash
./sqa_tests --scenario llm-cos --use-existing-model
```

`--use-existing-model` attaches to the deployed models (`kserve-llm` and
`cos` for `llm-cos`) instead of creating a model and applying Terraform.
The script exits 0 when the tests ran, even if some failed; nonzero means
the suite could not run or produce its report.
