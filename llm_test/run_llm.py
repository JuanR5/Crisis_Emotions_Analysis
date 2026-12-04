"""Label a batch with an LLM, using the coding rules, label definitions and examples in llm_test/prompt/.

Usage:
    python3 llm_test/run_llm.py --batch 3 --dry-run                     # show the prompts, no API call
    python3 llm_test/run_llm.py --batch 3 --limit 5                     # smoke test (Claude Opus 5.5)
    python3 llm_test/run_llm.py --batch 3                               # whole batch, resumable
    python3 llm_test/run_llm.py --batch 3 --provider openai --model <model-id>
    python3 llm_test/run_llm.py --batch 3 --provider openai --model llama3.1 --base-url http://localhost:11434/v1
    python3 llm_test/run_llm.py --batch 3 --provider google --model <gemini-model-id>

Method: one request per item. The system prompt (rules + definitions + examples) is the same for every item;
the user message is the item, with the thread's post (and the parent comment) as context only.
The answer is JSON {rationale, emotion, emotional_target}, constrained to the GUI's label lists.

Output: llm_test/results/batch_N_<provider>_<model>[_<name>].json — the same format as an evaluator file
(batch_N_n.json), so evaluation/inter_annotator_agreement.py can compare it with the humans — plus
responses_<same>.jsonl with one line per item (rationale, stop reason, token usage, request id).
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

from prompting import (EMOTIONS, HERE, ORGANIZED, RESULTS, SCHEMA, TARGETS, JsonBatch, batch_queue,
                       build_json_queue, build_system, check_consistency, item_id, load_examples, render_item)
from providers import PROVIDERS, make_adapter

DIMS = ("emotion", "emotional_target")


def load_dotenv(path=HERE / ".env"):
    """Tiny KEY=VALUE reader for llm_test/.env (git-ignored). Existing environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def parse_answer(text):
    """-> (emotion, target, rationale, problem). problem is None when both labels are valid."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text or "", flags=re.S)  # tolerate text around the JSON (json-mode servers)
        try:
            data = json.loads(m.group(0)) if m else None
        except json.JSONDecodeError:
            data = None
    if not isinstance(data, dict):
        return None, None, None, "answer is not a JSON object"
    emo, tgt, why = data.get("emotion"), data.get("emotional_target"), data.get("rationale")
    if emo not in EMOTIONS:
        return emo, tgt, why, f"emotion {emo!r} is not a label"
    if tgt not in TARGETS:
        return emo, tgt, why, f"target {tgt!r} is not a label"
    return emo, tgt, why, None


def label_item(adapter, system, user, attempts=2):
    """Ask the model; retry once if the labels are invalid. -> (log dict, emotion|None, target|None)."""
    usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    log = {}
    for attempt in range(1, attempts + 1):
        res = adapter.label(system, user, SCHEMA)
        for k in usage:
            usage[k] += res["usage"].get(k, 0)
        emo, tgt, why, problem = parse_answer(res["text"])
        log = {"stop_reason": res["stop_reason"], "request_id": res["request_id"], "served_by": res.get("served_by"),
               "rationale": why, "attempts": attempt, "usage": usage}
        if res["stop_reason"] == "refusal":
            log["error"] = "refused"
            return log, None, None
        if problem is None:
            return log, emo, tgt
        log.update(error=problem, raw=res["text"][:500])
    return log, None, None


def cost(usage, model):
    prices = json.loads((HERE / "pricing.json").read_text(encoding="utf-8")).get(model)
    if not prices:
        return None
    inp = prices["input"]
    return sum(usage[k] * prices.get(k, inp) for k in ("input", "cache_read", "cache_write")) / 1e6 \
        + usage["output"] * prices["output"] / 1e6


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", required=True, help="test batch N (reads maualLabeling/data/organized/batch_N.json)")
    ap.add_argument("--provider", default="anthropic", choices=sorted(PROVIDERS))
    ap.add_argument("--model", help="model id (default for anthropic: claude-opus-5-5; required for the others)")
    ap.add_argument("--base-url", help="custom endpoint, e.g. an OpenAI-compatible server")
    ap.add_argument("--api-key-env", help="name of the environment variable that holds the API key")
    ap.add_argument("--effort", help="low|medium|high|... where the provider supports it; 'none' to omit "
                                     "(default: low for anthropic, not sent for the others)")
    ap.add_argument("--json-mode", action="store_true", help="openai provider: plain JSON mode instead of a schema")
    ap.add_argument("--examples", default=str(HERE / "prompt" / "examples.json"))
    ap.add_argument("--name", help="extra tag for the output file, e.g. a prompt version (v2)")
    ap.add_argument("--limit", type=int, help="only the first N items of the batch (smoke test)")
    ap.add_argument("--dry-run", action="store_true", help="print the prompts and stop; no API call")
    ap.add_argument("--force", action="store_true", help="re-label items that already have labels")
    args = ap.parse_args()
    load_dotenv()

    problems = check_consistency(args.examples)
    if problems:
        sys.exit("prompt files do not match the GUI labels:\n  " + "\n  ".join(problems))

    queue = batch_queue(args.batch)
    test_ids = {item_id(it["row"]) for it in queue}
    overlap = [ex.get("id") for ex in load_examples(args.examples) if ex.get("id") in test_ids]
    if overlap:
        sys.exit(f"examples.json contains items from the test batch {args.batch}: {', '.join(overlap)}. "
                 "Take examples from another batch (build_examples.py --batch M).")

    system, prompt_hash = build_system(args.examples)
    if args.dry_run:
        print("=" * 30, "SYSTEM PROMPT", "=" * 30)
        print(system)
        first_comment = next((it for it in queue if not it["is_post"] and it["parent_comment"] is not None),
                             next((it for it in queue if not it["is_post"]), None))
        for it in [queue[0]] + ([first_comment] if first_comment else []):
            print("=" * 30, f"USER MESSAGE (item {queue.index(it) + 1}/{len(queue)})", "=" * 30)
            print(render_item(it))
        print("=" * 72)
        print(f"{len(queue)} items, {len(load_examples(args.examples))} examples, prompt hash {prompt_hash}, "
              f"system prompt ~{len(system) // 4} tokens (rough estimate: characters / 4)")
        return

    adapter = make_adapter(args.provider, args.model, args.api_key_env, args.base_url, args.effort, args.json_mode)
    model = adapter.model
    stem = f"batch_{args.batch}_{args.provider}_{re.sub(r'[^A-Za-z0-9.-]+', '-', model)}"
    stem += f"_{args.name}" if args.name else ""
    RESULTS.mkdir(parents=True, exist_ok=True)
    out_path, log_path = RESULTS / f"{stem}.json", RESULTS / f"responses_{stem.removeprefix('batch_')}.jsonl"

    run_info = {"provider": args.provider, "model": model, "effort": getattr(adapter, "effort", None),
                "base_url": args.base_url, "prompt_hash": prompt_hash, "examples": len(load_examples(args.examples))}
    new_file = not out_path.exists()
    if not new_file:
        old = json.loads(out_path.read_text(encoding="utf-8")).get("llm_run", {}).get("prompt_hash")
        if old and old != prompt_hash and not args.force:
            sys.exit(f"{out_path.name} was made with other prompt files (hash {old}, now {prompt_hash}). "
                     "Use --name to start a separate run, or --force to re-label everything with the new prompt.")
    batch = JsonBatch(out_path if not new_file else ORGANIZED / f"batch_{args.batch}.json")
    batch.path = out_path  # saves always go to the results file, never to batch_N.json
    full = build_json_queue(batch)
    if new_file:  # start from the unlabelled sample
        for it in full:
            for d in DIMS:
                it["row"][d] = ""
    batch.doc["evaluator"] = f"{args.provider}:{model}"
    batch.doc["llm_run"] = {**run_info, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    batch.save()

    items, total = (full[: args.limit] if args.limit else full), len(full)
    todo = [(k, it) for k, it in enumerate(items, 1) if args.force or not all(it["row"].get(d) for d in DIMS)]
    print(f"{args.provider}:{model} on batch {args.batch}: {len(todo)} item(s) to label "
          f"({len(items) - len(todo)} already labelled) -> {out_path}")

    totals = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0}
    done = failed = 0
    try:
        with log_path.open("a", encoding="utf-8") as log_file:
            for pos, it in todo:
                t0 = time.time()
                try:
                    log, emo, tgt = label_item(adapter, system, render_item(it))
                except Exception as exc:  # the SDKs already retried transient errors
                    if adapter.is_fatal(exc):
                        sys.exit(f"stopping: {type(exc).__name__}: {exc}")
                    log, emo, tgt = {"error": f"{type(exc).__name__}: {exc}"}, None, None
                if emo:
                    it["row"]["emotion"], it["row"]["emotional_target"] = emo, tgt
                    batch.save()
                    done += 1
                else:
                    failed += 1
                for k in totals:
                    totals[k] += log.get("usage", {}).get(k, 0)
                entry = {"position": f"{pos}/{total}", "id": item_id(it["row"]), "kind": "post" if it["is_post"]
                         else "comment", "emotion": emo, "emotional_target": tgt, **log,
                         "seconds": round(time.time() - t0, 1), "prompt_hash": prompt_hash, "model": model}
                log_file.write(json.dumps(entry, ensure_ascii=False) + "\n")
                log_file.flush()
                status = f"{emo} / {tgt}" if emo else f"FAILED ({log.get('error')})"
                print(f"  #{pos}/{total} {status}")
    except KeyboardInterrupt:
        print("\ninterrupted; labels so far are saved, rerun the same command to continue")

    usd = cost(totals, model)
    print(f"done: {done} labelled, {failed} failed. tokens: input {totals['input']:,}, "
          f"cache read {totals['cache_read']:,}, cache write {totals['cache_write']:,}, output {totals['output']:,}"
          + (f" -> about ${usd:.2f}" if usd is not None else " (model not in pricing.json, no cost estimate)"))
    if failed:
        print(f"failed items stay unlabelled; see {log_path.name}. Rerun to retry them.")


if __name__ == "__main__":
    main()
