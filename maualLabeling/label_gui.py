"""Simple GUI to hand-label posts and comments with an emotion and an emotional target.

Usage:
    python3 label_gui.py                 # latest batch in data/organized/
    python3 label_gui.py 2               # batch 2: batch_2.json (or posts_2.csv + comments_2.csv)
    python3 label_gui.py 2_3             # evaluator 3's copy batch_2_3.json (created, unlabelled, if missing)
    python3 label_gui.py path/to/file    # a batch_N.json, or one or more CSV files

Order: each post followed by its comments (replies right after the comment they answer),
then orphan comments (parent not in the data), grouped by parent.
Labels are picked with one click in the lists on the right and written back into the same
file(s) every time you move to another item. "☰ Go to item" (top right) jumps to any item.
An item counts as labelled when both the emotion and the target are set.
Shortcuts: Ctrl+Enter = save & next, Ctrl+Left / Ctrl+Right = previous / next.
"""
import csv
import json
import os
import re
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

HERE = Path(__file__).parent
ORGANIZED = HERE / "data" / "organized"

EMOTIONS = ["anxiety", "fear", "sadness", "annoyed", "anger", "embarrassment", "guilt", "confusion",
            "sympathy", "gratitude", "pride", "hopeful", "satisfied", "neutral"]
TARGETS = ["Crisis severity", "Public Entities", "Private entities",
           "Front line workers", "Victims", "Individual coping strategies", "Crisis Individual Impact",
           "The original poster (OP)", "Other commenters", "The platform", "No target"]

PROGRESS_MESSAGES = [(0.34, "Good work"), (0.67, "Keep going"), (1.0, "Almost there")]  # 100% -> "Well Done!"


class CsvFile:
    def __init__(self, path):
        self.path = Path(path)
        with open(self.path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter=";")
            self.fields = list(reader.fieldnames)
            self.rows = list(reader)
        for col in ("emotion", "emotional_target"):
            if col not in self.fields:
                self.fields.append(col)
        self.is_post = "title" in self.fields

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=self.fields, delimiter=";")
            w.writeheader()
            w.writerows(self.rows)
        os.replace(tmp, self.path)


class JsonBatch:
    """A batch_N.json written by organize_data.py: threads -> comments -> replies."""

    def __init__(self, path):
        self.path = Path(path)
        self.doc = json.loads(self.path.read_text(encoding="utf-8"))

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.doc, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)


def build_json_queue(batch):
    """Post, then its comment tree depth-first (replies right after their parent), per thread."""
    queue, threads = [], batch.doc.get("threads", [])

    def walk(comments, post, parent, section, depth):
        for c in comments:
            queue.append({"file": batch, "row": c, "is_post": False, "section": section, "depth": depth,
                          "root_post": post, "parent_comment": parent})
            walk(c.get("replies", []), post, c, section, depth + 1)

    for k, t in enumerate(threads, start=1):
        section = f"Thread {k}/{len(threads)}"
        queue.append({"file": batch, "row": t, "is_post": True, "section": section, "depth": 0,
                      "root_post": None, "parent_comment": None})
        walk(t.get("comments", []), t, None, section, 1)
    return queue


def is_labelled(row):
    return bool(row.get("emotion") and row.get("emotional_target"))


def _ts(row):
    try:
        return float(row.get("created_utc") or 0)
    except ValueError:
        return 0.0


