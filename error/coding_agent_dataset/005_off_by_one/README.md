# Find off-by-one sum bug

This is a tiny Coding Agent dataset case.

## Bug

sum_items uses range(len(items) - 1), so it skips the last item.

## Expected fix

Iterate over all items or return sum(items).

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
