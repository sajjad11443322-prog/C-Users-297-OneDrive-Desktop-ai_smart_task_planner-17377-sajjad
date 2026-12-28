# Changelog

## 1.0.0

Initial release.

* Plain-English quick-add (`#tags`, `!priority`, `~estimate`, natural due dates, `after:` dependencies).
* Transparent five-part priority score with `planner explain`.
* Greedy scheduler honouring working windows, work days, breaks, dependencies, buffers,
  deadlines and a planning horizon, with late and unscheduled reporting.
* `breakdown` command with offline rules and an optional Claude back end (auto fallback).
* Exports: text, Markdown, JSON, iCalendar.
* Atomic JSON storage, validated configuration, friendly errors.
* 120 unit tests; documentation in `docs/`.

## 2026-12-22 — Competition UI refresh
- Rebuilt the visual system with a consistent indigo/lavender palette, accessible contrast, refined typography, spacing, and responsive layouts.
- Refreshed the navigation, user identity, authentication screens, task form, dashboard statistics, task board, filters, and attention panels.
- Clarified that priority suggestions are explainable planning guidance based on selected priority, importance, deadline urgency, and estimated effort.
- Preserved the existing Flask routes, SQLite data model, and task-management behavior.
- Verification: `python -m pytest -q` — 120 passed, 7 skipped, 52 subtests passed.
