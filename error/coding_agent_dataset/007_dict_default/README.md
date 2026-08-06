# Find missing dictionary default

This is a tiny Coding Agent dataset case.

## Bug

get_score uses scores[name], which raises KeyError for missing names.

## Expected fix

Use scores.get(name, 0).

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