def build_queue(files):
    """Order items as: post, its comment tree, next post, ..., then orphan comment groups."""
    posts = [(f, r) for f in files if f.is_post for r in f.rows]
    comments = [(f, r) for f in files if not f.is_post for r in f.rows]
    post_by_id = {r.get("post_id"): r for _, r in posts}
    com_by_id = {r.get("comment_id"): r for _, r in comments}

    def parent_key(r):
        return r.get("parent_type", ""), r.get("parent_id", "")

    def parent_exists(key):
        return key[1] in (post_by_id if key[0] == "post" else com_by_id if key[0] == "comment" else {})

    children = {}
    for f, r in sorted(comments, key=lambda x: _ts(x[1])):
        children.setdefault(parent_key(r), []).append((f, r))

    def context(r):
        """Root post (if reachable) and direct parent comment (if in data) of a comment."""
        parent_comment = com_by_id.get(r.get("parent_id")) if r.get("parent_type") == "comment" else None
        node, seen = r, set()
        while node.get("parent_type") == "comment" and node.get("parent_id") in com_by_id \
                and node.get("parent_id") not in seen:
            seen.add(node["parent_id"])
            node = com_by_id[node["parent_id"]]
        root = post_by_id.get(node.get("parent_id")) if node.get("parent_type") == "post" else None
        return root, parent_comment

    queue, placed = [], set()

    def add_comment(f, r, section, depth):
        placed.add(r.get("comment_id"))
        root, parent_comment = context(r)
        queue.append({"file": f, "row": r, "is_post": False, "section": section, "depth": depth,
                      "root_post": root, "parent_comment": parent_comment})

    def walk(key, section, depth):
        for f, r in children.get(key, []):
            if r.get("comment_id") in placed:
                continue
            add_comment(f, r, section, depth)
            walk(("comment", r.get("comment_id")), section, depth + 1)

    for k, (f, p) in enumerate(posts, start=1):
        section = f"Thread {k}/{len(posts)}"
        queue.append({"file": f, "row": p, "is_post": True, "section": section, "depth": 0,
                      "root_post": None, "parent_comment": None})
        walk(("post", p.get("post_id")), section, 1)

    for f, r in comments:  # orphans, grouped by their (missing) parent
        if r.get("comment_id") not in placed and not parent_exists(parent_key(r)):
            walk(parent_key(r), "Orphans", 1)

    for f, r in comments:  # anything left (e.g. reply cycles), so nothing is lost
        if r.get("comment_id") not in placed:
            add_comment(f, r, "Other", 1)
    return queue


def one_line(text, n):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1] + "…"


