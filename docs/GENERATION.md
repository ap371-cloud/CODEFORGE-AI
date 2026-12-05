# Task generation

Generation turns an accepted discovery candidate into a structured task. It is deterministic: the same candidate, baseline, and evidence commit always produce the same requirements and acceptance criteria. Nothing is reworded by a language model, and nothing is called validated here.

## Inputs

- Candidate record from `state/pipeline.json` (`evidence_commit`, `base_commit`, source/test files, subject, summary).
- Pinned repository checkout used only for read-only git commands.
- Repository analysis for the test command and source layout.

The evidence commit stays internal to the task record. It is not written into the instruction, because the instruction is what an agent sees and the commit is still reachable in the repository history.

## What is derived

| Task field | Source |
| --- | --- |
| `requirements` | Candidate title/summary, `git diff` hunk contexts, and added/removed/changed `def`/`class` names between `base_commit` and `evidence_commit` |
| `acceptance_criteria` | Added and modified behavioral test functions from the evidence diff, with class qualification, changed test files, a baseline-discrimination criterion, and the regression rule |
| `constraints` | Fixed policy: production code only, no new runtime dependencies, repository conventions |
| `changed_files` | Source files from the candidate evidence |
| `test_files` | Test files from the candidate evidence |
| `instruction` | Deterministic template over the fields above plus the real baseline SHA |
| `technical_context` | Repository name, baseline, test command, category, difficulty, in-scope files |

Example requirement line from the real click run:

```
Remove `__copy__` and `__deepcopy__` from `Sentinel` in `src/click/_utils.py`.
```

Example acceptance lines:

```
`tests/test_utils/test_sentinel.py::test_sentinel_value_is_a_bare_object` passes on the completed change.
Every changed feature/negative test fails on the unfixed baseline before the production change.
```

## Task status

Every generated task starts as `generated`. The status becomes `validated` only after the validation engine executes the eight gates with recorded commands and exit codes. Generation alone never sets `validated`.

## Quality assessment

`quality.py` scores every task from the real git diff and the extracted test plan, not from title or description text alone. It records:

- `quality_score`, `evidence_completeness`, `specificity_score`, and `diversity_score`;
- the actual `changed_symbols` and linked `feature_tests` / `negative_tests`;
- duplicate detection against earlier tasks in the same repository;
- explicit `rejection_reasons` when no source or symbol evidence exists, requirements name no changed symbol, or a changed feature test already passes on the unfixed baseline.

`python -m codeforge.main quality [task_id ...]` refreshes these fields without deleting execution, reference, or report evidence. A quality rejection is advisory; the eight validation gates remain authoritative.

The existing 25 tasks were generated before the changed-test acceptance hardening. Their stored acceptance criteria are evidence, not a claim that the current extractor produced them; regenerate a candidate to obtain modified-test and class-qualified criteria from the current code. Backfill on the current state (2026-12-05): 9 `strong`, 12 `weak`, 4 `rejected`, including baseline-passing feature tests and one near-duplicate pair.

## API and CLI

`POST /api/tasks/generate` body:

```json
{ "repository_id": "click", "candidate_ids": ["cand_34e513b402"] }
```

- `candidate_ids` must be a non-empty list of known candidate ids.
- Re-running generation for the same candidate replaces that task and clears its validation/test records, so regeneration cannot leave stale evidence.
- `404 candidate_not_found` lists unknown ids; `409 repository_not_ready` means the repository is not analyzed; `409 no_candidates` means discovery has not produced candidates.

CLI:

```
python -m codeforge.main generate click --candidate cand_34e513b402
python -m codeforge.main generate click --limit 5
```

## Real run on 2026-12-03

- Candidates available: 25.
- Tasks generated: 25, all status `generated`.
- Tasks with at least one named test in acceptance criteria: 23.
- Tasks whose source hunk has no changed definition and falls back to "Update the behaviour of ...": 15 (still grounded in the real hunk context).
- No task instruction contains the evidence commit SHA.
- Execution evidence is recorded separately from generation: 3 tasks have been exercised (10/10 reference rows passed; 7 baseline rows captured), and 25/25 Harbor packages were generated and linted with 0 findings. The frozen `task_f67c2bb6c2` package completed a CI Docker Oracle trial with reward `1.0`, so that task is fully validated; the other 24 have no trial evidence.

## Limits

- Requirements cannot invent behaviour that the diff does not show. When a change is only inside a function body, the requirement names the owning class or function instead of guessing the new semantics.
- Tests are referenced by qualified file/class/function target, not copied into the task. The reference-solution stage extracts the executable plan.
- No validation, reward, or Harbor result is produced by generation.
