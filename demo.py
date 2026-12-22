import os, sys
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from digitization_field_checks.core import *

schema = {
  "batch_id":  {"required": True, "min_confidence": 0.90},
  "yield_pct": {"required": True, "min": 0, "max": 100, "unit": "%", "min_confidence": 0.80},
  "hold_time_h": {"required": True, "min": 0, "max": 72, "unit": "h", "min_confidence": 0.80},
  "charge_kg": {"required": True, "unit": "kg", "min_confidence": 0.80},
  "part_a_kg": {"unit": "kg"}, "part_b_kg": {"unit": "kg"}, "total_kg": {"unit": "kg"},
  "start_date": {"required": True},
}
fields = [
  Field("batch_id", "BR-0412", 0.99, page := 1),
  Field("yield_pct", 104, 0.97, 30, "%", "handwritten"),
  Field("hold_time_h", None, 0.41, 12, "h", "handwritten"),
  Field("charge_kg", 25, 0.95, 8, "kg", "correction",
        superseded_value=52, correction_initials="JD", correction_date="2026-12-01"),
  Field("part_a_kg", 10, 0.99, 9, "kg"), Field("part_b_kg", 15, 0.99, 9, "kg"),
  Field("total_kg", 26, 0.99, 9, "kg"),
  Field("start_date", date(2026, 11, 30), 0.99, 1),
]
flags = check_fields(fields, schema, batch_start=date(2026, 12, 1))
print("NorthHarvest Biologics (fictional) BR-0412 flags:")
for f in flags: print(" -", f)

wf = Workflow("BR-0412")
for s in ("extract", "assemble", "check", "review"):
    wf.advance(s)
wf.add_flags(flags)
try:
    wf.advance("deliver")
except ValueError as e:
    print("delivery attempt:", e)
for prefix in ("yield_pct", "hold_time_h", "total_kg", "start_date"):
    wf.resolve(prefix, "correct", "reviewer-am", "checked against source page")
wf.advance("deliver")
print("delivered:", wf.delivered, "| decisions recorded:", len(wf.decisions))

ref = {"batch_id": ("BR-0412", "printed"), "yield_pct": (91, "handwritten"),
       "hold_time_h": (4.5, "handwritten"), "charge_kg": (25, "correction")}
got = {"batch_id": ("BR-0412", "printed"), "yield_pct": (104, "handwritten"),
       "charge_kg": (25, "correction")}
print("score vs reference:", score_against_reference(got, ref, flagged_names=("yield_pct",)))
print("supplier CoA reliance:", supplier_coa_reliance(
    True, date(2026, 6, 1), date(2026, 12, 22), interval_days=365))
print("supplier CoA reliance, no identity test:", supplier_coa_reliance(
    False, date(2026, 6, 1), date(2026, 12, 22), interval_days=365))
