# LLM test

This folder tests whether an LLM can apply the coding scheme the way the human evaluators do. The model labels a batch, and its labels are saved as one more "evaluator" file. The existing agreement script then compares that file with the humans, or compares several models with each other.

## The method

1. **The system prompt** is the same for every item. It is made of three files in `prompt/`:
   - `coding_rules.md`: Rules 1–5 and the decision order for picking the target;
   - `label_definitions.md`: the definition of every emotion and target;
   - `examples.json`: about 12 worked examples that all the human coders labelled the same way.
2. **One request per item.** The user message holds the item. A comment also comes with the thread's original post and, for a reply, the parent comment. Both are marked **context only**, as Rules 2–3 need. Author names are never sent.
3. **The answer is JSON** of the form `{rationale, emotion, emotional_target}`.
   - The two label fields are limited to the GUI's label lists (`maualLabeling/label_gui.py`), through each provider's structured-output feature.
   - Every answer is also checked locally. If a label is invalid, the item is asked again once. If it is still invalid, the item stays unlabelled and the problem is logged.

The prompt files contain the team's codebook, which is **a work in progress**. To change the method, edit the files; you don't need to touch the code.
- Each run stores a hash of the prompt.
- If you change the prompt and run again with `--name v2`, both runs are kept, so you can compare prompt versions the same way you compare models.

**Label names.** In `label_definitions.md`, every `###` heading must be exactly a GUI label name. Where the codebook uses a different name, it is noted under the heading, e.g. `### Public Entities` has the note *Codebook name: Governments and their measures*. The runner stops if a heading and a label don't match. The pilot option "Other (specify)" is not used, because the GUI doesn't have it.

## Setup

Install the SDK for the provider you want to use. Only that one is needed:

```bash
.venv/bin/pip install anthropic        # Claude (default)
.venv/bin/pip install openai           # OpenAI and OpenAI-compatible servers
.venv/bin/pip install google-genai     # Gemini
```

Give it a key as an environment variable, or put it in `llm_test/.env`. That file is git-ignored, so the key is never committed.

```
ANTHROPIC_API_KEY=...
OPENAI_API_KEY=...
GEMINI_API_KEY=...
```

- For Claude, you can sign in instead of using a key: run `ant auth login`, and the client picks the sign-in up.
- To use any other variable name, e.g. a second account, pass `--api-key-env MY_KEY_VAR`.

## Run

Run these from the repository root.

```bash
# 1. examples from a batch that is NOT the test batch (only items where all evaluators agree)
.venv/bin/python llm_test/build_examples.py --batch 4          # then review prompt/examples.json by hand

# 2. look at the exact prompts, with no API call and no cost
.venv/bin/python llm_test/run_llm.py --batch 3 --dry-run

# 3. smoke test on 5 items, then the whole batch (stop any time; rerunning continues where it stopped)
.venv/bin/python llm_test/run_llm.py --batch 3 --limit 5
.venv/bin/python llm_test/run_llm.py --batch 3
```

**Other providers and models** use the same command, with the same prompt and the same output format:

```bash
.venv/bin/python llm_test/run_llm.py --batch 3 --model claude-sonnet-5-5
.venv/bin/python llm_test/run_llm.py --batch 3 --provider openai --model <model-id>
.venv/bin/python llm_test/run_llm.py --batch 3 --provider google --model <gemini-model-id>
# any OpenAI-compatible endpoint: Mistral, DeepSeek, Together, Groq, OpenRouter, or a local Ollama / vLLM
.venv/bin/python llm_test/run_llm.py --batch 3 --provider openai --model llama3.1 --base-url http://localhost:11434/v1
.venv/bin/python llm_test/run_llm.py --batch 3 --provider openai --model mistral-large-latest \
    --base-url https://api.mistral.ai/v1 --api-key-env MISTRAL_API_KEY
```

