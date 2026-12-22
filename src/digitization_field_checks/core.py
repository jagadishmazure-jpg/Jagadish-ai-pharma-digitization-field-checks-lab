"""Digitization workflow checks for fictional NorthHarvest Biologics records.

Five steps: extract, assemble, check, review, deliver. Offline teaching
model; not legal advice and not a validated system.
"""
from dataclasses import dataclass, field
from datetime import date

STEPS = ("extract", "assemble", "check", "review", "deliver")

@dataclass
class Field:
    name: str
    value: object = None          # None means unreadable / not extracted
    confidence: float = 1.0
    source_page: int | None = None
    unit: str = ""
    field_type: str = "printed"   # printed | handwritten | correction | table | signature | note
    superseded_value: object = None   # for corrections
    correction_initials: str = ""
    correction_date: str = ""

def check_fields(fields, schema, batch_start=None):
    """Deterministic checks + confidence routing. Returns list of flags.

    schema: name -> dict(required=bool, min=, max=, unit=, min_confidence=)
    An unreadable value is flagged with its source, never silently filled in.
    """
    flags = []
    by_name = {f.name: f for f in fields}
    for name, rule in schema.items():
        f = by_name.get(name)
        if f is None or f.value is None or f.value == "":
            if rule.get("required"):
                flags.append(f"{name}: required value missing/unreadable - route to review, do not fill in")
            continue
        if f.source_page is None:
            flags.append(f"{name}: no source link (page) - reviewer cannot trace it")
        if f.confidence < rule.get("min_confidence", 0.0):
            flags.append(f"{name}: confidence {f.confidence:.2f} below "
                         f"{rule['min_confidence']:.2f} - route to review")
        if rule.get("unit") and f.unit != rule["unit"]:
            flags.append(f"{name}: unit '{f.unit}' != expected '{rule['unit']}'")
        if isinstance(f.value, (int, float)):
            if "max" in rule and f.value > rule["max"]:
                flags.append(f"{name}: {f.value} above maximum {rule['max']}")
            if "min" in rule and f.value < rule["min"]:
                flags.append(f"{name}: {f.value} below minimum {rule['min']}")
        if batch_start and isinstance(f.value, date) and f.value < batch_start:
            flags.append(f"{name}: date {f.value} before batch start {batch_start}")
        if f.field_type == "correction":
            if f.superseded_value is None:
                flags.append(f"{name}: correction lost its superseded (struck) value")
            if not f.correction_initials or not f.correction_date:
                flags.append(f"{name}: correction missing initials/date")
    # totals that must add up
    total = by_name.get("total_kg")
    parts = [by_name[n].value for n in ("part_a_kg", "part_b_kg")
             if n in by_name and isinstance(by_name[n].value, (int, float))]
    if total is not None and isinstance(total.value, (int, float)) and len(parts) == 2:
        if abs(sum(parts) - total.value) > 0.01:
            flags.append(f"total_kg: parts sum {sum(parts)} != total {total.value}")
    return flags

class Workflow:
    """State machine: steps in order; delivery blocked while flags unresolved."""
    def __init__(self, record_id):
        self.record_id = record_id
        self.step_index = -1
        self.flags = []
        self.decisions = []       # (field, decision, reviewer, reason)
        self.delivered = False
    @property
    def step(self):
        return STEPS[self.step_index] if self.step_index >= 0 else "not_started"
    def advance(self, to_step):
        expected = STEPS[self.step_index + 1] if self.step_index + 1 < len(STEPS) else None
        if to_step != expected:
            raise ValueError(f"cannot move {self.step} -> {to_step}; next is {expected}")
        if to_step == "deliver" and self.flags:
            raise ValueError(f"delivery blocked: {len(self.flags)} unresolved flag(s)")
        self.step_index += 1
        if to_step == "deliver":
            self.delivered = True
    def add_flags(self, flags):
        self.flags.extend(flags)
    def resolve(self, flag_prefix, decision, reviewer, reason):
        if decision not in ("accept", "correct", "reject"):
            raise ValueError(f"unknown decision {decision}")
        if not reviewer or not reason:
            raise ValueError("review decision needs reviewer identity and reason")
        matched = [f for f in self.flags if f.startswith(flag_prefix)]
        if not matched:
            raise ValueError(f"no flag starting with {flag_prefix!r}")
        self.flags = [f for f in self.flags if not f.startswith(flag_prefix)]
        self.decisions.append((flag_prefix, decision, reviewer, reason))

def score_against_reference(extracted, reference, flagged_names=()):
    """Field accuracy by type, omissions, and errors that escaped review.

    extracted/reference: name -> (value, field_type)
    """
    by_type = {}
    omissions, escaped = [], []
    for name, (ref_value, ftype) in reference.items():
        got = extracted.get(name, (None, ftype))[0]
        bucket = by_type.setdefault(ftype, {"correct": 0, "total": 0})
        bucket["total"] += 1
        if got is None or got == "":
            omissions.append(name)
        elif str(got) == str(ref_value):
            bucket["correct"] += 1
        elif name not in flagged_names:
            escaped.append(name)   # wrong AND not flagged: the dangerous kind
    return {"by_type": by_type, "omissions": omissions, "escaped_errors": escaped}

def supplier_coa_reliance(identity_test_done, reliability_validated_on,
                          today, interval_days):
    """Teaching model: relying on a supplier report needs at least one
    specific identity test per component plus reliability established by
    validation at appropriate intervals. Extraction alone proves neither."""
    blockers = []
    if not identity_test_done:
        blockers.append("no specific identity test performed on this component")
    if reliability_validated_on is None:
        blockers.append("supplier reliability never validated")
    elif (today - reliability_validated_on).days > interval_days:
        blockers.append("supplier reliability validation is past its interval")
    return (not blockers), blockers
