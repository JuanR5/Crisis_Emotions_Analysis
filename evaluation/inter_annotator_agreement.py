"""Inter-evaluator agreement for a labelled batch (several evaluators, same sample).

Usage:
    python3 evaluation/inter_annotator_agreement.py --batch 2
        -> reads maualLabeling/data/organized/batch_2_*.json (one file per evaluator)
    python3 evaluation/inter_annotator_agreement.py a.json b.json c.json --out evaluation/results/custom

For `emotion` and `emotional_target` separately it computes:
  Krippendorff's alpha (nominal), Fleiss' kappa, pairwise Cohen's kappa,
  the full confusion matrix (pooled over evaluator pairs + one per pair),
  per-item agreement, a graph of the --top lowest / highest agreement items, and a
  leave-one-evaluator-out analysis (alpha without each evaluator, bootstrap 95% CI)
  that shows whether a single evaluator strongly lowers or raises agreement.
Empty labels count as missing. Results go to evaluation/results/batch_N/ as report.md + report.pdf
(+ CSVs and PNGs). The PNGs and the PDF need matplotlib (pip install -r requirements.txt).
"""
import argparse
import csv
import html
import json
import random
import re
import sys
import textwrap
from collections import Counter
from itertools import combinations, permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORGANIZED = ROOT / "maualLabeling" / "data" / "organized"
RESULTS = ROOT / "evaluation" / "results"
DIMS = ["emotion", "emotional_target"]

try:  # canonical category order from the labelling GUI
    sys.path.insert(0, str(ROOT / "maualLabeling"))
    from label_gui import EMOTIONS, TARGETS
    SCHEME = {"emotion": EMOTIONS, "emotional_target": TARGETS}
except Exception:
    SCHEME = {"emotion": [], "emotional_target": []}


# ---------------------------------------------------------------- metrics (nominal data)

def krippendorff_alpha(units):
    """units: list of label lists (missing labels already removed). Nominal alpha, or None."""
    o = Counter()
    for vals in units:
        m = len(vals)
        if m < 2:
            continue
        for a, b in permutations(range(m), 2):
            o[vals[a], vals[b]] += 1 / (m - 1)
    n_c = Counter()
    for (c, _), v in o.items():
        n_c[c] += v
    n = sum(n_c.values())
    disagree = sum(v for (c, k), v in o.items() if c != k)
    expected = n * n - sum(v * v for v in n_c.values())  # sum over c != k of n_c * n_k
    if n <= 1 or expected == 0:
        return None
    return 1 - (n - 1) * disagree / expected


def fleiss_kappa(units, m):
    """units: label lists that all have exactly m labels. Returns kappa or None."""
    units = [u for u in units if len(u) == m]
    if not units or m < 2:
        return None
    totals, p_bar = Counter(), 0.0
    for u in units:
        cnt = Counter(u)
        totals.update(cnt)
        p_bar += (sum(v * v for v in cnt.values()) - m) / (m * (m - 1))
    p_bar /= len(units)
    p_e = sum((v / (len(units) * m)) ** 2 for v in totals.values())
    return None if p_e == 1 else (p_bar - p_e) / (1 - p_e)


def cohen_kappa(pairs):
    """pairs: list of (label_a, label_b). Returns (kappa or None, observed agreement)."""
    n = len(pairs)
    if not n:
        return None, None
    p_o = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    p_e = sum(ca[c] * cb[c] for c in ca) / (n * n)
    return (None if p_e == 1 else (p_o - p_e) / (1 - p_e)), p_o


def item_agreement(vals):
    """Share of evaluator pairs that agree (Fleiss' P_i). None if fewer than 2 labels."""
    m = len(vals)
    if m < 2:
        return None
    return sum(v * (v - 1) for v in Counter(vals).values()) / (m * (m - 1))


def landis_koch(k):
    if k is None:
        return "n/a"
    for limit, name in ((0, "poor"), (0.2, "slight"), (0.4, "fair"), (0.6, "moderate"), (0.8, "substantial")):
        if k <= limit:
            return name
    return "almost perfect"


def fmt(x, digits=3):
    return "n/a" if x is None else f"{x:.{digits}f}"


# ---------------------------------------------------------------- data

def walk(doc):
    for t in doc.get("threads", []):
        yield "post", t["post_id"], t
        stack = list(reversed(t.get("comments", [])))
        while stack:
            c = stack.pop()
            yield "comment", c["comment_id"], c
            stack.extend(reversed(c.get("replies", [])))


