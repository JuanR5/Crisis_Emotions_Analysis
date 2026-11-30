"""Build labelling batches of whole Reddit threads from the raw JSON dumps.

Examples:
    python3 organize_data.py --batch 2 --items 100 --seed 42 --csv
    python3 organize_data.py --batch 3 --items 200 --seed 7 --subreddit COVID19_support
    python3 organize_data.py --batch 2 --export-csv     # CSVs from an existing batch_2.json (labels included)

A batch = random posts (seeded) + every comment under them, totalling exactly --items
elements (posts + comments). Output: data/organized/batch_N.json (+ posts_N.csv / comments_N.csv).
Posts already used in earlier batches are never sampled again.
"""
import argparse
import csv
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
RAW_DIR = HERE / "data" / "raw"
OUT_DIR = HERE / "data" / "organized"

GONE = {"", "[removed]", "[deleted]"}
BOTS = {"AutoModerator"}

POST_FIELDS = ["post_id", "subreddit", "created_utc", "author", "title", "text", "n_comments",
               "emotion", "emotional_target"]
COMMENT_FIELDS = ["comment_id", "post_id", "subreddit", "depth", "parent_id", "parent_type", "created_utc",
                  "author", "text", "emotion", "emotional_target"]


# ---------------------------------------------------------------- loading + filtering

def load_json_dir(folder):
    for f in sorted(folder.glob("*.json")):
        with open(f, encoding="utf-8") as fh:
            yield from json.load(fh)


def load_subreddit(raw, sub, min_title_words, stats):
    """Return kept posts {id: post} and kept comments grouped by effective parent key ('t3_x' / 't1_x')."""
    posts, n_posts = {}, 0
    for p in load_json_dir(raw / f"{sub}.submissions"):
        n_posts += 1
        body = (p.get("selftext") or "").strip()
        title = (p.get("title") or "").strip()
        if body in GONE:
            if len(title.split()) < min_title_words:
                continue
            body = ""  # full message is in the title
        posts[p["id"]] = {"post_id": p["id"], "subreddit": sub, "created_utc": p["created_utc"],
                          "author": p.get("author", ""), "title": title, "text": body,
                          "emotion": "", "emotional_target": ""}

    kept, dropped_parent, n_comments = [], {}, 0
    for c in load_json_dir(raw / f"{sub}.comments"):
        n_comments += 1
        if c.get("author") in BOTS or (c.get("body") or "").strip() in GONE:
            dropped_parent[c["id"]] = c["parent_id"]
        else:
            kept.append(c)

    children = {}
    for c in kept:
        key, seen = c["parent_id"], set()
        while key.startswith("t1_") and key[3:] in dropped_parent and key not in seen:  # skip removed ancestors
            seen.add(key)
            key = dropped_parent[key[3:]]
        children.setdefault(key, []).append(c)
    for lst in children.values():
        lst.sort(key=lambda c: c["created_utc"])

    stats[sub] = {"posts_raw": n_posts, "posts_kept": len(posts),
                  "comments_raw": n_comments, "comments_kept": len(kept)}
    return posts, children


def count_thread(children, post_id):
    n, stack = 0, [f"t3_{post_id}"]
    while stack:
        kids = children.get(stack.pop(), [])
        n += len(kids)
        stack.extend(f"t1_{c['id']}" for c in kids)
    return n


def build_comments(children, key, sub):
    out = []
    for c in children.get(key, []):
        pid = c["parent_id"]
        out.append({"comment_id": c["id"], "parent_id": pid[3:],
                    "parent_type": {"t3_": "post", "t1_": "comment"}.get(pid[:3], ""),
                    "author": c.get("author", ""), "created_utc": c["created_utc"], "text": c["body"].strip(),
                    "emotion": "", "emotional_target": "",
                    "replies": build_comments(children, f"t1_{c['id']}", sub)})
    return out


# ---------------------------------------------------------------- batches

def used_post_ids(out_dir, skip_batch):
    """Post ids already in other batches (batch_N.json or posts_N.csv)."""
    used = set()
    for p in out_dir.glob("*_*.*"):
        m = re.fullmatch(r"(batch|posts)_(\d+)\.(json|csv)", p.name)
        if not m or int(m.group(2)) == skip_batch:
            continue
        if m.group(3) == "json":
            used.update(t["post_id"] for t in json.loads(p.read_text(encoding="utf-8")).get("threads", []))
        else:
            with open(p, encoding="utf-8-sig", newline="") as f:
                used.update(r["post_id"] for r in csv.DictReader(f, delimiter=";"))
    return used


