# History-grounded discovery

Discovery does not invent task ideas from filenames. Each candidate is a real commit from the pinned repository history that changed production code and the tests covering it. The commit's parent becomes the baseline for the eventual task.

## What makes a candidate

A commit is accepted only when all of these hold:

1. It is reachable from the pinned baseline commit.
2. It changes at least one production `.py` file under the analyzed primary source directory (`src/click` for click).
3. It changes at least one test file (`test_*.py` or `conftest.py` under a detected test directory).
4. At least one changed test file defines a real test function at that commit.
5. The changed source files exist in the parent commit, so a task can start from working code instead of a missing file.
6. Production churn is between 2 and 400 changed lines, with at least one addition.
7. The subject is not a release, merge, docs, lint, typing, or mechanical-cleanup commit.

The scan walks up to 600 commits and keeps up to 100 valid commits before de-duplication, so `limit` does not distort duplicate handling.

## Duplicate handling

Fingerprint = normalized commit subject + sorted changed source paths. When two commits share a fingerprint, the **older** one wins. Older commits are more likely to have a consistent parent baseline: a later duplicate often sits on top of other unfinished edits. The newer duplicate increments `stats.duplicates` and is not returned.

## Checks recorded per candidate

| Check | Meaning |
| --- | --- |
| `ancestor_of_baseline` | the commit appears in `git log <pinned>` |
| `source_present_at_parent` | every changed source file exists in the parent tree |
| `tests_present_at_commit` | every changed test file exists at the evidence commit |
| `test_functions_present` | at least one changed test file contains `def test_...` |

These are structural checks. They do not prove the tests fail on the parent or pass after the reference change. That is the job of the execution validation phase, and no candidate is labelled validated before then.

## Category and difficulty

Category comes from deterministic keyword rules on the commit subject, falling back to `behaviour change`. Difficulty is derived from production churn and file count:

- easy: ≤20 changed lines and ≤2 source files
- medium: ≤100 lines and ≤4 files
- hard: everything else

These are triage labels, not measured effort.

## Real run on click

Baseline `08b803cf32ceb2ae6a772c62d5da42757a897d44`, `limit=25`:

- 529 commits scanned
- 25 accepted
- 1 duplicate removed
- skipped: 309 without a production change, 89 without a test change, 16 too large or deletion-only, 12 excluded subjects, 3 too small

Example candidate: `cand_34e513b402` — "Drop `Sentinel.__copy__` and `__deepcopy__`, test its `object()` values" — source `src/click/_utils.py`, test `tests/test_utils/test_sentinel.py`, base commit `884772088134d701385458a99bb6da0a5bb80d42`.

## Known limits

- Commit messages are written for maintainers, not learners. Generation must rewrite them into a self-contained instruction.
- A later commit may have changed the same code again. The recorded base and evidence commits stay exact, but candidate freshness is not guaranteed beyond the baseline pin.
- Structural checks cannot detect a commit whose tests are flaky or already passing on the parent. Execution validation must reject those.
- Discovery is intentionally capped. A larger catalog or scan window needs a job queue, not a longer synchronous request.
