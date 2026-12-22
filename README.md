# AI in Pharma - Digitization Field Checks Lab

By Aventure Cloud

## Recruiter summary

Executable five-step digitization workflow (extract, assemble, check, review, deliver), deterministic field checks, review gate, reference scoring, and supplier-certificate reliance checks on fictional NorthHarvest Biologics data. Offline, standard library only. 22 tests.

## Architecture

```mermaid
flowchart LR
  Extract --> Assemble[Assemble into schema + source links]
  Assemble --> Check[Deterministic checks + confidence routing]
  Check --> Review[Expert review beside source]
  Review -->|all flags resolved with reviewer + reason| Deliver
  Review -->|unresolved flags| Blocked[Delivery blocked]
```

## How it works

Core logic lives in `src/` as small dataclasses and pure functions. `demo.py` prints a worked fictional example; `eval_gate.py` checks real behaviour including reject and bypass cases and exits non-zero on failure. Knowledge notes are in `knowledge/`.

## Real run output

`python3 demo.py`:

```text
NorthHarvest Biologics (fictional) BR-0412 flags:
 - yield_pct: 104 above maximum 100
 - hold_time_h: required value missing/unreadable - route to review, do not fill in
 - start_date: date 2026-11-30 before batch start 2026-12-01
 - total_kg: parts sum 25 != total 26
delivery attempt: delivery blocked: 4 unresolved flag(s)
delivered: True | decisions recorded: 4
score vs reference: {'by_type': {'printed': {'correct': 1, 'total': 1}, 'handwritten': {'correct': 0, 'total': 2}, 'correction': {'correct': 1, 'total': 1}}, 'omissions': ['hold_time_h'], 'escaped_errors': []}
supplier CoA reliance: (True, [])
supplier CoA reliance, no identity test: (False, ['no specific identity test performed on this component'])
```

`python3 eval_gate.py`:

```text
PASS: impossible yield flagged by deterministic rule
PASS: unreadable required value flagged, never filled in (reject case)
PASS: low confidence routed to review
PASS: correction without superseded value flagged
PASS: delivery with unresolved flag blocked (bypass rejected)
PASS: anonymous review decision rejected (bypass rejected)
PASS: delivery after recorded review succeeds
PASS: skipping workflow steps rejected
PASS: escaped error counted when wrong value was not flagged
PASS: supplier reliance blocked without identity test
GATE: PASS
```

## How to run

```bash
python3 demo.py
python3 eval_gate.py
uv run --with pytest python -m pytest -q
```

## Honest limits

Fictional NorthHarvest Biologics data, offline, shown-not-run against any live plant system. This is a teaching model of the checks in the companion document, not a validated system and not legal or regulatory advice. Nothing is deployed.
