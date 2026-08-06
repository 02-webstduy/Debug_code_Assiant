# Find string normalization bug

This is a tiny Coding Agent dataset case.

## Bug

normalize_name lowercases the string but keeps leading and trailing whitespace.

## Expected fix

Return name.strip().lower().

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
