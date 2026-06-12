"""Golden-value tests for the built-in calculators."""

import pytest

from model_formulary import get_registry
from model_formulary.engine import InputError

registry = get_registry(include_env_path=False)


def run(tool_id, **inputs):
    return registry.run(tool_id, inputs)


def test_registry_loads_all_specs():
    ids = registry.ids()
    for expected in [
        "apgar", "centor", "cha2ds2_vasc", "child_pugh", "cockcroft_gault",
        "curb65", "ecart", "fib4", "gcs", "has_bled", "heart_score", "lrinec",
        "mcures", "meld_na", "michigan_cdi", "news2", "perc", "qsofa", "sirs",
        "sofa", "timi_ua_nstemi", "wells_dvt", "wells_pe",
    ]:
        assert expected in ids


def test_cha2ds2_vasc():
    result = run(
        "cha2ds2_vasc", age="ge75", sex_female=True, chf=True, htn=True,
        stroke_tia_te=True, vascular_disease=True, diabetes=True,
    )
    assert result.value == 9
    assert result.interpretation["risk"] == "Moderate–high"

    result = run(
        "cha2ds2_vasc", age="lt65", sex_female=False, chf=False, htn=False,
        stroke_tia_te=False, vascular_disease=False, diabetes=False,
    )
    assert result.value == 0
    assert result.interpretation["risk"] == "Low"

    result = run(
        "cha2ds2_vasc", age="65_74", sex_female=True, chf=False, htn=True,
        stroke_tia_te=False, vascular_disease=False, diabetes=True,
    )
    assert result.value == 4


def test_has_bled():
    all_on = {i["id"]: True for i in registry.get("has_bled").describe()["inputs"]}
    result = run("has_bled", **all_on)
    assert result.value == 9
    assert result.interpretation["risk"] == "High"


def test_lrinec():
    result = run("lrinec", crp=160, wbc=26, hemoglobin=10, sodium=130, creatinine=2, glucose=200)
    assert result.value == 13
    assert result.interpretation["risk"] == "High"

    result = run("lrinec", crp=50, wbc=10, hemoglobin=14, sodium=140, creatinine=1.0, glucose=100)
    assert result.value == 0
    assert result.interpretation["risk"] == "Low"

    # Published band boundaries.
    boundaries = run("lrinec", crp=150, wbc=15, hemoglobin=13.5, sodium=135, creatinine=1.6, glucose=180)
    assert boundaries.detail["points"] == {
        "crp": 4, "wbc": 1, "hemoglobin": 1, "sodium": 0, "creatinine": 0, "glucose": 0,
    }


def test_wells_dvt():
    result = run(
        "wells_dvt", active_cancer=True, paralysis=True, bedridden=True,
        tenderness=True, entire_leg_swollen=True, calf_swelling=True,
        pitting_edema=True, collateral_veins=True, previous_dvt=True,
        alternative_diagnosis=True,
    )
    assert result.value == 7
    falsy = {i["id"]: False for i in registry.get("wells_dvt").describe()["inputs"]}
    result = run("wells_dvt", **{**falsy, "alternative_diagnosis": True})
    assert result.value == -2
    assert result.interpretation["risk"] == "Low"


def test_wells_pe():
    result = run(
        "wells_pe", dvt_signs=True, pe_most_likely=True, tachycardia=True,
        immobilization=False, previous_pe_dvt=False, hemoptysis=False, malignancy=False,
    )
    assert result.value == 7.5
    assert result.interpretation["risk"] == "High"

    falsy = {i["id"]: False for i in registry.get("wells_pe").describe()["inputs"]}
    assert run("wells_pe", **falsy).interpretation["risk"] == "Low"


def test_perc():
    falsy = {i["id"]: False for i in registry.get("perc").describe()["inputs"]}
    assert run("perc", **falsy).interpretation["risk"] == "PERC negative"
    assert run("perc", **{**falsy, "hemoptysis": True}).interpretation["risk"] == "PERC positive"


def test_curb65():
    result = run("curb65", confusion=True, bun_elevated=True, rr_ge30=True, low_bp=True, age_ge65=True)
    assert result.value == 5
    assert result.interpretation["risk"] == "High"


def test_qsofa_and_sirs():
    assert run("qsofa", rr_ge22=True, altered_mentation=True, sbp_le100=True).value == 3
    assert run("qsofa", rr_ge22=True, altered_mentation=False, sbp_le100=False).interpretation["risk"] == "Low"
    sirs = run("sirs", temp_abnormal=True, hr_gt90=True, rr_or_paco2=False, wbc_abnormal=False)
    assert sirs.interpretation["risk"] == "SIRS positive"


def test_sofa():
    spec = registry.get("sofa").describe()
    best = {i["id"]: i["options"][0]["value"] for i in spec["inputs"]}
    worst = {i["id"]: i["options"][-1]["value"] for i in spec["inputs"]}
    assert run("sofa", **best).value == 0
    result = run("sofa", **worst)
    assert result.value == 24
    assert result.interpretation["risk"] == "Very high"


