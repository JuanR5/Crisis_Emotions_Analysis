"""Organize sentence-split Reddit CSVs into one row per post / comment.

Usage:
    python3 organize_data.py                      # default: the coding schema test file
    python3 organize_data.py file1.csv file2.csv  # several files; links resolve across them

Writes posts.csv, comments.csv and threads.json to data/organized/.
"""
import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
DEFAULT_INPUT = HERE / "data" / "coding schema_test_20261127(Sheet1).csv"
OUT_DIR = HERE / "data" / "organized"

# Column layouts used when a file has no header row.
POST_COLS = ["created_utc", "title", "id", "author", "selftext", "Original_ID", "Sentence_ID", "Sentence", "Emotion", "Emotional_Target"]
COMMENT_COLS = ["id", "body", "parent_id", "author", "created_utc", "Original_ID", "Sentence_ID", "Sentence", "Emotion", "Emotional_Target"]

POST_FIELDS = ["post_id", "original_id", "created_utc", "author", "title", "text", "emotion", "emotional_target"]
COMMENT_FIELDS = ["comment_id", "original_id", "created_utc", "author", "parent_id", "parent_type",
                  "post_id", "parent_in_data", "text", "emotion", "emotional_target"]


def read_rows(path):
    """Yield each row as a dict, handling encoding, header / no header and mixed layouts."""
    for enc in ("utf-8-sig", "cp1252"):
        try:
            with open(path, encoding=enc, newline="") as f:
                rows = list(csv.reader(f, delimiter=";"))
            break
        except UnicodeDecodeError:
            continue
    header = rows[0] if rows and "Sentence_ID" in rows[0] else None
    for i, row in enumerate(rows[1:] if header else rows, start=2 if header else 1):
        if not any(c.strip() for c in row):
            continue
        if header:
            cols = header
        else:  # post rows start with a numeric timestamp, comment rows with an id
            cols = POST_COLS if row[0].strip().isdigit() else COMMENT_COLS
        if len(row) < 8:
            print(f"  skipped malformed row {i} in {Path(path).name}: {len(row)} columns")
            continue
        yield dict(zip(cols, row))


def add_label(rec, key, value):
    """Collect unique, non-empty labels in order."""
    value = (value or "").strip()
    if value and value not in rec[key]:
        rec[key].append(value)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", default=[DEFAULT_INPUT])
    ap.add_argument("-o", "--out", default=OUT_DIR, type=Path)
    args = ap.parse_args()

    posts, comments = {}, {}
    for path in args.files:
        for r in read_rows(path):
            is_post = "selftext" in r
            store = posts if is_post else comments
            rid = r["id"].strip()
            if rid not in store:
                if is_post:
                    store[rid] = {"post_id": rid, "original_id": r["Original_ID"], "created_utc": r["created_utc"],
                                  "author": r["author"], "title": r["title"], "text": r["selftext"]}
                else:
                    pid = r["parent_id"].strip()
                    store[rid] = {"comment_id": rid, "original_id": r["Original_ID"], "created_utc": r["created_utc"],
                                  "author": r["author"], "parent_id": pid[3:],
                                  "parent_type": {"t3_": "post", "t1_": "comment"}.get(pid[:3], ""),
                                  "text": r["body"]}
                store[rid]["emotion"], store[rid]["emotional_target"] = [], []
            add_label(store[rid], "emotion", r.get("Emotion"))
            add_label(store[rid], "emotional_target", r.get("Emotional_Target"))

    # Resolve each comment's post by walking up parents that exist in the data.
    for c in comments.values():
        node, seen = c, set()
        while node["parent_type"] == "comment" and node["parent_id"] in comments and node["parent_id"] not in seen:
            seen.add(node["parent_id"])
            node = comments[node["parent_id"]]
        c["post_id"] = node["parent_id"] if node["parent_type"] == "post" and node["parent_id"] in posts else ""
        c["parent_in_data"] = (c["parent_id"] in posts) if c["parent_type"] == "post" else (c["parent_id"] in comments)

    for rec in [*posts.values(), *comments.values()]:
        rec["emotion"] = " | ".join(rec["emotion"])
        rec["emotional_target"] = " | ".join(rec["emotional_target"])

    args.out.mkdir(parents=True, exist_ok=True)
    sorted_comments = sorted(comments.values(), key=lambda c: (c["post_id"] or "~", c["parent_id"], c["created_utc"]))
    for name, fields, recs in (("posts.csv", POST_FIELDS, posts.values()), ("comments.csv", COMMENT_FIELDS, sorted_comments)):
        with open(args.out / name, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, delimiter=";")
            w.writeheader()
            w.writerows(recs)

    # threads.json: posts with nested comment trees, plus orphans grouped by missing parent.
    children = {}
    for c in sorted_comments:
        children.setdefault(c["parent_id"], []).append(c)

    def tree(c):
        return {**c, "replies": [tree(r) for r in children.get(c["comment_id"], [])]}

    threads = {
        "posts": [{**p, "comments": [tree(c) for c in children.get(p["post_id"], []) if c["parent_type"] == "post"]}
                  for p in posts.values()],
        "orphan_comments": {},
    }
    for c in sorted_comments:
        if not c["parent_in_data"]:
            threads["orphan_comments"].setdefault(c["parent_id"], []).append(tree(c))
    with open(args.out / "threads.json", "w", encoding="utf-8") as f:
        json.dump(threads, f, ensure_ascii=False, indent=2)

    linked = sum(bool(c["post_id"]) for c in comments.values())
    orphans = sum(not c["parent_in_data"] for c in comments.values())
    print(f"posts: {len(posts)}  comments: {len(comments)}  "
          f"linked to a post: {linked}  orphaned (parent not in data): {orphans}")
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
