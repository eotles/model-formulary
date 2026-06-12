"""Example: hosting the REAL M-CURES model via its published artifacts.

Why this is a plugin and not a JSON spec
----------------------------------------
The deployed M-CURES (Kamran et al., BMJ 2022) is not a small logistic
regression over a few vitals. As published in the authors' MIT-licensed
repository (https://github.com/MLD3/M-CURES), it is:

  * an **ensemble of scikit-learn classifiers** serialized in
    ``models_dict.joblib`` (key ``mcures_clfs``), scored as the mean of each
    classifier's ``predict_proba(...)[:, 1]``; and
  * applied to a **high-dimensional, discretized sparse feature matrix** built
    by their multi-stage preprocessing pipeline (demographics, vitals, labs,
    flow, meds -> discretize -> combine).

So the genuine "weights" live in a binary joblib over hundreds of engineered
features — they cannot be hand-typed into an MDCalc-style form, and the built-in
``mcures`` spec is therefore only a labelled DEMO. The honest way to host the
real model is to load the authors' own artifacts and reproduce their scoring,
then validate against the sample cohort they ship.

This file is a scaffold: point it at the real artifacts and run their
preprocessing. It deliberately does not fabricate coefficients.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from model_formulary import BaseTool, ToolResult, get_registry


class MCuresModel(BaseTool):
    """Hosts the published M-CURES ensemble from models_dict.joblib.

    Args:
        models_dict_path: path to the ``models_dict.joblib`` from MLD3/M-CURES.
        feature_builder: callable mapping a patient record to the discretized
            sparse feature matrix M-CURES expects. Reproduce this from the
            repository's ``preprocessing/`` pipeline (1-demog .. 4-combine) and
            ``metadata/out_*/{discretization,feature_names}.json``. Approximating
            it will silently produce wrong scores, so validate against the
            repo's ``evaluation/sample_cohort.csv`` before any real use.
    """

    id = "mcures_real"
    name = "M-CURES (published ensemble)"

    def __init__(self, models_dict_path: str | Path, feature_builder):
        import joblib  # imported lazily so the package core stays stdlib-only

        bundle = joblib.load(models_dict_path)
        self.classifiers = bundle["mcures_clfs"]
        self.feature_builder = feature_builder

    def describe(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "category": "deterioration",
            "type": "python",
            "status": "validated-artifact",
            "description": (
                "Mean predicted probability across the published M-CURES "
                "classifier ensemble. Requires the authors' models_dict.joblib "
                "and a faithful reproduction of their preprocessing pipeline."
            ),
            "citation": (
                "Kamran F, Tang S, Otles E, et al. BMJ. 2022;376:e068576. "
                "Artifacts: https://github.com/MLD3/M-CURES (MIT)."
            ),
            "inputs": [{"id": "record", "label": "Patient record", "type": "object"}],
            "disclaimer": (
                "Validate end-to-end against the repository's sample cohort "
                "before any use. Research and education only."
            ),
        }

    def run(self, inputs: Mapping[str, Any]) -> ToolResult:
        import numpy as np

        feature_matrix = self.feature_builder(inputs["record"])
        per_model = np.array(
            [clf.predict_proba(feature_matrix)[:, 1] for clf in self.classifiers]
        )
        score = float(per_model.mean(axis=0)[0])
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            value=score,
            unit="probability",
            interpretation=None,
            detail={"n_models": len(self.classifiers)},
            disclaimer="Research and education only; validate before any use.",
        )


if __name__ == "__main__":
    # 1. Clone https://github.com/MLD3/M-CURES and obtain models_dict.joblib.
    # 2. Implement `build_features` by porting their preprocessing pipeline.
    # 3. Register and validate against evaluation/sample_cohort.csv.
    #
    # def build_features(record):
    #     ...  # -> scipy.sparse matrix matching metadata/.../feature_names.json
    #
    # registry = get_registry()
    # registry.register(MCuresModel("models_dict.joblib", build_features))
    print(MCuresModel.__doc__)