def test_centor():
    result = run("centor", age="3_14", exudate=True, tender_nodes=True, fever=True, no_cough=True)
    assert result.value == 5
    assert result.interpretation["risk"] == "High"
    result = run("centor", age="ge45", exudate=False, tender_nodes=False, fever=False, no_cough=False)
    assert result.value == -1
    assert result.interpretation["risk"] == "Very low"


def test_heart_score():
    result = run("heart_score", history="highly", ecg="st_deviation", age="ge65",
                 risk_factors="ge3", troponin="gt3x")
    assert result.value == 10
    assert result.interpretation["risk"] == "High"
    result = run("heart_score", history="slightly", ecg="normal", age="lt45",
                 risk_factors="none", troponin="normal")
    assert result.value == 0
    assert result.interpretation["risk"] == "Low"


def test_news2():
    result = run("news2", respiratory_rate=22, spo2=93, supplemental_o2=True,
                 temperature=39.5, systolic_bp=95, heart_rate=115, consciousness="cvpu")
    assert result.value == 15
    assert result.interpretation["risk"] == "High"

    result = run("news2", respiratory_rate=16, spo2=98, supplemental_o2=False,
                 temperature=37.0, systolic_bp=120, heart_rate=70, consciousness="alert")
    assert result.value == 0

    # RCP chart boundary checks.
    boundary = run("news2", respiratory_rate=21, spo2=95, supplemental_o2=False,
                   temperature=38.0, systolic_bp=111, heart_rate=91, consciousness="alert")
    assert boundary.detail["points"] == {
        "respiratory_rate": 2, "spo2": 1, "supplemental_o2": 0,
        "temperature": 0, "systolic_bp": 0, "heart_rate": 1, "consciousness": 0,
    }


def test_gcs():
    assert run("gcs", eye="spontaneous", verbal="oriented", motor="obeys").value == 15
    result = run("gcs", eye="none", verbal="none", motor="none")
    assert result.value == 3
    assert result.interpretation["risk"] == "Severe"


def test_child_pugh():
    spec = registry.get("child_pugh").describe()
    best = {i["id"]: i["options"][0]["value"] for i in spec["inputs"]}
    worst = {i["id"]: i["options"][-1]["value"] for i in spec["inputs"]}
    assert run("child_pugh", **best).interpretation["risk"] == "Class A"
    result = run("child_pugh", **worst)
    assert result.value == 15
    assert result.interpretation["risk"] == "Class C"


def test_timi_and_apgar():
    all_on = {i["id"]: True for i in registry.get("timi_ua_nstemi").describe()["inputs"]}
    assert run("timi_ua_nstemi", **all_on).value == 7
    spec = registry.get("apgar").describe()
    best = {i["id"]: i["options"][0]["value"] for i in spec["inputs"]}
    result = run("apgar", **best)
    assert result.value == 10
    assert result.interpretation["risk"] == "Reassuring"


def test_meld_na():
    result = run("meld_na", creatinine=1.2, bilirubin=2.5, inr=1.4, sodium=131, dialysis=False)
    assert result.value == 20
    assert result.interpretation["risk"] == "High"

    # Floors: every lab below its lower bound clamps to the minimum score of 6.
    result = run("meld_na", creatinine=0.8, bilirubin=0.5, inr=0.9, sodium=140, dialysis=False)
    assert result.value == 6

    # Dialysis forces creatinine to 4.
    result = run("meld_na", creatinine=0.8, bilirubin=1.0, inr=1.0, sodium=137, dialysis=True)
    assert result.value == 20


def test_cockcroft_gault():
    male = run("cockcroft_gault", age=60, weight=72, creatinine=1.0, sex_female=False)
    assert male.value == pytest.approx(80.0)
    female = run("cockcroft_gault", age=60, weight=72, creatinine=1.0, sex_female=True)
    assert female.value == pytest.approx(68.0)
    assert female.interpretation["risk"] == "Mildly reduced"


def test_fib4():
    result = run("fib4", age=60, ast=80, alt=64, platelets=100)
    assert result.value == pytest.approx(6.0)
    assert result.interpretation["risk"] == "High"


def test_demo_ml_models_flag_warnings():
    result = run("mcures", age=70, respiratory_rate=24, spo2=91, heart_rate=105, supplemental_o2=True)
    assert 0 < result.value < 1
    assert any("DEMO MODEL" in w for w in result.warnings)

    result = run("michigan_cdi", age=70, prior_antibiotics=True, ppi_use=True,
                 prior_hospitalization=True, prior_cdi=False, albumin=2.5)
    assert 0 < result.value < 1
    assert any("DEMO MODEL" in w for w in result.warnings)


def test_ecart_is_a_stub():
    with pytest.raises(InputError, match="proprietary"):
        run("ecart")


def test_every_runnable_spec_has_interpretation_and_disclaimer():
    for tool in registry.tools():
        spec = tool.describe()
        assert spec.get("disclaimer"), spec["id"]
        if spec["type"] != "stub":
            assert spec.get("interpretation"), spec["id"]
            assert spec.get("citation"), spec["id"]