def load(files):
    """-> evaluators, items [(id, kind, text)], labels[dim][id][evaluator]."""
    evaluators, items, labels, id_sets = [], {}, {d: {} for d in DIMS}, []
    for f in files:
        m = re.fullmatch(r"batch_\d+_(.+)\.json", f.name)
        ev = f"E{m.group(1)}" if m else f.stem
        evaluators.append(ev)
        ids = set()
        for kind, iid, row in walk(json.loads(f.read_text(encoding="utf-8"))):
            ids.add(iid)
            if iid not in items:
                title = row.get("title", "") + " " if kind == "post" else ""
                text = " ".join(html.unescape(title + (row.get("text") or "")).split())
                items[iid] = (iid, kind, text)
            for d in DIMS:
                v = (row.get(d) or "").strip()
                labels[d].setdefault(iid, {})[ev] = v or None
        id_sets.append(ids)
    common = set.intersection(*id_sets)
    if any(s != common for s in id_sets):
        print(f"warning: evaluator files do not contain the same items ({len(common)} in common); "
              "items missing from a file count as unlabelled by that evaluator")
    return evaluators, list(items.values()), labels


# ---------------------------------------------------------------- analysis

def analyse(dim, evaluators, items, labels):
    lab = labels[dim]
    per_item = [[lab[iid].get(e) for e in evaluators] for iid, _, _ in items]
    units = [[v for v in row if v] for row in per_item]
    observed = sorted({v for u in units for v in u})
    cats = [c for c in SCHEME[dim]] + [c for c in observed if c not in SCHEME[dim]]

    pairwise = []
    for a, b in combinations(range(len(evaluators)), 2):
        pairs = [(row[a], row[b]) for row in per_item if row[a] and row[b]]
        k, p_o = cohen_kappa(pairs)
        pairwise.append({"a": evaluators[a], "b": evaluators[b], "n": len(pairs), "p_o": p_o, "kappa": k,
                         "matrix": Counter(pairs)})

    pooled = Counter()
    for row in per_item:
        for a, b in permutations(range(len(evaluators)), 2):
            if row[a] and row[b]:
                pooled[row[a], row[b]] += 1

    m = len(evaluators)
    return {
        "dim": dim, "cats": cats, "per_item": per_item,
        "agreement": [item_agreement(u) for u in units],
        "alpha": krippendorff_alpha(units), "alpha_n": sum(len(u) >= 2 for u in units),
        "fleiss": fleiss_kappa(units, m), "fleiss_n": sum(len(u) == m for u in units),
        "pairwise": pairwise, "pooled": pooled,
        "labelled": {e: sum(1 for row in per_item if row[i]) for i, e in enumerate(evaluators)},
    }


def outliers(res, top):
    scored = [(i, a, sum(1 for v in res["per_item"][i] if v)) for i, a in enumerate(res["agreement"]) if a is not None]
    worst = sorted(scored, key=lambda x: (x[1], -x[2], x[0]))[:top]
    taken = {i for i, _, _ in worst}
    best = [x for x in sorted(scored, key=lambda x: (-x[1], -x[2], x[0])) if x[0] not in taken][:top]
    return [i for i, _, _ in worst], [i for i, _, _ in best]


# ---------------------------------------------------------------- output

def write_matrix(path, cats, counts, row_name="", col_name=""):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([f"{row_name} \\ {col_name}".strip(" \\")] + cats)
        for c in cats:
            w.writerow([c] + [counts.get((c, k), 0) for k in cats])


def md_matrix(cats, counts):
    used = [c for c in cats if any(counts.get((c, k)) or counts.get((k, c)) for k in cats)]
    lines = ["| | " + " | ".join(used) + " |", "|---" * (len(used) + 1) + "|"]
    for c in used:
        lines.append(f"| **{c}** | " + " | ".join(str(counts.get((c, k), 0) or "·") for k in used) + " |")
    hidden = len(cats) - len(used)
    if hidden:
        lines.append(f"\n_{hidden} unused categories hidden here; the CSV has the full matrix._")
    return "\n".join(lines)


def snippet(text, n=70):
    text = text.replace("|", "/")
    return text if len(text) <= n else text[: n - 1] + "…"


# ---------------------------------------------------------------- leave one evaluator out

def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    return sorted_vals[min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))]


