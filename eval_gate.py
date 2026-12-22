import os, sys
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from digitization_field_checks.core import *

checks = []
def check(name, cond):
    checks.append(cond); print(("PASS" if cond else "FAIL") + ": " + name)

schema = {"yield_pct": {"required": True, "max": 100, "unit": "%", "min_confidence": 0.8}}
check("impossible yield flagged by deterministic rule",
      any("above maximum" in f for f in check_fields(
          [Field("yield_pct", 104, 0.99, 1, "%")], schema)))
check("unreadable required value flagged, never filled in (reject case)",
      any("do not fill in" in f for f in check_fields(
          [Field("yield_pct", None, 0.3, 1, "%")], schema)))
check("low confidence routed to review",
      any("confidence" in f for f in check_fields(
          [Field("yield_pct", 91, 0.5, 1, "%")], schema)))
check("correction without superseded value flagged",
      any("superseded" in f for f in check_fields(
          [Field("yield_pct", 91, 0.99, 1, "%", "correction",
                 correction_initials="JD", correction_date="2026-12-01")], schema)))

wf = Workflow("BR-9")
for s in ("extract", "assemble", "check", "review"): wf.advance(s)
wf.add_flags(["yield_pct: above maximum"])
try:
    wf.advance("deliver"); blocked = False
except ValueError:
    blocked = True
check("delivery with unresolved flag blocked (bypass rejected)", blocked)
try:
    wf.resolve("yield_pct", "accept", "", ""); anon = False
except ValueError:
    anon = True
check("anonymous review decision rejected (bypass rejected)", anon)
wf.resolve("yield_pct", "correct", "reviewer-am", "source page shows 91")
wf.advance("deliver")
check("delivery after recorded review succeeds", wf.delivered)
try:
    Workflow("BR-10").advance("deliver"); skipped = False
except ValueError:
    skipped = True
check("skipping workflow steps rejected", skipped)
check("escaped error counted when wrong value was not flagged",
      score_against_reference({"a": (2, "printed")}, {"a": (1, "printed")})
      ["escaped_errors"] == ["a"])
check("supplier reliance blocked without identity test",
      supplier_coa_reliance(False, date(2026,1,1), date(2026,6,1), 365)[0] is False)
print("GATE:", "PASS" if all(checks) else "FAIL")
sys.exit(0 if all(checks) else 1)
