# Find empty average crash

This is a tiny Coding Agent dataset case.

## Bug

average([]) divides by len(numbers), which is zero for an empty list.

## Expected fix

Return 0 for an empty list before dividing.

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
