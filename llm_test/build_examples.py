"""Pick few-shot examples for the LLM prompt from a batch the human evaluators already labelled.

Usage:
    python3 llm_test/build_examples.py --batch 4            # -> llm_test/prompt/examples.json
    python3 llm_test/build_examples.py --batch 4 --n 16 --seed 1

Only items where every evaluator gave the same emotion AND the same target are used. The picks try to cover as many
different emotions and targets as possible, then fill up to --n, mixing posts and comments.
The result is meant to be checked and edited by hand: drop weak examples, add a "rationale" if you like.
Never take examples from the batch you test on; run_llm.py refuses to run if they overlap.
"""
import argparse
import json
import random
import sys
from pathlib import Path

from prompting import ORGANIZED, PROMPT_DIR, batch_queue, item_id, render_item
from inter_annotator_agreement import load  # evaluation/ is on sys.path via prompting


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", required=True, help="source batch M (uses batch_M_*.json evaluator files)")
    ap.add_argument("--n", type=int, default=12, help="number of examples (default 12)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(PROMPT_DIR / "examples.json"))
    ap.add_argument("--force", action="store_true", help="overwrite an existing examples file")
    args = ap.parse_args()

    files = sorted(ORGANIZED.glob(f"batch_{args.batch}_*.json"))
    if len(files) < 2:
        sys.exit(f"need at least 2 evaluator files batch_{args.batch}_*.json in {ORGANIZED}")
    evaluators, _, labels = load(files)

    queue = batch_queue(args.batch)
    pos = {item_id(it["row"]): k for k, it in enumerate(queue, 1)}
    agreed = []
    for it in queue:
        iid = item_id(it["row"])
        emo = {labels["emotion"].get(iid, {}).get(e) for e in evaluators}
        tgt = {labels["emotional_target"].get(iid, {}).get(e) for e in evaluators}
        if len(emo) == 1 and len(tgt) == 1 and None not in emo and None not in tgt:
            agreed.append((it, emo.pop(), tgt.pop()))
    print(f"batch {args.batch}: {len(agreed)}/{len(queue)} items with full agreement among {len(evaluators)} evaluators")

    rng = random.Random(args.seed)
    rng.shuffle(agreed)
    picked, seen_e, seen_t = [], set(), set()
    for cand in agreed:  # first pass: every pick must add an emotion or a target not covered yet
        if len(picked) < args.n and (cand[1] not in seen_e or cand[2] not in seen_t):
            picked.append(cand)
            seen_e.add(cand[1])
            seen_t.add(cand[2])
    rest = [c for c in agreed if c not in picked]
    posts_first = sum(c[0]["is_post"] for c in picked) < len(picked) / 2
    rest.sort(key=lambda c: c[0]["is_post"] != posts_first)  # fill with the under-represented kind first
    picked += rest[: max(0, args.n - len(picked))]
    picked.sort(key=lambda c: pos[item_id(c[0]["row"])])

    out = Path(args.out)
    if out.exists() and not args.force:
        sys.exit(f"{out} exists; pass --force to overwrite it (your hand edits would be lost)")
    examples = [{"id": item_id(it["row"]), "source": f"batch_{args.batch} #{pos[item_id(it['row'])]}/{len(queue)}",
                 "kind": "post" if it["is_post"] else "comment", "input": render_item(it),
                 "emotion": emo, "emotional_target": tgt, "rationale": ""}
                for it, emo, tgt in picked]
    out.write_text(json.dumps(examples, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(examples)} examples -> {out}")
    for dim in ("emotion", "emotional_target"):
        got = sorted({ex[dim] for ex in examples})
        print(f"  {dim} covered: {len(got)} {got}")


if __name__ == "__main__":
    main()
