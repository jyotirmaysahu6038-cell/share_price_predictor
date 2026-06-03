# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the App

```bash
pip install flask
python app.py
```

App runs at `http://127.0.0.1:5000` in debug mode by default.

## Architecture

Single-route Flask app with no database or auth:

- `app.py` — one route (`/`, GET + POST). On POST, reads `num1`, `num2`, and `operator` from the form, performs the calculation, and passes `result` or `error` to the template.
- `templates/index.html` — self-contained Jinja2 template with inline CSS and JS. Operator selection is handled client-side (JS sets a hidden `<input name="operator">`); form submission and result rendering are server-side.

The result prettification logic (`int(result) if result == int(result) else result`) strips unnecessary `.0` from whole-number results before passing to the template.

## Key Behaviors

- Division by zero returns an `error` string, not an exception.
- Input is capped at 10 characters client-side via `oninput` on the number fields.
- The `=` button is a `type="submit"` inside the operator grid; `checkOp()` guards against submission with no operator selected.
- Form values are re-populated on POST via `request.form.get(...)` in the template so inputs persist after calculation.