class LabelApp:
    def __init__(self, root, items):
        self.root = root
        self.items = items
        if not self.items:
            raise SystemExit("No rows to label.")
        self.pos = {id(it["row"]): i for i, it in enumerate(items)}
        self.idx = next((i for i, it in enumerate(self.items) if not is_labelled(it["row"])), 0)
        self.show_ctx = False
        self.popup = None
        self.emotion, self.target = tk.StringVar(), tk.StringVar()
        self.auto = tk.BooleanVar(value=False)

        root.title("Emotion labelling")
        root.geometry("1150x800")
        root.minsize(900, 600)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        # --- top bar: header (left), go-to-item button (right)
        top = ttk.Frame(root)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 4))
        top.columnconfigure(0, weight=1)
        self.header = ttk.Label(top, font=("TkDefaultFont", 10))
        self.header.grid(row=0, column=0, sticky="w")
        self.jump_btn = ttk.Button(top, command=self.toggle_jump)
        self.jump_btn.grid(row=0, column=1, sticky="e")

        # --- left: the item and its context
        left = ttk.Frame(root)
        left.grid(row=1, column=0, sticky="nsew", padx=(10, 6))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(1, weight=1)
        self.title = ttk.Label(left, font=("TkDefaultFont", 13, "bold"), wraplength=760, justify="left")
        self.title.grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.text = self._text_box(left, row=1)
        self.parent = ttk.Label(left, foreground="gray", wraplength=760, justify="left")
        self.parent.grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.ctx_button = ttk.Button(left, command=self.toggle_context)
        self.ctx_button.grid(row=3, column=0, sticky="w", pady=(4, 0))
        self.ctx_text = self._text_box(left, row=4, height=8, background="#f4f4f4")
        self.ctx_frame = self.ctx_text.master
        self.ctx_text.tag_configure("bold", font=("TkDefaultFont", 11, "bold"))

        # --- right: one-click label lists + navigation
        right = ttk.Frame(root)
        right.grid(row=1, column=1, sticky="ns", padx=(6, 10))
        self.emo_list, self.emo_note = self._label_list(right, 0, "Emotion", EMOTIONS, self.emotion, 16)
        self.tgt_list, self.tgt_note = self._label_list(right, 1, "Emotional target", TARGETS, self.target, 27)
        ttk.Checkbutton(right, text="Auto-advance when both are set", variable=self.auto).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(10, 6))
        nav = ttk.Frame(right)
        nav.grid(row=4, column=0, columnspan=2, sticky="ew")
        nav.columnconfigure((0, 1), weight=1)
        ttk.Button(nav, text="◀ Previous", command=lambda: self.go(self.idx - 1)).grid(
            row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(nav, text="Save & Next ▶", command=lambda: self.go(self.idx + 1)).grid(
            row=0, column=1, sticky="ew", padx=(3, 0))
        ttk.Button(nav, text="Next unlabelled", command=self.next_unlabelled).grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        # --- bottom: centred progress bar with message inside
        self.progress = tk.Canvas(root, height=26, width=600, highlightthickness=0)
        self.progress.grid(row=2, column=0, columnspan=2, pady=(8, 12))
        root.bind("<Configure>", self._on_resize)

        root.bind("<Control-Return>", lambda e: self.go(self.idx + 1))
        root.bind("<Control-Right>", lambda e: self.go(self.idx + 1))
        root.bind("<Control-Left>", lambda e: self.go(self.idx - 1))
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.show()

    # ------------------------------------------------------------ widgets

    def _text_box(self, parent, row, height=None, background=None):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        text = tk.Text(frame, wrap="word", font=("TkDefaultFont", 11), padx=8, pady=8, height=height or 10)
        if background:
            text.configure(background=background)
        scroll = ttk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        return text

    def _label_list(self, parent, col, title, values, var, width):
        """One-click single-choice list; the two lists sit side by side in the right column."""
        pad = (0, 6) if col == 0 else (6, 0)
        head = ttk.Frame(parent)
        head.grid(row=0, column=col, sticky="ew", padx=pad, pady=(0, 2))
        ttk.Label(head, text=title, font=("TkDefaultFont", 11, "bold")).pack(side="left")
        lb = tk.Listbox(parent, height=len(values), selectmode="browse", exportselection=False,
                        activestyle="none", font=("TkDefaultFont", 11), width=width,
                        selectbackground="#4c72b0", selectforeground="white")
        for v in values:
            lb.insert("end", v)
        lb.grid(row=1, column=col, sticky="new", padx=pad)
        note = ttk.Label(parent, foreground="gray", wraplength=width * 8)
        note.grid(row=2, column=col, sticky="nw", padx=pad)
        ttk.Button(head, text="clear", width=6,
                   command=lambda: (var.set(""), self._sync_list(lb, note, values, ""))).pack(side="right")
        lb.bind("<<ListboxSelect>>", lambda e: self._on_pick(lb, note, values, var))
        return lb, note

    @staticmethod
    def _sync_list(lb, note, values, value):
        lb.selection_clear(0, "end")
        if value in values:
            i = values.index(value)
            lb.selection_set(i)
            lb.see(i)
            note.config(text="")
        else:
            note.config(text=f"current: {value} (not in list)" if value else "")

    def _on_pick(self, lb, note, values, var):
        sel = lb.curselection()
        if not sel:
            return
        var.set(values[sel[0]])
        note.config(text="")
        if self.auto.get() and self.emotion.get() and self.target.get():
            idx = self.idx
            self.root.after(300, lambda: self.idx == idx and self.go(idx + 1))

    @staticmethod
    def _fill(widget, parts):
        """parts: list of (text, tag-or-None)."""
        widget.config(state="normal")
        widget.delete("1.0", "end")
        for s, tag in parts:
            widget.insert("end", s, tag or ())
        widget.config(state="disabled")

    # ------------------------------------------------------------ progress bar

    def _on_resize(self, event):
        if event.widget is self.root:
            width = max(300, int(event.width * 0.6))
            if width != int(self.progress.cget("width")):
                self.progress.config(width=width)
                self._draw_progress()

    def _draw_progress(self):
        c, n = self.progress, len(self.items)
        done = sum(is_labelled(it["row"]) for it in self.items)
        frac = done / n
        msg = "Well Done!" if done == n else next(m for limit, m in PROGRESS_MESSAGES if frac < limit)
        w, h = int(c.cget("width")), int(c.cget("height"))
        c.delete("all")
        c.create_rectangle(0, 0, w - 1, h - 1, fill="#e9e9e9", outline="#bdbdbd")
        if done:
            c.create_rectangle(1, 1, max(2, (w - 1) * frac), h - 2, fill="#66bb6a", outline="")
        c.create_text(w / 2, h / 2, text=f"{msg}  ·  {done}/{n} labelled ({frac:.0%})",
                      font=("TkDefaultFont", 10, "bold"))

    # ------------------------------------------------------------ go-to-item pop-up

    def ref(self, row):
        """'#N/total' position of a row in this sample, for cross-references."""
        i = self.pos.get(id(row))
        return f"#{i + 1}/{len(self.items)}" if i is not None else ""

    def _jump_text(self, i, item):
        n, row = len(self.items), item["row"]
        mark = "✓" if is_labelled(row) else "·"
        if item["is_post"]:
            what = f"POST {row.get('post_id', '')} · {one_line(row.get('title'), 55)}"
        else:
            what = "   " * (item.get("depth", 1) - 1) + f"↳ {row.get('comment_id', '')} · {one_line(row.get('text'), 50)}"
        return f"{i + 1:>{len(str(n))}}/{n}  {mark}  {what}"

    def toggle_jump(self):
        if self.popup is not None:
            self.close_jump()
            return
        top = self.popup = tk.Toplevel(self.root)
        top.title("Go to item")
        top.transient(self.root)
        lb = tk.Listbox(top, width=90, height=min(25, len(self.items)), activestyle="none",
                        font=("TkFixedFont", 10), exportselection=False)
        scroll = ttk.Scrollbar(top, command=lb.yview)
        lb.configure(yscrollcommand=scroll.set)
        lb.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        top.columnconfigure(0, weight=1)
        top.rowconfigure(0, weight=1)
        for i, it in enumerate(self.items):
            lb.insert("end", self._jump_text(i, it))
            if it["is_post"]:
                lb.itemconfig(i, background="#e8f0fe")
        lb.selection_set(self.idx)
        lb.see(self.idx)

        def pick(_event=None):
            sel = lb.curselection()
            if sel:
                self.close_jump()
                self.go(sel[0])

        lb.bind("<ButtonRelease-1>", pick)
        lb.bind("<Return>", pick)
        top.bind("<Escape>", lambda e: self.close_jump())
        top.protocol("WM_DELETE_WINDOW", self.close_jump)
        self.root.update_idletasks()
        x = self.jump_btn.winfo_rootx() + self.jump_btn.winfo_width() - top.winfo_reqwidth()
        y = self.jump_btn.winfo_rooty() + self.jump_btn.winfo_height() + 2
        top.geometry(f"+{max(0, x)}+{y}")
        self.jump_list = lb
        lb.focus_set()
        self._update_jump_button()

    def close_jump(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None
        self._update_jump_button()

    def _update_jump_button(self):
        arrow = "▴" if self.popup is not None else "▾"
        self.jump_btn.config(text=f"☰ Go to item   {self.idx + 1}/{len(self.items)} {arrow}")

    # ------------------------------------------------------------ show / store

    def store(self):
        """Copy the selected labels into the current row and save its file if anything changed."""
        item = self.items[self.idx]
        row = item["row"]
        new = {"emotion": self.emotion.get(), "emotional_target": self.target.get()}
        if any(row.get(k, "") != v for k, v in new.items()):
            row.update(new)
            item["file"].save()

    def show(self):
        item = self.items[self.idx]
        row, is_post = item["row"], item["is_post"]
        kind = "POST" if is_post else "COMMENT"
        rid = row.get("post_id") if is_post else row.get("comment_id")
        sub = f"r/{row['subreddit']}   ·   " if row.get("subreddit") else ""
        self.header.config(text=f"{item['section']}   ·   {sub}{kind}   ·   {self.idx + 1}/{len(self.items)}"
                                f"   ·   id {rid}")

        if is_post:
            self.title.config(text=row.get("title", ""))
            self.title.grid()
            for w in (self.parent, self.ctx_button, self.ctx_frame):
                w.grid_remove()
        else:
            self.title.grid_remove()
            self.parent.config(text=self._reply_line(item))
            self.parent.grid()
            self._show_context(item)

        empty = "(no body text – the message is in the title)" if is_post else "(no text)"
        self._fill(self.text, [(row.get("text") or empty, None)])
        self.emotion.set(row.get("emotion", ""))
        self.target.set(row.get("emotional_target", ""))
        self._sync_list(self.emo_list, self.emo_note, EMOTIONS, self.emotion.get())
        self._sync_list(self.tgt_list, self.tgt_note, TARGETS, self.target.get())
        self._update_jump_button()
        self._draw_progress()

    def _reply_line(self, item):
        ptype, pid = item["row"].get("parent_type", ""), item["row"].get("parent_id", "")
        post, parent = item["root_post"], item["parent_comment"]
        if parent is not None:
            return f"↳ reply to comment {parent.get('comment_id')} ({self.ref(parent)}): {one_line(parent.get('text'), 80)}"
        if post is not None and ptype == "post" and post.get("post_id") == pid:
            return f"↳ reply to post ({self.ref(post)}): {one_line(post.get('title'), 90)}"
        if post is not None:  # its direct parent was a removed/deleted comment
            return f"↳ reply to a removed comment in post ({self.ref(post)}): {one_line(post.get('title'), 70)}"
        prefix = {"post": "t3_", "comment": "t1_"}.get(ptype, "")
        return f"↳ parent not in data: {prefix}{pid}"

    def _show_context(self, item):
        post, parent_comment = item["root_post"], item["parent_comment"]
        self.ctx_button.grid()
        if post is None and parent_comment is None:
            self.ctx_button.config(text="Original post not in data", state="disabled")
            self.ctx_frame.grid_remove()
            return
        what = "original post" if post is not None else "parent comment"
        arrow, verb = ("▼", "Hide") if self.show_ctx else ("▶", "Show")
        self.ctx_button.config(text=f"{arrow} {verb} {what}", state="normal")
        if not self.show_ctx:
            self.ctx_frame.grid_remove()
            return
        parts = []
        if post is not None:
            parts += [(f"Original post {self.ref(post)}\n", "bold"), (post.get("title", "") + "\n\n", "bold"),
                      (post.get("text") or "(no text)", None)]
        else:
            parts += [("(original post not in data)", None)]
        if parent_comment is not None:
            heading = f"\n\n— Replying to comment {parent_comment.get('comment_id')} ({self.ref(parent_comment)}) —\n"
            parts += [(heading, "bold"),
                      (parent_comment.get("text") or "(no text)", None)]
        self._fill(self.ctx_text, parts)
        self.ctx_frame.grid()

    def toggle_context(self):
        self.show_ctx = not self.show_ctx
        self._show_context(self.items[self.idx])

    # ------------------------------------------------------------ navigation

    def go(self, new_idx):
        self.store()
        if 0 <= new_idx < len(self.items):
            self.idx = new_idx
        elif new_idx >= len(self.items):
            messagebox.showinfo("Done", "That was the last item. Labels are saved.")
        self.show()

    def next_unlabelled(self):
        self.store()
        n = len(self.items)
        for step in range(1, n + 1):
            i = (self.idx + step) % n
            if not is_labelled(self.items[i]["row"]):
                self.idx = i
                break
        else:
            messagebox.showinfo("Done", "Everything is labelled.")
        self.show()

    def on_close(self):
        self.store()
        self.root.destroy()


def resolve_paths(args):
    """No args -> latest batch; 'N' -> batch_N.json, else posts_N.csv + comments_N.csv; else paths."""
    if not args:
        nums = [int(m.group(2)) for p in ORGANIZED.glob("*_*.*")
                if (m := re.fullmatch(r"(batch|posts)_(\d+)\.(json|csv)", p.name))]
        if not nums:
            raise SystemExit(f"No batches in {ORGANIZED}. Run organize_data.py first.")
        args = [str(max(nums))]
    if len(args) == 1 and args[0].isdigit():
        n = args[0]
        if (ORGANIZED / f"batch_{n}.json").exists():
            return [ORGANIZED / f"batch_{n}.json"]
        return [ORGANIZED / f"posts_{n}.csv", ORGANIZED / f"comments_{n}.csv"]
    if len(args) == 1 and (m := re.fullmatch(r"(\d+)_(\w+)", args[0])):
        return [evaluator_copy(m.group(1), m.group(2))]
    return [Path(a) for a in args]


def evaluator_copy(batch, evaluator):
    """batch_N_n.json for one evaluator; created from batch_N.json with all labels cleared if missing."""
    path = ORGANIZED / f"batch_{batch}_{evaluator}.json"
    if not path.exists():
        base = ORGANIZED / f"batch_{batch}.json"
        if not base.exists():
            raise SystemExit(f"Not found: {base}\nRun organize_data.py --batch {batch} first.")
        doc = json.loads(base.read_text(encoding="utf-8"))
        stack = list(doc.get("threads", []))
        while stack:
            row = stack.pop()
            row["emotion"] = row["emotional_target"] = ""
            stack.extend(row.get("comments", []) + row.get("replies", []))
        doc["evaluator"] = evaluator
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"created {path.name} from {base.name} (labels cleared)")
    return path


def load_queue(paths):
    missing = [p for p in paths if not p.exists()]
    if missing:
        raise SystemExit(f"Not found: {', '.join(map(str, missing))}\nRun organize_data.py first.")
    if len(paths) == 1 and paths[0].suffix == ".json":
        return build_json_queue(JsonBatch(paths[0]))
    return build_queue([CsvFile(p) for p in paths])


def main():
    paths = resolve_paths(sys.argv[1:])
    print("labelling:", ", ".join(map(str, paths)))
    root = tk.Tk()
    LabelApp(root, load_queue(paths))
    root.mainloop()


if __name__ == "__main__":
    main()
