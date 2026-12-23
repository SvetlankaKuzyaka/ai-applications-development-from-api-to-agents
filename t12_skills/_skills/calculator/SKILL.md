---
name: calculator
  # TODO:
  # Write a 2-3 sentence description of what this skill does and when the agent should use it.
  # Cover: what types of calculations it handles, what operations are supported,
  # and what user requests should trigger this skill (e.g. calculate, compute, evaluate, solve, etc.).
description: >
  Evaluates safe mathematical expressions containing arithmetic, powers, roots,
  rounding, logarithms, trigonometric functions, and mathematical constants.
  Use this skill whenever a user asks to calculate, compute, evaluate, or solve a numeric expression.
---

# Calculator Skill

<!--
TODO: Fill in this SKILL.md with instructions telling the AI agent how to use the calculator skill.
The script is already implemented at scripts/calculate.py — study it to understand what it does.

Your SKILL.md should include the following sections:

## Quick Start
Provide the shell command to run the script.
Hint: the script takes an expression as a command-line argument:
  python /skills/calculator/scripts/calculate.py "<expression>"

## Supported Operations
List all supported operations (read calculate.py to discover them):
Arithmetic, Power / exponentiation, Square, Floor division and modulo operators, Trigonometric functions, Mathematical constants, Grouping with parentheses

## Workflow
Step-by-step instructions for the agent
-->

## Quick Start

Run:

```shell
python /skills/calculator/scripts/calculate.py "<expression>"
```

Pass the complete expression as one quoted command-line argument.

## Supported Operations

- Arithmetic: `+`, `-`, `*`, and `/`
- Power / exponentiation: `^` or `**`
- Square roots and numeric helpers: `sqrt`, `abs`, `round`, `floor`, and `ceil`
- Floor division and modulo: `//` and `%`
- Logarithms: `log` and `log10`
- Trigonometric functions: `sin`, `cos`, and `tan` (angles are in radians)
- Mathematical constants: `pi` and `e`
- Grouping with parentheses

## Workflow

1. Extract the mathematical expression from the request without changing its meaning.
2. Run `scripts/calculate.py` with the expression in quotes.
3. Return the script's expression and result.
4. If the script reports an invalid, unknown, unsafe, or zero-division operation, explain that error and ask the user to correct the expression.