# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install flask yfinance pandas scikit-learn rapidfuzz

# Run the development server
python app.py
```

The app runs at `http://127.0.0.1:5000` with Flask's debug mode enabled.

## Architecture

This is a single-file Flask app (`app.py`) with one Jinja2 template (`templates/index.html`).

**Request flow (POST `/`):**
1. User submits a stock name (possibly misspelled), exchange (NSE/BSE), and a target month/year.
2. `search_stock()` resolves the fuzzy name to a Yahoo Finance ticker using `yf.Search`. It generates query variants (`_candidate_queries`), collects exchange-matching results (`_collect_candidates`), then scores each candidate with `rapidfuzz` (`_best_match`) to pick the closest match.
3. `fetch_current_price()` pulls live price from `yf.Ticker(ticker).info`.
4. `fetch_predicted_price()` downloads 4 years of daily close history, fits a `LinearRegression` model on `days-since-origin → Close`, then predicts the price at the first day of the target month.
5. The `result` dict (symbol, company, match_score, current/predicted prices, direction) is passed to `index.html` for rendering.

**Exchange suffixes:** NSE → `.NS`, BSE → `.BO` (appended/stripped throughout the search pipeline).

**Match score** (0–100) is surfaced in the UI with colour-coded badges: ≥70 green, ≥40 yellow, <40 red — useful for flagging low-confidence fuzzy matches.

The template keeps all state in-form (via `request.form`) so the fields repopulate correctly after a POST.

## UI Theme

All colours live in the `<style>` block of `templates/index.html` — there is no external CSS file.

| Element | Colour |
|---|---|
| Page background | `#2e1a2e` (deep pink) |
| Card background | `#3e1630` (dark pink) |
| Input / unselected exchange button | `#6b2050` (mid pink) |
| Selected exchange (NSE/BSE) | `#e6c200` (yellow) with dark text |
| Submit button | `#ff69b4` (hot pink) |
| Current price card | `#6b2050` |
| Predicted price card | `#1a3d2b` (green) |
| Meta row background | `#4a0f35` |
