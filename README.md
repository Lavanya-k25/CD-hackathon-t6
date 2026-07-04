# ParseGen - Interactive Parse Tree Generator

ParseGen is a Tkinter-based compiler design mini project for the complete LL(1) parsing pipeline:

1. Remove direct and indirect left recursion.
2. Apply left factoring.
3. Compute FIRST and FOLLOW sets.
4. Build the LL(1) parsing table and report conflicts.
5. Animate stack/input parsing steps.
6. Draw and export the parse tree as SVG.
7. Export the parsing table as a formatted `.xlsx` spreadsheet.

## Run

```powershell
python run.py
```

If `python` is not configured on Windows, install Python 3.10+ or run with your Python launcher:

```powershell
py run.py
```

The app opens with empty input and output areas. Enter a grammar and test string, then click `Analyze` to generate the transformations, FIRST/FOLLOW sets, parse table, parsing steps, and parse tree.

## Grammar Format

Write one production per line. Put spaces between symbols.

```text
E -> E + T | T
T -> T * F | F
F -> ( E ) | id
```

Supported epsilon names: `epsilon`, `eps`, `lambda`, `null`, `#`, and the epsilon symbol.

Example with epsilon:

```text
S -> A b
A -> a A | epsilon
```

The first production's left-hand side is treated as the start symbol. The input string should also be space-separated, for example:

```text
id + id * id
```

## Buttons

- `Analyze`: runs the full pipeline for the grammar and input currently on screen.
- `Load Sample`: loads the next built-in sample grammar and input string. Click `Analyze` after loading to generate results.
- `Export XLSX`: saves the LL(1) parsing table.
- `Export SVG`: saves the parse tree.
- `Start`: selects the first predictive parsing step.
- `Next`: advances one parsing step.
- `End`: jumps to the final parsing step.
- `Auto Play`: plays the parsing steps automatically.
- `Stop`: stops automatic playback.

## Project Mapping

Unit II parsing topics covered:

- CFG input and derivation-oriented parsing
- LL(1) grammar preparation
- Ambiguity/conflict indication through parse-table conflicts
- Direct and indirect left recursion elimination
- Left factoring
- FIRST and FOLLOW set computation
- LL(1) parsing table construction
- Stack-based predictive parsing animation
- Visual parse tree generation

## Notes

This project intentionally uses only Python's standard library so it can run in most lab environments without installing packages.
