---
# TODO:
# Provide name as unit-converter;
# Provide description: Write when the agent should activate this skill. Cover: what unit categories it handles and what user actions trigger it.
# License is Apache-2.0
# Metadata: 
#    - Author is ai-powered-apps-development-expert
#    - version is 1.0
# And allowed tools is execute_code
name: unit-converter
description: >
  Converts values between units of length, weight, volume, area, speed, time,
  data, pressure, energy, and temperature. Use when a user asks to convert,
  translate, or compare measurements in different units.
license: Apache-2.0
metadata:
  author: ai-powered-apps-development-expert
  version: "1.0"
allowed-tools: execute_code
---

# Unit Converter

<!--
TODO: Fill in the workflow for the agent. The script is at scripts/convert.py.
See references/how-code-execution-works.md to understand how execute_code works.
See examples.md for invocation examples and supported units.

## Workflow

### Step 1: Load the script (first call, session_id = "")
Call execute_code with script_path, the conversion code, and session_id = "".
Save the returned session_id for reuse.

### Step 2: Write the conversion call
Pass as code: call convert_units(value, from_unit, to_unit) and print Category, Input, Result.

### Step 3: Return output
Return the printed output as-is.

### Step 4: Reuse session
On follow-up conversions skip Step 1 — pass only code + saved session_id.

### Step 5: Error handling
Unknown unit / incompatible categories: report the error and list supported units from examples.md.
Invalid number: ask to clarify. Expired session: silently restart from Step 1.
-->

## Workflow

### Step 1: Load the script

On the first conversion, call `execute_code` with:

- `script_path`: `/unit-converter/scripts/convert.py`
- `code`: the conversion call described in Step 2
- `session_id`: `""`

Save the returned `session_id` for later conversions. Read `references/how-code-execution-works.md` if details about the interpreter response are needed.

### Step 2: Write the conversion call

Call `convert_units(value, from_unit, to_unit)` and print exactly:

```python
result, category = convert_units(value, from_unit, to_unit)
print(f"Category: {category}")
print(f"Input: {fmt(value)} {from_unit}")
print(f"Result: {fmt(result)} {to_unit}")
```

Run one call for each requested target unit. Read `examples.md` for invocation examples and supported unit names.

### Step 3: Return output

Return the printed `Category`, `Input`, and `Result` output as-is.

### Step 4: Reuse session

For follow-up conversions, omit `script_path` and send only the new `code` and the saved `session_id`.

### Step 5: Handle errors

- For an unknown unit or incompatible categories, report the error and list relevant supported units from `examples.md`.
- For an invalid number, ask the user to clarify it.
- If the session expired, silently repeat Step 1 and continue.