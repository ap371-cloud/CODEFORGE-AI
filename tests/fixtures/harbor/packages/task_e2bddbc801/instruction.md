Repository workspace: /workspace/repo

The repository is checked out at the exact baseline commit recorded in task.toml metadata. Make the requested production-code change only. Do not modify tests or task infrastructure.

# Deprecate a parameter name that is not a Python identifier

Work in the repository at baseline `6d5bac5c712195cbfa9666ba0ecbf0573cdea356`.

Click 9.0 refuses such a name; warn a release ahead so the break can diffuse. Prepares the ground for #3827, as promised in pull/3827#issuecomment-5583963038.

## Files expected to change

- `src/click/core.py`

## Requirements

- Implement the requested change: Deprecate a parameter name that is not a Python identifier.
- Add `_outside_click_stacklevel`, `_check_name_is_identifier` and `_check_name_is_normalized` to `_echo_aborted` in `src/click/core.py`.
- Preserve unrelated public behaviour and keep the diff limited to the production files listed above.
- Do not modify test files; they describe the expected behaviour and are read-only.

## Acceptance

- `tests/test_arguments.py::test_argument_names` passes.
- `tests/test_arguments.py::test_argument_normalizes_an_identifier_decl` passes.
- `tests/test_arguments.py::test_parameter_name_is_an_identifier_or_deprecated` passes.
- `tests/test_arguments.py::test_argument_requires_its_one_declaration` passes.
- `tests/test_arguments.py::test_argument_name_check_applies_when_not_exposed` passes.
- `tests/test_arguments.py::test_argument_metavar_renders_what_a_declaration_may_not` passes.
- `tests/test_arguments.py::test_parameter_name_unicode_case_transform` passes.
- `tests/test_arguments.py::test_option_explicit_name_keeps_its_case` passes.
- `tests/test_arguments.py::test_parameter_name_keeps_every_dash_past_the_prefix` passes.
- `tests/test_arguments.py::test_parameter_name_not_an_identifier_is_deprecated` passes.
- `tests/test_arguments.py::test_parameter_name_identifier_check_follows_the_unicode_table` passes.
- `tests/test_arguments.py::test_parameter_name_is_not_nfkc_normalized` passes.
- `tests/test_arguments.py::test_argument_name_keeps_its_normalization_form` passes.
- `tests/test_arguments.py::test_argument_name_case_transform_can_collide` passes.
- `tests/test_arguments.py::test_argument_name_can_collide_with_an_option` passes.
- `tests/test_arguments.py::test_argument_has_no_auto_envvar` passes.
- `tests/test_arguments.py::test_argument_explicit_envvar_case_sensitivity` passes.
- `tests/test_deprecations.py::test_non_identifier_name_deprecated` passes.
- `tests/test_deprecations.py::test_identifier_name_not_deprecated` passes.
- `tests/test_deprecations.py::test_non_identifier_option_name_still_raises` passes.
- `tests/test_deprecations.py::test_unnormalized_explicit_name_deprecated` passes.
- `tests/test_deprecations.py::test_normalized_explicit_name_not_deprecated` passes.
- `tests/test_deprecations.py::test_unnormalized_name_on_a_refused_option_is_silent` passes.
- `tests/test_options.py::test_auto_envvar_uses_the_transformed_name` passes.
- `tests/test_options.py::test_auto_envvar_ignores_decl_case` passes.
- `tests/test_options.py::test_auto_envvar_prefix_is_upper_cased` passes.
- `tests/test_options.py::test_auto_envvar_flattens_name_case` passes.
- `tests/test_options.py::test_auto_envvar_upper_can_change_length` passes.
- `tests/test_options.py::test_explicit_envvar_case_sensitivity` passes.
- `tests/test_options.py::test_explicit_envvar_list_keeps_each_spelling` passes.
- `tests/test_options.py::test_option_name_case_transform_can_collide` passes.
- `tests/test_options.py::test_option_name_case_variants_share_one_parameter` passes.
- `tests/test_options.py::test_option_name_keeps_its_normalization_form` passes.
- `tests/test_options.py::test_option_name_must_be_an_identifier` passes.
- `tests/test_options.py::test_option_prompt_still_guards_against_a_nameless_option` passes.
- `tests/test_options.py::test_option_name_check_applies_when_not_exposed` passes.
- `tests/test_options.py::test_option_explicit_name_carries_a_refused_declaration` passes.
- `tests/test_options.py::test_option_name_may_be_a_python_keyword` passes.
- The existing test suite passes with no regressions.
- No test file is modified by the solution.

## Constraints

- Only production code may be modified.
- Do not add runtime dependencies.
- Follow the repository's existing Python and type-annotation conventions.
