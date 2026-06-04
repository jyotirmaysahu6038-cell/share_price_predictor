import os
from flask import Flask, render_template, request
import yfinance as yf
import pandas as pd
from sklearn.linear_model import LinearRegression
from datetime import datetime, timedelta
from rapidfuzz import fuzz

app = Flask(__name__)


def _candidate_queries(raw):
    """Generate query variants to widen the Yahoo Finance search net."""
    raw = raw.strip()
    variants = {raw}
    words = raw.split()
    if len(words) > 1:
        variants.add(words[0])          # first word only
        variants.add(" ".join(words[:2]))
    if len(raw) > 4:
        variants.add(raw[:max(4, len(raw) - 1)])  # drop last char (common typo)
    return list(variants)


def _collect_candidates(query, suffix):
    """Run yf.Search for each variant and collect exchange-matching quotes."""
    seen, candidates = set(), []
    for q in _candidate_queries(query):
        try:
            quotes = yf.Search(q, max_results=15, news_count=0).quotes
            for qt in quotes:
                sym = qt.get("symbol", "")
                if sym.endswith(suffix) and sym not in seen:
                    seen.add(sym)
                    candidates.append(qt)
        except Exception:
            continue
    return candidates


def _best_match(candidates, query, suffix):
    """Pick the candidate whose name/symbol is closest to the user's query."""
    query_up = query.upper()
    best, best_score = None, -1
    for c in candidates:
        sym   = c.get("symbol", "").replace(suffix, "")
        name  = (c.get("longname") or c.get("shortname") or "").upper()
        score = max(
            fuzz.ratio(query_up, sym),
            fuzz.token_set_ratio(query_up, name),
            fuzz.partial_ratio(query_up, name),
        )
        if score > best_score:
            best_score, best = score, c
    return best, best_score


def search_stock(query, exchange):
    """Return the best-matching stock for the (possibly misspelled) query."""
    suffix = ".NS" if exchange == "NSE" else ".BO"
    candidates = _collect_candidates(query, suffix)

    if not candidates:
        sym = query.strip().upper()
        return {"symbol": sym, "ticker": sym + suffix, "company": None, "score": 0}

    best, score = _best_match(candidates, query, suffix)
    sym = best["symbol"].replace(suffix, "")
    return {
        "symbol": sym,
        "ticker": best["symbol"],
        "company": best.get("longname") or best.get("shortname") or sym,
        "score": score,
    }


def fetch_current_price(ticker):
    info = yf.Ticker(ticker).info
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    return round(float(price), 2) if price else None


def fetch_predicted_price(ticker, target_date):
    start = (datetime.now() - timedelta(days=4 * 365)).strftime("%Y-%m-%d")
    end   = datetime.now().strftime("%Y-%m-%d")

    hist = yf.Ticker(ticker).history(start=start, end=end)
    if hist.empty or len(hist) < 30:
        return None

    hist = hist.reset_index()
    hist["Date"] = pd.to_datetime(hist["Date"]).dt.tz_localize(None)
    origin = hist["Date"].min()
    hist["days"] = (hist["Date"] - origin).dt.days

    model = LinearRegression()
    model.fit(hist["days"].values.reshape(-1, 1), hist["Close"].values)

    predicted = model.predict([[(target_date - origin).days]])[0]
    return round(float(predicted), 2)


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error  = None

    if request.method == "POST":
        raw_input  = request.form.get("stock_name", "").strip()
        exchange   = request.form.get("exchange", "NSE")
        month_year = request.form.get("month_year", "")

        if not raw_input:
            error = "Please enter a stock name or symbol."
        elif not month_year:
            error = "Please select a target month and year."
        else:
            try:
                match       = search_stock(raw_input, exchange)
                target_date = datetime.strptime(month_year + "-01", "%Y-%m-%d")

                current_price = fetch_current_price(match["ticker"])
                if current_price is None:
                    error = (
                        f'No data found for "{raw_input}" on {exchange}. '
                        "Try a different name or exchange."
                    )
                else:
                    predicted_price = fetch_predicted_price(match["ticker"], target_date)
                    result = {
                        "symbol":          match["symbol"],
                        "company":         match["company"],
                        "match_score":     match["score"],
                        "exchange":        exchange,
                        "target":          target_date.strftime("%B %Y"),
                        "current_price":   current_price,
                        "predicted_price": predicted_price,
                        "direction": (
                            "up"   if predicted_price and predicted_price > current_price
                            else "down" if predicted_price else None
                        ),
                    }
            except Exception as e:
                error = f"Error: {e}"

    return render_template("index.html", result=result, error=error,
                           form=request.form)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1")
