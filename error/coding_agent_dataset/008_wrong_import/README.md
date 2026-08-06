# Find wrong exported function name

This is a tiny Coding Agent dataset case.

## Bug

er.py defines multipy instead of the expected multiply function.

## Expected fix

Rename multipy to multiply or add a multiply wrapper.

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
