from datetime import date
import pytest
from digitization_field_checks.core import *

SCHEMA = {"batch_id": {"required": True, "min_confidence": 0.9},
          "yield_pct": {"required": True, "min": 0, "max": 100, "unit": "%",
                        "min_confidence": 0.8}}

def test_clean_fields_no_flags():
    fields = [Field("batch_id", "BR-1", 0.99, 1), Field("yield_pct", 91, 0.95, 2, "%")]
    assert check_fields(fields, SCHEMA) == []
def test_missing_required_flagged():
    assert any("batch_id" in f for f in check_fields([], SCHEMA))
def test_unreadable_flagged_not_filled():
    flags = check_fields([Field("batch_id", "BR-1", 0.99, 1),
                          Field("yield_pct", None, 0.2, 2, "%")], SCHEMA)
    assert any("do not fill in" in f for f in flags)
def test_yield_above_theoretical_flagged():
    flags = check_fields([Field("batch_id","BR-1",0.99,1),
                          Field("yield_pct",104,0.99,2,"%")], SCHEMA)
    assert any("above maximum" in f for f in flags)
def test_low_confidence_flagged():
    flags = check_fields([Field("batch_id","BR-1",0.5,1),
                          Field("yield_pct",91,0.99,2,"%")], SCHEMA)
    assert any("confidence" in f for f in flags)
def test_unit_mismatch_flagged():
    flags = check_fields([Field("batch_id","BR-1",0.99,1),
                          Field("yield_pct",91,0.99,2,"kg")], SCHEMA)
    assert any("unit" in f for f in flags)
def test_no_source_link_flagged():
    flags = check_fields([Field("batch_id","BR-1",0.99,None),
                          Field("yield_pct",91,0.99,2,"%")], SCHEMA)
    assert any("source link" in f for f in flags)
def test_date_before_batch_start_flagged():
    schema = {"start_date": {"required": True}}
    flags = check_fields([Field("start_date", date(2026,1,1), 0.99, 1)],
                         schema, batch_start=date(2026,2,1))
    assert any("before batch start" in f for f in flags)
def test_correction_keeps_superseded_and_initials():
    schema = {"charge_kg": {"required": True, "unit": "kg"}}
    ok = Field("charge_kg", 25, 0.99, 3, "kg", "correction",
               superseded_value=52, correction_initials="JD",
               correction_date="2026-12-01")
    assert check_fields([ok], schema) == []
def test_correction_missing_initials_flagged():
    schema = {"charge_kg": {"required": True, "unit": "kg"}}
    bad = Field("charge_kg", 25, 0.99, 3, "kg", "correction", superseded_value=52)
    assert any("initials" in f for f in check_fields([bad], schema))
def test_total_mismatch_flagged():
    schema = {"part_a_kg": {"unit":"kg"}, "part_b_kg": {"unit":"kg"},
              "total_kg": {"unit":"kg"}}
    fields = [Field("part_a_kg",10,0.99,1,"kg"), Field("part_b_kg",15,0.99,1,"kg"),
              Field("total_kg",26,0.99,1,"kg")]
    assert any("total_kg" in f for f in check_fields(fields, schema))

def _wf_at_review():
    wf = Workflow("BR-1")
    for s in ("extract","assemble","check","review"): wf.advance(s)
    return wf
def test_steps_must_be_in_order():
    with pytest.raises(ValueError): Workflow("BR-1").advance("check")
def test_delivery_blocked_with_flags():
    wf = _wf_at_review(); wf.add_flags(["yield_pct: x"])
    with pytest.raises(ValueError): wf.advance("deliver")
def test_delivery_after_resolution():
    wf = _wf_at_review(); wf.add_flags(["yield_pct: x"])
    wf.resolve("yield_pct", "correct", "rev", "source checked")
    wf.advance("deliver"); assert wf.delivered
def test_resolve_needs_reviewer_and_reason():
    wf = _wf_at_review(); wf.add_flags(["yield_pct: x"])
    with pytest.raises(ValueError): wf.resolve("yield_pct", "accept", "", "")
def test_resolve_unknown_flag_rejected():
    wf = _wf_at_review()
    with pytest.raises(ValueError): wf.resolve("nope", "accept", "rev", "r")

def test_score_counts_by_type_and_omissions():
    ref = {"a": (1, "printed"), "b": (2, "handwritten")}
    r = score_against_reference({"a": (1, "printed")}, ref)
    assert r["by_type"]["printed"] == {"correct": 1, "total": 1}
    assert r["omissions"] == ["b"]
def test_escaped_vs_flagged_error():
    ref = {"a": (1, "printed")}
    assert score_against_reference({"a": (9,"printed")}, ref)["escaped_errors"] == ["a"]
    assert score_against_reference({"a": (9,"printed")}, ref,
                                   flagged_names=("a",))["escaped_errors"] == []

def test_supplier_reliance_ok():
    assert supplier_coa_reliance(True, date(2026,6,1), date(2026,12,1), 365)[0]
def test_supplier_reliance_needs_identity_test():
    assert not supplier_coa_reliance(False, date(2026,6,1), date(2026,12,1), 365)[0]
def test_supplier_reliance_interval_expired():
    ok, blockers = supplier_coa_reliance(True, date(2024,1,1), date(2026,12,1), 365)
    assert not ok and any("interval" in b for b in blockers)
def test_supplier_reliance_never_validated():
    assert not supplier_coa_reliance(True, None, date(2026,12,1), 365)[0]