| option | meaning |
|---|---|
| `--batch N` | test batch, read from `maualLabeling/data/organized/batch_N.json` |
| `--provider` | `anthropic` (default), `openai`, or `google` |
| `--model` | model id; the default for anthropic is `claude-opus-5-5`, and it is required for the other providers |
| `--base-url` | custom endpoint (OpenAI-compatible servers) |
| `--api-key-env` | name of the environment variable that holds the key |
| `--effort` | reasoning effort where the provider supports it; the default is `low` for anthropic and not sent for the others; `none` leaves it out |
| `--json-mode` | openai provider: plain JSON mode, for servers that don't support JSON schemas |
| `--name` | extra tag in the output name, e.g. a prompt version |
| `--limit N` | label only the first N items |
| `--dry-run` | print the prompts and stop |
| `--force` | re-label items that already have labels; also required to reuse a results file made with a different prompt |

**Guards.** The runner refuses to start in two cases:
- examples.json contains items from the test batch;
- the prompt files don't match the GUI labels.

It stops at the first error that would fail on every item, such as a bad key or an unknown model. Other failures are logged, and the run continues.

## Output (`llm_test/results/`)

- **`batch_N_<provider>_<model>[_<name>].json`** has the same format as a human evaluator file (`batch_N_n.json`).
  - It also records `llm_run`: provider, model, effort, prompt hash and date.
  - It is saved after every item.
  - It lives in this folder, not in `organized/`, so the humans-only agreement run (`--batch N`) doesn't pick it up.
- **`responses_N_<provider>_<model>[_<name>].jsonl`** has one line per request:
  - the item's `N/total` position (the same number the GUI shows), its id and its labels;
  - the model's **rationale**, the stop reason, the model that actually answered, and the token usage;
  - the request id and the prompt hash.
- At the end, the runner prints the token totals and a cost estimate. The prices come from `pricing.json`, which you can edit to add models.

## Compare with the humans

```bash
# humans only: the baseline
.venv/bin/python evaluation/inter_annotator_agreement.py --batch 3

# one model next to the 4 humans
.venv/bin/python evaluation/inter_annotator_agreement.py \
  maualLabeling/data/organized/batch_3_{1,2,3,4}.json \
  llm_test/results/batch_3_anthropic_claude-opus-5-5.json \
  --out llm_test/results/batch_3_opus_vs_humans

# several models against each other
.venv/bin/python evaluation/inter_annotator_agreement.py llm_test/results/batch_3_*.json \
  --out llm_test/results/batch_3_models
```

How to read the model-plus-humans report:
- **Cohen κ of the model with each human:** compare it with the κ between the humans. If the model's κ is in the same range, it codes about as consistently as another human coder.
- **Leave one out:**
  - Δα < 0 for the model means removing it *lowers* agreement, so it is in line with the humans.
  - Δα > 0 with a CI above 0 means it pulls agreement down.
- **Confusion matrices** (model vs each human) show which labels the model systematically confuses.
- **`rationale`** in the jsonl explains each choice. Read it next to the report's lowest-agreement items.

## Cost

A run of 100 items with Claude Opus 5.5 costs **about $1–2**.
- The roughly 6K-token system prompt is cached after the first request, and the answers are short.
- `--limit 5` costs a few cents, and `--dry-run` costs nothing.
- Cheaper models cost less, and local models are free.

## Adding a provider

Write a class in `providers.py` with a `label(system, user, schema)` method that returns `text`, `stop_reason`, `request_id`, `served_by` and `usage`, plus an `is_fatal(exc)` method. Then add it to `PROVIDERS`.

## Files

| file | role |
|---|---|
| `prompt/coding_rules.md`, `prompt/label_definitions.md` | the codebook, as prompt text (work in progress) |
| `prompt/examples.json` | few-shot examples, made by `build_examples.py` and then edited by hand |
| `prompting.py` | builds the item text, the system prompt and the JSON schema, and runs the consistency checks |
| `providers.py` | provider adapters |
| `run_llm.py` | the runner |
| `build_examples.py` | example picker |
| `pricing.json` | $/MTok, for the cost estimate |
