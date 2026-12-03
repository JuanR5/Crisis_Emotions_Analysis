"""Inter-evaluator agreement for a labelled batch (several evaluators, same sample).

Usage:
    python3 evaluation/inter_annotator_agreement.py --batch 2
        -> reads maualLabeling/data/organized/batch_2_*.json (one file per evaluator)
    python3 evaluation/inter_annotator_agreement.py a.json b.json c.json --out evaluation/results/custom

For `emotion` and `emotional_target` separately it computes:
  Krippendorff's alpha (nominal), Fleiss' kappa, pairwise Cohen's kappa,
  the full confusion matrix (pooled over evaluator pairs + one per pair),
  per-item agreement, and a graph of the --top lowest / highest agreement items.
Empty labels count as missing. Results go to evaluation/results/batch_N/.
"""
import argparse
import csv
import html
import json
import re
import sys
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


def plot_outliers(res, evaluators, items, worst, best, path, title):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
    except ImportError:
        print("  (matplotlib not installed: skipping graph; pip install -r requirements.txt)")
        return False
    palette = plt.get_cmap("tab20").colors
    color = {c: palette[i % len(palette)] for i, c in enumerate(res["cats"])}
    rows = [(i, "lowest") for i in worst] + [(i, "highest") for i in best]
    ys, y = [], 0.0
    for k, (i, group) in enumerate(rows):
        if k == len(worst) and worst:
            y += 0.6  # gap between the groups
        ys.append(y)
        y += 1
    height = y

    fig, (ax, axb) = plt.subplots(1, 2, figsize=(4 + 1.6 * len(evaluators) + 2.5, 1.5 + 0.38 * height),
                                  sharey=True, gridspec_kw={"width_ratios": [len(evaluators), 1.4], "wspace": 0.05})
    for (i, _), y in zip(rows, ys):
        for j, v in enumerate(res["per_item"][i]):
            ax.add_patch(Rectangle((j, y), 1, 1, facecolor=color.get(v, "#eeeeee"), edgecolor="white", lw=1.5))
            ax.text(j + 0.5, y + 0.5, v or "—", ha="center", va="center", fontsize=7)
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
    no_emoji = lambda s: "".join(ch for ch in s if ord(ch) <= 0xFFFF)  # default font has no emoji glyphs
    labels = [f"{i + 1}/{len(items)}  {'P' if items[i][1] == 'post' else 'C'} {items[i][0]} · "
              f"{no_emoji(snippet(items[i][2], 40))}" for i, _ in rows]
    ax.set_yticks([y + 0.5 for y in ys], labels, fontsize=7)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    axb.set_xlim(0, 1.15)
    axb.set_xlabel("item agreement", fontsize=8)
    axb.tick_params(axis="y", length=0)
    for s in ("top", "right"):
        axb.spines[s].set_visible(False)
    ax.set_title(title, fontsize=10, pad=24, loc="left")
    if worst:
        ax.text(-0.02, ys[0] - 0.15, f"{len(worst)} lowest", transform=ax.get_yaxis_transform(), ha="right",
                va="bottom", fontsize=8, weight="bold")
    if best:
        ax.text(-0.02, ys[len(worst)] - 0.15, f"{len(best)} highest", transform=ax.get_yaxis_transform(),
                ha="right", va="bottom", fontsize=8, weight="bold")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path, help="evaluator files (instead of --batch)")
    ap.add_argument("--batch", type=int, help="use maualLabeling/data/organized/batch_N_*.json")
    ap.add_argument("--out", type=Path, help="output folder (default evaluation/results/batch_N)")
    ap.add_argument("--top", type=int, default=10, help="lowest / highest items in the graph (default 10)")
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
    print(f"{name}: {len(evaluators)} evaluators ({', '.join(evaluators)}), {len(items)} items")

    report = [f"# Inter-evaluator agreement – {name}", "",
              f"Evaluators: {', '.join(f'{e} (`{f.name}`)' for e, f in zip(evaluators, files))}  ",
              f"Items: {len(items)}. Empty labels count as missing. Scale (Landis & Koch): ≤0 poor, ≤.20 slight, "
              "≤.40 fair, ≤.60 moderate, ≤.80 substantial, >.80 almost perfect.", ""]
    results = {}
    for dim in DIMS:
        res = results[dim] = analyse(dim, evaluators, items, labels)
        worst, best = outliers(res, args.top)
        title = dim.replace("_", " ").title()
        print(f"\n{title}\n  Krippendorff alpha {fmt(res['alpha'])} ({landis_koch(res['alpha'])}, {res['alpha_n']} items)"
              f"\n  Fleiss kappa       {fmt(res['fleiss'])} ({landis_koch(res['fleiss'])}, {res['fleiss_n']} items)")
        for p in res["pairwise"]:
            print(f"  Cohen {p['a']}–{p['b']:<6} {fmt(p['kappa'])} (n={p['n']}, agreement {fmt(p['p_o'], 2)})")

        write_matrix(out / f"confusion_{dim}.csv", res["cats"], res["pooled"], "label", "label (pooled pairs)")
        for p in res["pairwise"]:
            write_matrix(out / f"confusion_{dim}_{p['a']}_vs_{p['b']}.csv", res["cats"], p["matrix"], p["a"], p["b"])
        graph = plot_outliers(res, evaluators, items, worst, best, out / f"items_{dim}.png",
                              f"{title}: {len(worst)} lowest / {len(best)} highest agreement items ({name})")

        report += [f"## {title}", "",
                   "| metric | value | interpretation | items used |", "|---|---|---|---|",
                   f"| Krippendorff's α (nominal) | {fmt(res['alpha'])} | {landis_koch(res['alpha'])} | {res['alpha_n']} (≥2 labels) |",
                   f"| Fleiss' κ | {fmt(res['fleiss'])} | {landis_koch(res['fleiss'])} | {res['fleiss_n']} (all {len(evaluators)} labelled) |",
                   "", "Labelled items per evaluator: " + ", ".join(f"{e} {n}" for e, n in res["labelled"].items()), "",
                   "### Pairwise Cohen's κ", "", "| pair | κ | interpretation | observed agreement | items |", "|---|---|---|---|---|"]
        report += [f"| {p['a']} – {p['b']} | {fmt(p['kappa'])} | {landis_koch(p['kappa'])} | {fmt(p['p_o'], 2)} | {p['n']} |"
                   for p in res["pairwise"]]
        report += ["", "### Confusion matrix (pooled over all evaluator pairs)", "",
                   f"Rows and columns are labels given to the same item by two different evaluators (symmetric). "
                   f"Full matrix: `confusion_{dim}.csv`; per pair: `confusion_{dim}_<A>_vs_<B>.csv`.", "",
                   md_matrix(res["cats"], res["pooled"]), ""]
        if graph:
            report += [f"### Lowest / highest agreement items", "", f"![{title} outliers](items_{dim}.png)", ""]
        for heading, idxs in ((f"{len(worst)} lowest agreement", worst), (f"{len(best)} highest agreement", best)):
            report += [f"#### {heading}", "", "| # | item | agreement | " + " | ".join(evaluators) + " | text |",
                       "|---|---|---|" + "---|" * len(evaluators) + "---|"]
            for i in idxs:
                iid, kind, text = items[i]
                report.append(f"| {i + 1}/{len(items)} | {kind} `{iid}` | {res['agreement'][i]:.2f} | "
                              + " | ".join(v or "—" for v in res["per_item"][i]) + f" | {snippet(text)} |")
            report.append("")

    with open(out / "item_agreement.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["position", "item_id", "type"] + [f"{d}_{e}" for d in DIMS for e in evaluators]
                   + [f"{d}_agreement" for d in DIMS] + ["text"])
        for i, (iid, kind, text) in enumerate(items):
            w.writerow([f"{i + 1}/{len(items)}", iid, kind] +[results[d]["per_item"][i][j] or "" for d in DIMS for j in range(len(evaluators))]
                       + [fmt(results[d]["agreement"][i]) if results[d]["agreement"][i] is not None else ""
                          for d in DIMS] + [text])
    (out / "report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"\nresults written to {out}")


if __name__ == "__main__":
    main()