def _mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def leave_one_out(res, evaluators, n_boot, seed, threshold):
    """Agreement with each evaluator left out, plus a bootstrap 95% CI (over items) for delta alpha."""
    m, per_item = len(evaluators), res["per_item"]
    if m < 3:
        return []

    def units(rows, skip=None):
        return [[v for j, v in enumerate(r) if v and j != skip] for r in rows]

    boot = [[] for _ in range(m)]
    rng = random.Random(seed)
    for _ in range(n_boot):
        sample = [per_item[rng.randrange(len(per_item))] for _ in per_item]
        a_all = krippendorff_alpha(units(sample))
        if a_all is None:
            continue
        for j in range(m):
            a = krippendorff_alpha(units(sample, j))
            if a is not None:
                boot[j].append(a - a_all)

    kappa = {frozenset((p["a"], p["b"])): p["kappa"] for p in res["pairwise"]}
    rows = []
    for j, e in enumerate(evaluators):
        u = units(per_item, j)
        a, f = krippendorff_alpha(u), fleiss_kappa(u, m - 1)
        d_a = None if a is None or res["alpha"] is None else a - res["alpha"]
        d_f = None if f is None or res["fleiss"] is None else f - res["fleiss"]
        b = sorted(boot[j])
        lo, hi = _percentile(b, 0.025), _percentile(b, 0.975)
        if lo is not None:
            verdict = "lowers agreement" if lo > 0 else "raises agreement" if hi < 0 else "no clear effect"
        elif d_a is not None:  # no bootstrap: threshold only
            verdict = ("lowers agreement" if d_a >= threshold else "raises agreement" if d_a <= -threshold
                       else "no clear effect") + " (threshold only)"
        else:
            verdict = "n/a"
        others = [o for o in evaluators if o != e]
        rows.append({"evaluator": e, "alpha_without": a, "d_alpha": d_a, "ci": (lo, hi) if lo is not None else None,
                     "fleiss_without": f, "d_fleiss": d_f,
                     "kappa_with_others": _mean(kappa[frozenset((e, o))] for o in others),
                     "kappa_among_others": _mean(kappa[frozenset(p)] for p in combinations(others, 2)),
                     "verdict": verdict, "flag": d_a is not None and abs(d_a) >= threshold})
    return rows


def ci_text(r):
    return f", 95% CI {r['ci'][0]:+.3f} to {r['ci'][1]:+.3f}" if r["ci"] else ""


def loo_conclusion(title, res, loo):
    if not loo:
        return f"{title}: leave-one-out needs at least 3 evaluators."
    valid = [r for r in loo if r["d_alpha"] is not None]
    if not valid:
        return f"{title}: leave-one-out could not be computed."
    lowers = sorted((r for r in valid if r["verdict"].startswith("lowers")), key=lambda r: -r["d_alpha"])
    if lowers:
        r = lowers[0]
        also = f" (also lowering: {', '.join(x['evaluator'] for x in lowers[1:])})" if len(lowers) > 1 else ""
        return (f"{title}: **{r['evaluator']} lowers agreement**. Without {r['evaluator']}, α goes from "
                f"{fmt(res['alpha'])} to {fmt(r['alpha_without'])} (Δα {r['d_alpha']:+.3f}{ci_text(r)}){also}.")
    top = max(valid, key=lambda r: r["d_alpha"])
    if top["flag"] and top["d_alpha"] > 0:
        return (f"{title}: removing {top['evaluator']} raises α by {top['d_alpha']:+.3f}, but the 95% CI includes 0, "
                "so no evaluator clearly affects agreement.")
    return (f"{title}: no single evaluator strongly affects agreement "
            f"(largest Δα {top['d_alpha']:+.3f}, when {top['evaluator']} is left out).")


# ---------------------------------------------------------------- figures (matplotlib optional)

A4 = (11.69, 8.27)  # landscape, inches
VERDICT_COLOR = {"lowers": "#d9534f", "raises": "#5cb85c"}


def get_plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        return None


def clean(s):
    """Text safe for matplotlib: no emoji (missing glyphs), no mathtext, no markdown bold."""
    return "".join(ch for ch in str(s) if ord(ch) <= 0xFFFF).replace("$", r"\$").replace("**", "")


