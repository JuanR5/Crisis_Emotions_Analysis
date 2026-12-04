"""Shared pieces of the LLM test: paths, label lists, item rendering, the system prompt and its checks."""
import hashlib
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ORGANIZED = ROOT / "maualLabeling" / "data" / "organized"
PROMPT_DIR = HERE / "prompt"
RESULTS = HERE / "results"

sys.path.insert(0, str(ROOT / "maualLabeling"))
sys.path.insert(0, str(ROOT / "evaluation"))
from label_gui import EMOTIONS, TARGETS, JsonBatch, build_json_queue  # noqa: E402  (one source of truth)

SCHEMA = {
    "type": "object",
    "properties": {
        "rationale": {"type": "string", "description": "One or two sentences explaining the choice."},
        "emotion": {"type": "string", "enum": EMOTIONS},
        "emotional_target": {"type": "string", "enum": TARGETS},
    },
    "required": ["rationale", "emotion", "emotional_target"],
    "additionalProperties": False,
}


def clean(text):
    return html.unescape(text or "").strip()


def item_id(row):
    return row.get("post_id") or row.get("comment_id")


def render_item(item):
    """The text the model sees for one queue item (from label_gui.build_json_queue). No author names."""
    row, parts = item["row"], []
    if item["is_post"]:
        parts.append("ITEM TO LABEL (original post)")
        parts.append(f"Title: {clean(row.get('title'))}")
        parts.append(f"Text: {clean(row.get('text')) or '(no body text)'}")
        return "\n".join(parts)
    post = item["root_post"]
    parts.append("CONTEXT ONLY - do not label")
    parts.append(f"Original post title: {clean(post.get('title'))}")
    parts.append(f"Original post text: {clean(post.get('text')) or '(no body text)'}")
    if item["parent_comment"] is not None:
        parts.append(f"Parent comment (the item replies to it): {clean(item['parent_comment'].get('text'))}")
    else:
        parts.append("(The item replies directly to the original post.)")
    parts.append("")
    parts.append("ITEM TO LABEL (comment)")
    parts.append(f"Text: {clean(row.get('text'))}")
    return "\n".join(parts)


def load_examples(path):
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else []


def render_examples(examples):
    if not examples:
        return ""
    out = ["# Examples", "", "Worked examples labelled identically by all human coders.", ""]
    for k, ex in enumerate(examples, 1):
        answer = {"emotion": ex["emotion"], "emotional_target": ex["emotional_target"]}
        if ex.get("rationale"):
            answer = {"rationale": ex["rationale"], **answer}
        out += [f"## Example {k}", "", ex["input"], "", "Answer: " + json.dumps(answer, ensure_ascii=False), ""]
    return "\n".join(out)


def build_system(examples_path):
    """-> (system prompt text, short hash of the prompt files)."""
    rules = (PROMPT_DIR / "coding_rules.md").read_text(encoding="utf-8")
    defs = (PROMPT_DIR / "label_definitions.md").read_text(encoding="utf-8")
    examples = render_examples(load_examples(examples_path))
    system = "\n\n".join(p.strip() for p in (rules, defs, examples) if p.strip())
    return system, hashlib.sha256(system.encode("utf-8")).hexdigest()[:12]


def check_consistency(examples_path):
    """Every GUI label must be a ### heading in label_definitions.md; every example label must be valid."""
    defs = (PROMPT_DIR / "label_definitions.md").read_text(encoding="utf-8")
    headings = {h.strip() for h in re.findall(r"^###\s+(.+)$", defs, flags=re.M)}
    problems = [f"label_definitions.md has no '### {name}' heading" for name in EMOTIONS + TARGETS
                if name not in headings]
    for k, ex in enumerate(load_examples(examples_path), 1):
        if ex.get("emotion") not in EMOTIONS:
            problems.append(f"examples.json #{k}: emotion {ex.get('emotion')!r} is not a GUI label")
        if ex.get("emotional_target") not in TARGETS:
            problems.append(f"examples.json #{k}: target {ex.get('emotional_target')!r} is not a GUI label")
    return problems


def batch_queue(batch):
    path = ORGANIZED / f"batch_{batch}.json"
    if not path.exists():
        sys.exit(f"not found: {path}")
    return build_json_queue(JsonBatch(path))
