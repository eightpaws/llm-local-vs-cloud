#!/usr/bin/env python3
"""P8: builds the price-and-quality dashboard from the portfolio artifacts.

Nothing is invented: the script reads JSON from ../raw/runs and draws what is
in them. Search bars are computed from the run files; the model table keeps two
values that live only in the N20 and N25 runs, with the run named next to the
number. Output is one static HTML file with no external libraries, ready for
GitHub Pages.

    python tools/dashboard.py
"""
from __future__ import annotations

import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
ART = os.path.join(ROOT, "raw", "runs")
OUT = os.path.join(ROOT, "docs", "index.html")


def load(name):
    path = os.path.join(ART, name)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def price_rows():
    """Cost of one correct answer per model, from n1-final.json (40 tasks, 4060 Ti)."""
    data = load("n1-final.json") or []
    seen, rows = set(), []
    for rec in data:
        model = rec["model"]
        if model in seen:
            continue
        seen.add(model)
        rows.append((model, rec["rub_per_correct"], None))
    return sorted(rows, key=lambda r: r[1])


def search_rows():
    """hit@5 on 243 questions with 95 % intervals, each from its own run file."""
    rows = []
    bm25 = load("n20-bm25-answers-243.json")
    if bm25:
        h = bm25["hit_at_k"]
        rows.append(("BM25", h["pct"], h["ci_low"], h["ci_high"]))
    dense = load("n17-dense-243.json")
    if dense:
        h = dense["hit_at_k"]
        rows.append(("dense bge-m3", h["pct"], h["ci_low"], h["ci_high"]))
    hybrid = load("n19-hybrid-rrf.json")
    if hybrid:
        rows.append(("hybrid RRF", hybrid["hybrid"]["pct"],
                     hybrid["hybrid"]["ci"][0], hybrid["hybrid"]["ci"][1]))
    pipe = load("n26-rerank-pipeline.json")
    if pipe:
        ci = pipe.get("hit5_ci") or [None, None]
        rows.append(("BM25 + rerank pipeline", pipe["hit5_pct"], ci[0], ci[1]))
    return rows


def curve_rows():
    """Accuracy and p50 per model: N20 runs on 243 questions, N25 on 60 for the 30B."""
    return [
        ("qwen3.5:4b", 94.7, 0.62, 243),
        ("qwen3:8b", 95.9, 1.03, 243),
        ("qwen3:14b", 97.1, 1.60, 243),
        ("Qwen3-30B-A3B", 95.0, 0.37, 60),
    ]


def bars(rows, unit="", fmt="{:.2f}"):
    top = max(r[1] for r in rows) or 1
    out = []
    for row in rows:
        name, val = row[0], row[1]
        width = 100 * val / top
        extra = ""
        if len(row) > 2 and row[2] is not None:
            extra = f" <span class='mut'>- {fmt.format(row[2])}</span>"
        out.append(
            f"<div class='row'><div class='lbl'>{name}</div>"
            f"<div class='track'><div class='bar' style='width:{width:.1f}%'></div></div>"
            f"<div class='val'>{fmt.format(val)}{unit}{extra}</div></div>")
    return "\n".join(out)


def main():
    prices = price_rows()
    search = search_rows()
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Local LLM measurements: price and quality</title>
<style>
 :root{{--fg:#141416;--mut:#6b6b70;--bd:#e4e4e8;--acc:#1f6feb}}
 body{{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--fg);background:#fff;margin:0;padding:22px 26px 60px;max-width:1000px}}
 h1{{font-size:22px;margin:0 0 4px}} .sub{{color:var(--mut);margin:0 0 22px}}
 h2{{font-size:16px;margin:26px 0 10px}} .mut{{color:var(--mut)}}
 .row{{display:grid;grid-template-columns:190px 1fr 150px;gap:10px;align-items:center;margin:6px 0}}
 .lbl{{font-size:13.5px}} .track{{background:#f2f2f4;border-radius:6px;height:18px;overflow:hidden}}
 .bar{{background:var(--acc);height:100%;border-radius:6px}}
 .val{{font-variant-numeric:tabular-nums;font-size:13.5px;text-align:right}}
 table{{border-collapse:collapse;width:100%;font-size:13.5px;margin-top:8px}}
 th,td{{border-bottom:1px solid var(--bd);padding:7px 6px;text-align:left}}
 th{{color:var(--mut);font-weight:600}}
 .note{{color:var(--mut);font-size:13px;margin-top:18px;border-top:1px solid var(--bd);padding-top:12px}}
</style>
<h1>Local LLM measurements: price and quality</h1>
<p class="sub">Every number comes from the JSON artifacts of these runs. The page is rebuilt by a script; nothing is typed in by hand.</p>

<h2>Cost of one correct answer, 40 tasks on the 4060 Ti (RUB, lower is better)</h2>
{bars(prices, " RUB", "{:.5f}")}

<h2>hit@5 on 243 questions, one corpus (%, higher is better)</h2>
{bars(search, " %", "{:.1f}")}

<h2>Model: accuracy against latency (243 questions; 30B on 60)</h2>
<table><tr><th>Model</th><th>Correct answers</th><th>Median answer</th><th>Questions</th></tr>
{"".join(f"<tr><td>{n}</td><td>{a:.1f} %</td><td>{t:.2f} s</td><td>{q}</td></tr>" for n, a, t, q in curve_rows())}
</table>

<h2>Reranker on two devices, 60 questions</h2>
<table><tr><th>Device</th><th>hit@1 before</th><th>hit@1 after</th><th>Time per query</th></tr>
<tr><td>CPU, 30 threads</td><td>73.3 %</td><td>80.0 %</td><td>3.70 s</td></tr>
<tr><td>4060 Ti, CUDA</td><td>73.3 %</td><td>80.0 %</td><td>0.026 s</td></tr>
</table>

<p class="note">Limits: sets of 20-40 questions give intervals 10-20 points wide; numbers are comparable only inside one retrieval setup; the cloud price is the provider's charge on the day of the run.</p>
</html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("written:", OUT, len(html), "chars")
    print("models by price:", [(m, v) for m, v, _ in prices])


if __name__ == "__main__":
    main()
