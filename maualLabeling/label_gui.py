"""Simple GUI to hand-label posts and comments with an emotion and an emotional target.

Usage:
    python3 label_gui.py               # labels data/organized/posts.csv, then comments.csv
    python3 label_gui.py some_file.csv # labels just that file

Labels are written back into the same CSV(s) every time you move to another item.
Shortcuts: Ctrl+Enter = save & next, Ctrl+Left / Ctrl+Right = previous / next.
"""
import csv
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

HERE = Path(__file__).parent
DEFAULT_FILES = [HERE / "data" / "organized" / "posts.csv", HERE / "data" / "organized" / "comments.csv"]

EMOTIONS = ["anxiety", "fear", "sadness", "annoyed", "anger", "embarrassment", "guilt", "confusion",
            "sympathy", "gratitude", "pride", "hopeful", "satisfied"]
TARGETS = ["Crisis severity", "Blamed actors", "Government crisis management", "Official information", "Heroes",
           "Victims", "The self", "The original poster (OP)", "Other commenters", "The platform"]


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


def is_labelled(row):
    return bool(row.get("emotion") or row.get("emotional_target"))


class LabelApp:
    def __init__(self, root, files):
        self.root = root
        self.files = files
        self.items = [(f, row) for f in files for row in f.rows]
        if not self.items:
            raise SystemExit("No rows to label.")
        self.idx = next((i for i, (_, r) in enumerate(self.items) if not is_labelled(r)), 0)

        root.title("Emotion labelling")
        root.geometry("900x650")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)

        self.header = ttk.Label(root, font=("TkDefaultFont", 10))
        self.header.grid(row=0, column=0, sticky="w", padx=10, pady=(10, 0))

        self.title = ttk.Label(root, font=("TkDefaultFont", 13, "bold"), wraplength=860, justify="left")
        self.title.grid(row=1, column=0, sticky="w", padx=10, pady=5)

        text_frame = ttk.Frame(root)
        text_frame.grid(row=2, column=0, sticky="nsew", padx=10)
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        self.text = tk.Text(text_frame, wrap="word", font=("TkDefaultFont", 11), padx=8, pady=8)
        scroll = ttk.Scrollbar(text_frame, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.parent = ttk.Label(root, foreground="gray")
        self.parent.grid(row=3, column=0, sticky="w", padx=10, pady=(4, 0))

        form = ttk.Frame(root)
        form.grid(row=4, column=0, sticky="w", padx=10, pady=10)
        self.emotion = tk.StringVar()
        self.target = tk.StringVar()
        ttk.Label(form, text="Emotion:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Combobox(form, textvariable=self.emotion, values=[""] + EMOTIONS, state="readonly",
                     width=25).grid(row=0, column=1, padx=(0, 20))
        ttk.Label(form, text="Emotional target:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        ttk.Combobox(form, textvariable=self.target, values=[""] + TARGETS, state="readonly",
                     width=32).grid(row=0, column=3)

        buttons = ttk.Frame(root)
        buttons.grid(row=5, column=0, sticky="w", padx=10, pady=(0, 10))
        ttk.Button(buttons, text="◀ Previous", command=lambda: self.go(self.idx - 1)).pack(side="left")
        ttk.Button(buttons, text="Save & Next ▶", command=lambda: self.go(self.idx + 1)).pack(side="left", padx=6)
        ttk.Button(buttons, text="Next unlabelled", command=self.next_unlabelled).pack(side="left")

        root.bind("<Control-Return>", lambda e: self.go(self.idx + 1))
        root.bind("<Control-Right>", lambda e: self.go(self.idx + 1))
        root.bind("<Control-Left>", lambda e: self.go(self.idx - 1))
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.show()

    def store(self):
        """Copy dropdown values into the current row and save its file if anything changed."""
        f, row = self.items[self.idx]
        new = {"emotion": self.emotion.get(), "emotional_target": self.target.get()}
        if any(row.get(k, "") != v for k, v in new.items()):
            row.update(new)
            f.save()

    def show(self):
        f, row = self.items[self.idx]
        done = sum(is_labelled(r) for _, r in self.items)
        kind = "POST" if f.is_post else "COMMENT"
        rid = row.get("post_id") if f.is_post else row.get("comment_id")
        self.header.config(text=f"{kind}   {self.idx + 1}/{len(self.items)}   ·   id {rid}   ·   labelled {done}")

        if f.is_post:
            self.title.config(text=row.get("title", ""))
            self.title.grid()
            self.parent.grid_remove()
        else:
            self.title.grid_remove()
            prefix = {"post": "t3_", "comment": "t1_"}.get(row.get("parent_type", ""), "")
            self.parent.config(text=f"parent: {prefix}{row.get('parent_id', '')}")
            self.parent.grid()

        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", row.get("text") or "(no text)")
        self.text.config(state="disabled")

        self.emotion.set(row.get("emotion", ""))
        self.target.set(row.get("emotional_target", ""))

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
            if not is_labelled(self.items[i][1]):
                self.idx = i
                break
        else:
            messagebox.showinfo("Done", "Everything is labelled.")
        self.show()

    def on_close(self):
        self.store()
        self.root.destroy()


def main():
    paths = [Path(p) for p in sys.argv[1:]] or DEFAULT_FILES
    missing = [p for p in paths if not p.exists()]
    if missing:
        raise SystemExit(f"Not found: {', '.join(map(str, missing))}\nRun organize_data.py first.")
    root = tk.Tk()
    LabelApp(root, [CsvFile(p) for p in paths])
    root.mainloop()


if __name__ == "__main__":
    main()
