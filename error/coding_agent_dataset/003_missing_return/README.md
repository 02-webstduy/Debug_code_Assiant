# Find missing return value

This is a tiny Coding Agent dataset case.

## Bug

double computes result but does not return it, so Python returns None.

## Expected fix

Add return result at the end of the function.

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