def walk(comments, depth=1):
    for c in comments:
        yield c, depth
        yield from walk(c["replies"], depth + 1)


def export_csv(doc, out_dir, batch):
    posts, comments = [], []
    for t in doc["threads"]:
        flat = list(walk(t["comments"]))
        posts.append({**t, "n_comments": len(flat)})
        comments += [{**c, "post_id": t["post_id"], "subreddit": t["subreddit"], "depth": d} for c, d in flat]
    for name, fields, rows in ((f"posts_{batch}.csv", POST_FIELDS, posts),
                               (f"comments_{batch}.csv", COMMENT_FIELDS, comments)):
        with open(out_dir / name, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, delimiter=";", extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    print(f"CSV written: {out_dir / f'posts_{batch}.csv'}, {out_dir / f'comments_{batch}.csv'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", type=int, required=True, help="batch number N -> batch_N.json")
    ap.add_argument("--items", type=int, default=100, help="total posts + comments in the batch (default 100)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--subreddit", nargs="+", help="default: every subreddit found in --raw")
    ap.add_argument("--max-comments", type=int, default=50, help="skip threads with more comments (default 50)")
    ap.add_argument("--min-comments", type=int, default=1, help="skip threads with fewer comments (default 1)")
    ap.add_argument("--min-title-words", type=int, default=5,
                    help="keep a post without body text only if its title has at least this many words (default 5)")
    ap.add_argument("--csv", action="store_true", help="also write posts_N.csv / comments_N.csv")
    ap.add_argument("--export-csv", action="store_true", help="only export CSVs from an existing batch_N.json")
    ap.add_argument("--force", action="store_true", help="overwrite an existing batch_N.json (loses its labels)")
    ap.add_argument("--raw", type=Path, default=RAW_DIR)
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    args = ap.parse_args()

    out_json = args.out / f"batch_{args.batch}.json"
    if args.export_csv:
        if not out_json.exists():
            sys.exit(f"{out_json} does not exist.")
        export_csv(json.loads(out_json.read_text(encoding="utf-8")), args.out, args.batch)
        return
    if out_json.exists() and not args.force:
        sys.exit(f"{out_json} already exists (it may contain labels). Use another --batch, or --force.")

    subs = args.subreddit or sorted(p.name.removesuffix(".submissions") for p in args.raw.glob("*.submissions"))
    if not subs:
        sys.exit(f"No <subreddit>.submissions folders found in {args.raw}")
    used = used_post_ids(args.out, args.batch) if args.out.exists() else set()

    stats, pool, sources = {}, [], {}
    for sub in subs:
        print(f"loading {sub} ...")
        posts, children = load_subreddit(args.raw, sub, args.min_title_words, stats)
        sources[sub] = (posts, children)
        for pid in sorted(posts):
            if pid in used:
                continue
            n = count_thread(children, pid)
            if args.min_comments <= n <= args.max_comments:
                pool.append((sub, pid, n))

    random.Random(args.seed).shuffle(pool)
    chosen, total = [], 0
    for sub, pid, n in pool:
        if total + 1 + n <= args.items:
            chosen.append((sub, pid))
            total += 1 + n
            if total == args.items:
                break
    if total < args.items:
        print(f"warning: only {total} of {args.items} items could be filled")

    threads = []
    for sub, pid in chosen:
        posts, children = sources[sub]
        threads.append({**posts[pid], "comments": build_comments(children, f"t3_{pid}", sub)})

    doc = {"batch": args.batch, "seed": args.seed, "items": total, "subreddits": subs,
           "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "filters": {"max_comments": args.max_comments, "min_comments": args.min_comments,
                       "min_title_words": args.min_title_words, "dropped_comment_authors": sorted(BOTS),
                       "dropped_texts": sorted(GONE - {""}) + ["empty"],
                       "excluded_posts_from_other_batches": len(used)},
           "threads": threads}
    args.out.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")

    for sub, s in stats.items():
        print(f"{sub}: posts {s['posts_kept']}/{s['posts_raw']} kept, comments {s['comments_kept']}/{s['comments_raw']} kept")
    n_comments = total - len(threads)
    print(f"eligible threads: {len(pool)}  |  batch {args.batch}: {len(threads)} posts + {n_comments} comments "
          f"= {total} items  ->  {out_json}")
    if args.csv:
        export_csv(doc, args.out, args.batch)


if __name__ == "__main__":
    main()
