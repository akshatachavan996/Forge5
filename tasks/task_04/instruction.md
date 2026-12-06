# F004 — JSON Value Difference Generator

## Objective

Recursively compare JSON objects and produce add, remove and replace descriptions. Arrays are atomic values.

## Repository

JsonCpp at the fixed base commit:

`93acc7b155048f1a66c43235cc205519f1e7a6ea`

## Requirements

- Implement the public API described by the feature's header and this instruction.
- Keep the implementation compatible with the repository's C++11 requirement.
- Preserve existing JsonCpp functionality.
- Do not modify existing regression tests to hide failures.
- Add appropriate error handling and boundary tests.
- Ensure the original JsonCpp test suite continues to pass.

## Validation

The feature test target is `jsoncpp_diff_test`.

The original regression tests are listed in `tests/pass_to_pass.json`.
The new feature test is listed in `tests/fail_to_pass.json`.

A successful reference solution must pass both groups.

## Scope note

The exact feature contract and initial limitations are represented by the
reference implementation and feature test. Review both before extending it.
