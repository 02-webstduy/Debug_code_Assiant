# Find blank-line parser bug

This is a tiny Coding Agent dataset case.

## Bug

parse_numbers tries to convert blank lines to int.

## Expected fix

Strip each line and skip empty lines before int conversion.

## Useful files

- `er.py`: buggy source file
- `test_er.py`: failing pytest test
- `error.log`: simplified failure output
