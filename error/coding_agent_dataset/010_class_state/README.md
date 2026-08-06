# Find shared class-state bug

This is a tiny Coding Agent dataset case.

## Bug

Cart.items is a class variable, so all Cart instances share the same list.

## Expected fix

Create self.items = [] inside __init__ so each instance owns its list.

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