def fig_outliers(plt, res, evaluators, items, worst, best, title):
    from matplotlib.patches import Rectangle
    palette = plt.get_cmap("tab20").colors
    color = {c: palette[i % len(palette)] for i, c in enumerate(res["cats"])}
    rows = [(i, "lowest") for i in worst] + [(i, "highest") for i in best]
    ys, y = [], 0.0
    for k, _ in enumerate(rows):
        if k == len(worst) and worst:
            y += 0.6  # gap between the groups
        ys.append(y)
        y += 1
    height = y

    fig, (ax, axb) = plt.subplots(1, 2, figsize=A4, sharey=True,
                                  gridspec_kw={"width_ratios": [len(evaluators), 1.4], "wspace": 0.05})
    fig.subplots_adjust(left=0.33, right=0.97, top=0.86, bottom=0.08)
    for (i, _), y in zip(rows, ys):
        for j, v in enumerate(res["per_item"][i]):
            ax.add_patch(Rectangle((j, y), 1, 1, facecolor=color.get(v, "#eeeeee"), edgecolor="white", lw=1.5))
            ax.text(j + 0.5, y + 0.5, clean(v or "—"), ha="center", va="center", fontsize=7)
        axb.barh(y + 0.5, res["agreement"][i], height=0.7, color="#4c72b0")
        axb.text(res["agreement"][i] + 0.02, y + 0.5, f"{res['agreement'][i]:.2f}", va="center", fontsize=7)
    if worst and best:
        sep = ys[len(worst)] - 0.3
        for a in (ax, axb):
            a.axhline(sep, color="black", lw=1)
    ax.set_xlim(0, len(evaluators))
    ax.set_ylim(height, 0)
    ax.set_xticks([j + 0.5 for j in range(len(evaluators))], evaluators)
    ax.xaxis.tick_top()
    labels = [clean(f"{i + 1}/{len(items)}  {'P' if items[i][1] == 'post' else 'C'} {items[i][0]} · "
                    f"{snippet(items[i][2], 40)}") for i, _ in rows]
    ax.set_yticks([y + 0.5 for y in ys], labels, fontsize=7)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    axb.set_xlim(0, 1.15)
    axb.set_xlabel("item agreement", fontsize=8)
    axb.tick_params(axis="y", length=0)
    for s in ("top", "right"):
        axb.spines[s].set_visible(False)
    fig.suptitle(clean(title), x=0.05, ha="left", fontsize=12, weight="bold")
    if worst:
        ax.text(-0.02, ys[0] - 0.15, f"{len(worst)} lowest", transform=ax.get_yaxis_transform(), ha="right",
                va="bottom", fontsize=8, weight="bold")
    if best:
        ax.text(-0.02, ys[len(worst)] - 0.15, f"{len(best)} highest", transform=ax.get_yaxis_transform(),
                ha="right", va="bottom", fontsize=8, weight="bold")
    return fig


def fig_confusion(plt, res, title):
    cats = res["cats"]
    mat = [[res["pooled"].get((a, b), 0) for b in cats] for a in cats]
    top = max(max(r) for r in mat) or 1
    fig, ax = plt.subplots(figsize=A4)
    fig.subplots_adjust(left=0.22, right=0.92, top=0.88, bottom=0.24)
    im = ax.imshow(mat, cmap="Blues")
    for i, r in enumerate(mat):
        for j, v in enumerate(r):
            if v:
                ax.text(j, i, v, ha="center", va="center", fontsize=7, color="white" if v > 0.6 * top else "black")
    ax.set_xticks(range(len(cats)), [clean(c) for c in cats], rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(cats)), [clean(c) for c in cats], fontsize=8)
    ax.set_xlabel("label from evaluator B", fontsize=9)
    ax.set_ylabel("label from evaluator A", fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02).set_label("pairs", fontsize=8)
    fig.suptitle(clean(title), x=0.05, ha="left", fontsize=12, weight="bold")
    fig.text(0.05, 0.925, "Pooled over all ordered evaluator pairs (symmetric). Diagonal = agreement.", fontsize=9)
    return fig


