# Frozen Harbor trial fixture

`task_f67c2bb6c2/` is a byte-for-byte snapshot of the regenerated Harbor
package for the Gate-7-passed `pallets/click` task. It is checked in so the
Docker-capable GitHub Actions runner can execute a real Harbor Oracle trial
without relying on runtime state.

- Package hash: `7d4be9e6d751540e914c4ef2e93ec37ff557d7d99b9d0005f21b9147de0950b6`
- Baseline commit: `6d5bac5c712195cbfa9666ba0ecbf0573cdea356`
- Evidence commit: `f67c2bb6c2f055c1c7a57cd46c3697fc26a7742e`
- Verification targets: `tests/test_utils/test_make_default_short_help.py::test_make_default_short_help`, `tests/test_utils/test_make_default_short_help.py`

This is a test fixture, not runtime state. Regenerate the package and update the
snapshot only when the task or verifier changes.