def fig_evaluators(plt, res, loo, evaluators, threshold, title):
    """Left: delta alpha per left-out evaluator with bootstrap CI. Right: pairwise Cohen's kappa heatmap."""
    fig, (a1, a2) = plt.subplots(1, 2, figsize=A4, gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(left=0.07, right=0.95, top=0.8, bottom=0.14, wspace=0.3)
    if loo:
        xs = list(range(len(loo)))
        vals = [r["d_alpha"] or 0 for r in loo]
        colors = [VERDICT_COLOR.get(r["verdict"].split()[0], "#9e9e9e") for r in loo]
        err = None
        if all(r["ci"] for r in loo):
            err = [[v - r["ci"][0] for v, r in zip(vals, loo)], [r["ci"][1] - v for v, r in zip(vals, loo)]]
        a1.bar(xs, vals, color=colors, yerr=err, capsize=6, width=0.6)
        a1.axhline(0, color="black", lw=1)
        for t in (threshold, -threshold):
            a1.axhline(t, color="gray", lw=0.8, ls=":")
        a1.set_xticks(xs, [f"{r['evaluator']}\nΔα {v:+.3f}\nα w/o {fmt(r['alpha_without'])}\n{r['verdict']}"
                           for v, r in zip(vals, loo)], fontsize=8)
        a1.set_xlim(-0.6, len(loo) - 0.2)
        a1.set_ylabel("Δα when the evaluator is left out")
        a1.set_title(f"Leave one evaluator out (α with all = {fmt(res['alpha'])})\n"
                     "above 0: agreement rises without this evaluator", fontsize=10)
        for s in ("top", "right"):
            a1.spines[s].set_visible(False)
    else:
        a1.axis("off")
        a1.text(0.5, 0.5, "Leave-one-out needs at least 3 evaluators", ha="center", va="center")

    m = len(evaluators)
    kap = {frozenset((p["a"], p["b"])): p["kappa"] for p in res["pairwise"]}
    mat = [[float("nan") if i == j else (kap.get(frozenset((evaluators[i], evaluators[j]))) or 0.0)
            for j in range(m)] for i in range(m)]
    a2.imshow(mat, cmap="RdYlGn", vmin=0, vmax=1)
    for i in range(m):
        for j in range(m):
            if i != j:
                a2.text(j, i, f"{mat[i][j]:.2f}", ha="center", va="center", fontsize=10)
    a2.set_xticks(range(m), evaluators)
    a2.set_yticks(range(m), evaluators)
    a2.set_title("Pairwise Cohen's κ", fontsize=10)
    fig.suptitle(clean(title), x=0.05, ha="left", fontsize=12, weight="bold")
    return fig


def table_pages(plt, title, blocks):
    """Lay out ("h", text) / ("p", text) / ("t", header, rows, col_widths) blocks on A4 pages."""
    figs, state = [], {}

    def new_page():
        fig = plt.figure(figsize=A4)
        fig.text(0.05, 0.95, clean(title), fontsize=15, weight="bold", va="top")
        figs.append(fig)
        state.update(fig=fig, y=0.885)

    def wrapped(text):
        return [ln for para in clean(text).split("\n") for ln in (textwrap.wrap(para, 165) or [""])]

    def height(b):
        if b[0] == "h":
            return 0.045
        if b[0] == "p":
            return 0.026 * len(wrapped(b[1])) + 0.012
        return 0.032 * (len(b[2]) + 1) + 0.035

    new_page()
    for k, b in enumerate(blocks):
        need = height(b)
        if b[0] == "h" and k + 1 < len(blocks):  # keep a heading on the same page as what follows it
            need += height(blocks[k + 1])
        if state["y"] - need < 0.06:
            new_page()
        lines = wrapped(b[1]) if b[0] == "p" else None
        fig, y = state["fig"], state["y"]
        if b[0] == "h":
            fig.text(0.05, y, clean(b[1]), fontsize=12, weight="bold", va="top")
            state["y"] = y - 0.045
        elif b[0] == "p":
            fig.text(0.05, y, "\n".join(lines), fontsize=9, va="top", linespacing=1.6)
            state["y"] = y - height(b)
        else:
            _, header, rows, widths = b
            h = 0.032 * (len(rows) + 1)
            ax = fig.add_axes([0.05, y - h, 0.9, h])
            ax.axis("off")
            t = ax.table(cellText=[[clean(c) for c in r] for r in rows], colLabels=[clean(c) for c in header],
                         colWidths=widths, cellLoc="left", colLoc="left", bbox=[0, 0, 1, 1])
            t.auto_set_font_size(False)
            t.set_fontsize(8)
            for (r, _), cell in t.get_celld().items():
                cell.set_edgecolor("#cccccc")
                cell.set_linewidth(0.5)
                if r == 0:
                    cell.set_facecolor("#e8eef7")
                    cell.set_text_props(weight="bold")
            state["y"] = y - h - 0.035
    return figs


# ---------------------------------------------------------------- report content (shared by md + pdf)

def metric_rows(res, m):
    return [["Krippendorff's α (nominal)", fmt(res["alpha"]), landis_koch(res["alpha"]), f"{res['alpha_n']} (≥2 labels)"],
            ["Fleiss' κ", fmt(res["fleiss"]), landis_koch(res["fleiss"]), f"{res['fleiss_n']} (all {m} labelled)"]]


def pair_rows(res):
    return [[f"{p['a']} – {p['b']}", fmt(p["kappa"]), landis_koch(p["kappa"]), fmt(p["p_o"], 2), str(p["n"])]
            for p in res["pairwise"]]


def loo_rows(loo):
    return [[r["evaluator"], fmt(r["alpha_without"]),
             "n/a" if r["d_alpha"] is None else f"{r['d_alpha']:+.3f}",
             f"{r['ci'][0]:+.3f} to {r['ci'][1]:+.3f}" if r["ci"] else "—",
             fmt(r["fleiss_without"]), "n/a" if r["d_fleiss"] is None else f"{r['d_fleiss']:+.3f}",
             fmt(r["kappa_with_others"]), fmt(r["kappa_among_others"]),
             r["verdict"] + (" ⚑" if r["flag"] else "")] for r in loo]


def item_rows(res, items, idxs, n_text):
    return [[f"{i + 1}/{len(items)}", f"{items[i][1]} {items[i][0]}", f"{res['agreement'][i]:.2f}"]
            + [v or "—" for v in res["per_item"][i]] + [snippet(items[i][2], n_text)] for i in idxs]


PAIR_HEAD = ["pair", "κ", "interpretation", "observed agreement", "items"]
METRIC_HEAD = ["metric", "value", "interpretation", "items used"]
LOO_HEAD = ["left out", "α without", "Δα", "95% CI of Δα", "Fleiss κ w/o", "Δκ",
            "κ with others", "κ among others", "verdict"]


def md_table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path, help="evaluator files (instead of --batch)")
    ap.add_argument("--batch", type=int, help="use maualLabeling/data/organized/batch_N_*.json")
    ap.add_argument("--out", type=Path, help="output folder (default evaluation/results/batch_N)")
    ap.add_argument("--top", type=int, default=10, help="lowest / highest items in the graph (default 10)")
    ap.add_argument("--bootstrap", type=int, default=1000,
                    help="bootstrap resamples for the leave-one-out CI (default 1000, 0 = off)")
    ap.add_argument("--seed", type=int, default=0, help="bootstrap random seed (default 0)")
    ap.add_argument("--loo-threshold", type=float, default=0.05,
                    help="flag an evaluator when |delta alpha| >= this (default 0.05)")
    args = ap.parse_args()

    if args.batch is not None:
        files = sorted(ORGANIZED.glob(f"batch_{args.batch}_*.json"))
        out = args.out or RESULTS / f"batch_{args.batch}"
        name = f"batch {args.batch}"
    else:
        files, out, name = args.files, args.out or RESULTS / "custom", "custom"
    if len(files) < 2:
        sys.exit(f"Need at least 2 evaluator files, found {len(files)}: {[str(f) for f in files]}")
    out.mkdir(parents=True, exist_ok=True)

    evaluators, items, labels = load(files)
    m = len(evaluators)
    print(f"{name}: {m} evaluators ({', '.join(evaluators)}), {len(items)} items")

    # ---- analysis
    results = {}
    for dim in DIMS:
        res = results[dim] = analyse(dim, evaluators, items, labels)
        res["title"] = dim.replace("_", " ").title()
        res["worst"], res["best"] = outliers(res, args.top)
        res["loo"] = leave_one_out(res, evaluators, args.bootstrap, args.seed, args.loo_threshold)
        res["conclusion"] = loo_conclusion(res["title"], res, res["loo"])
        print(f"\n{res['title']}\n  Krippendorff alpha {fmt(res['alpha'])} ({landis_koch(res['alpha'])}, "
              f"{res['alpha_n']} items)\n  Fleiss kappa       {fmt(res['fleiss'])} ({landis_koch(res['fleiss'])}, "
              f"{res['fleiss_n']} items)")
        for p in res["pairwise"]:
            print(f"  Cohen {p['a']}–{p['b']:<6} {fmt(p['kappa'])} (n={p['n']}, agreement {fmt(p['p_o'], 2)})")
        for r in res["loo"]:
            print(f"  without {r['evaluator']:<4} alpha {fmt(r['alpha_without'])}  "
                  f"delta {('n/a' if r['d_alpha'] is None else format(r['d_alpha'], '+.3f'))}{ci_text(r)}  -> {r['verdict']}")
        print("  " + res["conclusion"].replace("**", ""))

    # ---- csv outputs
    for dim, res in results.items():
        write_matrix(out / f"confusion_{dim}.csv", res["cats"], res["pooled"], "label", "label (pooled pairs)")
        for p in res["pairwise"]:
            write_matrix(out / f"confusion_{dim}_{p['a']}_vs_{p['b']}.csv", res["cats"], p["matrix"], p["a"], p["b"])
    with open(out / "loo.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["dimension", "left_out", "alpha_all", "alpha_without", "delta_alpha", "ci_low", "ci_high",
                    "fleiss_all", "fleiss_without", "delta_fleiss", "mean_kappa_with_others",
                    "mean_kappa_among_others", "verdict", "flagged"])
        for dim, res in results.items():
            for r in res["loo"]:
                w.writerow([dim, r["evaluator"], fmt(res["alpha"], 4), fmt(r["alpha_without"], 4),
                            fmt(r["d_alpha"], 4), fmt(r["ci"][0], 4) if r["ci"] else "",
                            fmt(r["ci"][1], 4) if r["ci"] else "", fmt(res["fleiss"], 4),
                            fmt(r["fleiss_without"], 4), fmt(r["d_fleiss"], 4), fmt(r["kappa_with_others"], 4),
                            fmt(r["kappa_among_others"], 4), r["verdict"], r["flag"]])
    with open(out / "item_agreement.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["position", "item_id", "type"] + [f"{d}_{e}" for d in DIMS for e in evaluators]
                   + [f"{d}_agreement" for d in DIMS] + ["text"])
        for i, (iid, kind, text) in enumerate(items):
            w.writerow([f"{i + 1}/{len(items)}", iid, kind]
                       + [results[d]["per_item"][i][j] or "" for d in DIMS for j in range(m)]
                       + [fmt(results[d]["agreement"][i]) if results[d]["agreement"][i] is not None else ""
                          for d in DIMS] + [text])

    # ---- shared text
    meta = (f"Evaluators: {', '.join(f'{e} ({f.name})' for e, f in zip(evaluators, files))}. "
            f"Items: {len(items)}. Empty labels count as missing.")
    scale = ("Scale (Landis & Koch): ≤0 poor, ≤.20 slight, ≤.40 fair, ≤.60 moderate, ≤.80 substantial, "
             ">.80 almost perfect.")
    loo_note = (f"Leave one evaluator out: agreement is recomputed without each evaluator. Δα > 0 means agreement "
                f"rises without that evaluator, i.e. they lower it. The 95% CI comes from {args.bootstrap} bootstrap "
                f"resamples of the items (seed {args.seed}). Verdict: 'lowers agreement' if the whole CI is above 0, "
                f"'raises agreement' if it is below 0, otherwise 'no clear effect'. ⚑ = |Δα| ≥ {args.loo_threshold}. "
                "κ with others = mean Cohen's κ between the evaluator and each other evaluator; "
                "κ among others = mean Cohen's κ among the remaining evaluators.")
    overview_head = ["dimension", "Krippendorff's α", "interpretation", "Fleiss' κ", "interpretation"]
    overview = [[r["title"], fmt(r["alpha"]), landis_koch(r["alpha"]), fmt(r["fleiss"]), landis_koch(r["fleiss"])]
                for r in results.values()]
    item_head = ["#", "item", "agreement"] + evaluators + ["text"]

    # ---- markdown
    md = [f"# Inter-evaluator agreement – {name}", "", meta, "", scale, "",
          "## Summary", "", md_table(overview_head, overview), "",
          "**Leave one evaluator out**", ""] + [f"- {r['conclusion']}" for r in results.values()] + [""]

    # ---- figures + pdf
    plt = get_plt()
    figs = []
    if plt:
        figs += table_pages(plt, f"Inter-evaluator agreement – {name}",
                            [("p", meta), ("h", "Summary"), ("t", overview_head, overview, [0.24, 0.18, 0.2, 0.18, 0.2]),
                             ("h", "Leave one evaluator out")]
                            + [("p", r["conclusion"]) for r in results.values()]
                            + [("p", loo_note), ("p", scale)])

    for dim, res in results.items():
        t = res["title"]
        md += [f"## {t}", "", md_table(METRIC_HEAD, metric_rows(res, m)), "",
               "Labelled items per evaluator: " + ", ".join(f"{e} {n}" for e, n in res["labelled"].items()), "",
               "### Pairwise Cohen's κ", "", md_table(PAIR_HEAD, pair_rows(res)), "",
               "### Leave one evaluator out", "", res["conclusion"], "", loo_note, ""]
        if res["loo"]:
            md += [md_table(LOO_HEAD, loo_rows(res["loo"])), ""]
        if plt:
            md += [f"![{t}: leave one out and pairwise κ](evaluators_{dim}.png)", ""]
        md += ["### Confusion matrix (pooled over all evaluator pairs)", "",
               f"Rows and columns are labels given to the same item by two different evaluators (symmetric). "
               f"Full matrix: `confusion_{dim}.csv`; per pair: `confusion_{dim}_<A>_vs_<B>.csv`.", ""]
        md += [f"![{t} confusion matrix](confusion_{dim}.png)", ""] if plt else []
        md += [md_matrix(res["cats"], res["pooled"]), ""]
        if plt:
            md += ["### Lowest / highest agreement items", "", f"![{t} outliers](items_{dim}.png)", ""]
        for heading, idxs in ((f"{len(res['worst'])} lowest agreement", res["worst"]),
                              (f"{len(res['best'])} highest agreement", res["best"])):
            md += [f"#### {heading}", "", md_table(item_head, item_rows(res, items, idxs, 70)), ""]

        if plt:
            blocks = [("h", "Agreement"), ("t", METRIC_HEAD, metric_rows(res, m), [0.3, 0.12, 0.2, 0.38]),
                      ("p", "Labelled items per evaluator: " + ", ".join(f"{e} {n}" for e, n in res["labelled"].items())),
                      ("h", "Pairwise Cohen's κ"), ("t", PAIR_HEAD, pair_rows(res), [0.2, 0.15, 0.25, 0.25, 0.15]),
                      ("h", "Leave one evaluator out"), ("p", res["conclusion"])]
            if res["loo"]:
                blocks.append(("t", LOO_HEAD, loo_rows(res["loo"]),
                               [0.07, 0.08, 0.07, 0.15, 0.1, 0.07, 0.11, 0.11, 0.24]))
            figs += table_pages(plt, f"{t} – {name}", blocks)
            for fig, png in ((fig_evaluators(plt, res, res["loo"], evaluators, args.loo_threshold,
                                             f"{t}: evaluator effects ({name})"), f"evaluators_{dim}.png"),
                             (fig_confusion(plt, res, f"{t}: confusion matrix ({name})"), f"confusion_{dim}.png"),
                             (fig_outliers(plt, res, evaluators, items, res["worst"], res["best"],
                                           f"{t}: {len(res['worst'])} lowest / {len(res['best'])} highest "
                                           f"agreement items ({name})"), f"items_{dim}.png")):
                fig.savefig(out / png, dpi=150, bbox_inches="tight")
                figs.append(fig)
            w = [0.06, 0.14, 0.07] + [0.1] * m + [0.73 - 0.1 * m]
            figs += table_pages(plt, f"{t} – lowest / highest agreement items ({name})",
                                [("h", f"{len(res['worst'])} lowest agreement"),
                                 ("t", item_head, item_rows(res, items, res["worst"], 48), w),
                                 ("h", f"{len(res['best'])} highest agreement"),
                                 ("t", item_head, item_rows(res, items, res["best"], 48), w)])

    (out / "report.md").write_text("\n".join(md), encoding="utf-8")
    if plt:
        from matplotlib.backends.backend_pdf import PdfPages
        with PdfPages(out / "report.pdf", metadata={"Title": f"Inter-evaluator agreement – {name}",
                                                    "Subject": "Crisis emotion labelling"}) as pdf:
            for k, fig in enumerate(figs, start=1):
                fig.text(0.5, 0.015, f"Inter-evaluator agreement – {name}   ·   page {k}/{len(figs)}",
                         ha="center", fontsize=8, color="gray")
                pdf.savefig(fig)
                plt.close(fig)
        print(f"\nresults written to {out} (report.md, report.pdf, CSVs, PNGs)")
    else:
        print(f"\nresults written to {out} (report.md, CSVs). matplotlib not installed: PNGs and report.pdf "
              "skipped; pip install -r requirements.txt")


if __name__ == "__main__":
    main()
