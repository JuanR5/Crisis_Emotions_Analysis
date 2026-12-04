# Crisis_Emotions_Analysis
Human Agreement and LLM Reliability in Crisis Emotion Analysis

The project hand-labels Reddit posts and comments from COVID-19 subreddits with an **emotion** and an **emotional target**. The human labels are then used to measure how reliable LLM annotations are.

## Repository layout

```
maualLabeling/
├── organize_data.py          # builds labelling batches (whole threads) from the raw JSON
├── label_gui.py              # tkinter GUI to label a batch item by item
└── data/
    ├── raw/                  # monthly Reddit dumps (see "Raw data")
    ├── organized/            # batch_N.json (sample), batch_N_n.json (evaluator n's labels), optional CSVs
    └── coding schema_test_20261127(Sheet1).csv   # first coding-schema test (source of batch 1)
evaluation/
├── inter_annotator_agreement.py   # α, Fleiss κ, pairwise Cohen κ, leave-one-out, confusion matrices -> md + pdf
└── results/batch_N/               # generated reports
llm_test/
├── prompt/                        # codebook rules, label definitions, few-shot examples (the prompt)
├── run_llm.py                     # labels a batch through an LLM API (Claude, OpenAI(-compatible), Gemini)
├── build_examples.py              # picks few-shot examples from a labelled batch
└── results/                       # model labels in evaluator format + per-item logs
requirements.txt                   # matplotlib (agreement graphs) + the LLM SDK for llm_test/
```

## Raw data

`maualLabeling/data/raw/` holds one folder per subreddit and type, with one JSON array per month:

| folder | months | records |
|---|---|---|
| `COVID19positive.submissions/` | 2020-03 – 2021-03 | 37,332 posts |
| `COVID19positive.comments/` | 2020-03 – 2021-03 | 380,196 comments |
| `COVID19_support.submissions/` | 2020-02 – 2021-03 | 9,321 posts |
| `COVID19_support.comments/` | 2020-02 – 2021-03 | 110,477 comments |

- **Posts** have the fields `id`, `created_utc` (unix seconds), `author`, `title` and `selftext`. `selftext` can be missing, empty, `[removed]` or `[deleted]`.
- **Comments** have the fields `id`, `created_utc`, `author`, `body` and `parent_id`.
  - `parent_id` starting with `t3_<id>` means the comment replies to a post.
  - `parent_id` starting with `t1_<id>` means it replies to another comment.
  - About 97–98% of comments can be traced back to a post in the data, so whole threads can be rebuilt.

## Workflow

### 1. Build a batch

```bash
cd maualLabeling
python3 organize_data.py --batch 2 --items 100 --seed 42 --csv
```

This picks random posts, using the seed, and includes **every comment under each post**, so you always label whole threads. It keeps adding threads until the batch has exactly `--items` elements (posts + comments).

| option | default | meaning |
|---|---|---|
| `--batch N` | required | writes `data/organized/batch_N.json` |
| `--items` | 100 | total posts + comments in the batch |
| `--seed` | 42 | random seed; the same seed and settings give the same batch |
| `--subreddit` | all in `raw/` | e.g. `--subreddit COVID19_support` |
| `--max-comments` | 50 | skip threads with more comments than this (the largest has 1,110) |
| `--min-comments` | 1 | skip threads with fewer comments than this |
| `--min-title-words` | 5 | keep a post without body text only if its title has at least this many words |
| `--csv` | off | also write readable `posts_N.csv` / `comments_N.csv` (`;`-separated, UTF-8) |
| `--export-csv` | | only re-export the CSVs from an existing `batch_N.json`, including current labels |
| `--force` | off | overwrite an existing `batch_N.json`; **this discards its labels** |

**Filters**
- Posts with no body text (missing, empty, `[removed]` or `[deleted]`) are dropped, unless the title has 5 or more words. Some users write the whole message in the title.
- AutoModerator comments and `[removed]`/`[deleted]` comments are dropped. Replies to a dropped comment stay in the thread, attached to the nearest remaining comment above them, or to the post.
- Posts used in an earlier batch (any `batch_*.json` or `posts_*.csv` in `organized/`) are never sampled again.
- An existing batch is never overwritten without `--force`.

**`batch_N.json` structure**
```json
{
  "batch": 2, "seed": 42, "items": 100, "subreddits": ["..."], "filters": {"...": "..."}, "created": "...",
  "threads": [
    {"post_id": "...", "subreddit": "...", "created_utc": 0, "author": "...", "title": "...", "text": "...",
     "emotion": "", "emotional_target": "",
     "comments": [
       {"comment_id": "...", "parent_id": "...", "parent_type": "post|comment", "author": "...",
        "created_utc": 0, "text": "...", "emotion": "", "emotional_target": "", "replies": ["..."]}
     ]}
  ]
}
```

### 2. Label it (4 evaluators)

Each batch is labelled independently by **4 evaluators**, all working on the same sample. Each evaluator opens their own copy:

```bash
python3 label_gui.py 2_1    # evaluator 1 on batch 2  -> data/organized/batch_2_1.json
python3 label_gui.py 2_2    # evaluator 2             -> batch_2_2.json   (and so on for _3 and _4)
```

The first time an evaluator opens their copy, it is created from `batch_2.json` with all labels empty. After that, the same command resumes where they left off. `batch_2.json` itself is never changed, so it stays the shared, unlabelled sample.

`python3 label_gui.py` (latest batch) and `python3 label_gui.py 2` still open `batch_N.json` directly.

- **Order:** items come in thread order. Each post is followed by its comments, and every reply comes right after the comment it answers. Every item has a fixed position `N/total` in the sample, shown in the header.
- **Left side:** a post shows its title and text. A comment shows its text and a line saying what it replies to, with that item's position, e.g. `↳ reply to comment fr0kk16 (#14/100)`. The **▶ Show original post** button opens the thread's post and, for replies, the parent comment, each with its `#N/total`.
- **Right side:** the **Emotion** and **Emotional target** lists sit side by side, and **one click** picks a label.
  - **clear** empties a label.
  - With **Auto-advance when both are set** ticked, the GUI saves and moves on as soon as both labels are chosen.
  - A stored value that is no longer in the list is shown as "current: … (not in list)" and kept until you pick a new one.
  - **◀ Previous**, **Save & Next ▶** and **Next unlabelled** sit under the lists.
- **☰ Go to item** (top right) opens a scrollable list of every item: `N/total`, ✓ for labelled, posts highlighted, replies indented. Click a row, or press Enter, to jump to it.
- **Progress bar** (bottom centre): it reads *Good work* (under 34%), *Keep going* (under 67%), *Almost there* (under 100%) and *Well Done!* (100%). An item counts as labelled only when **both** labels are set.
- **Saving:** labels are saved into the batch file every time you move to another item and when you close the window.
- **Resuming:** reopening the GUI resumes at the first item that isn't fully labelled.
- **Shortcuts:** `Ctrl+Enter` saves and moves to the next item; `Ctrl+←` / `Ctrl+→` go to the previous / next item.

### 3. (Optional) export to CSV

```bash
python3 organize_data.py --batch 2 --export-csv
```

This writes `posts_2.csv` and `comments_2.csv` with the current labels. Comments get `post_id` and `depth` columns, so each one can be traced back to its thread.

### 4. Inter-evaluator agreement

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once, needed for the graphs and the PDF
.venv/bin/python evaluation/inter_annotator_agreement.py --batch 2   # uses data/organized/batch_2_*.json
```

The results come out as **`report.md` and `report.pdf`** in `evaluation/results/batch_N/`, with the same content in both. The PDF is A4 landscape with page numbers.

The script analyses `emotion` and `emotional_target` separately. All categories are treated as nominal.

| output | what it is |
|---|---|
| Krippendorff's α | agreement among all evaluators; uses every item with at least 2 labels, so missing labels are fine |
| Fleiss' κ | agreement among all evaluators, on the items labelled by **all** of them |
| Cohen's κ (pairwise) | one value for each pair of evaluators (6 pairs for 4 evaluators), on the items both labelled |
| leave one evaluator out | α and Fleiss κ recomputed without each evaluator, as Δα = α(without) − α(all), with a bootstrap 95% CI (`loo.csv`, `evaluators_<dim>.png`); see below |
| confusion matrix | the full category × category matrix, pooled over all evaluator pairs (`confusion_<dim>.csv`, heatmap `confusion_<dim>.png`), plus one per pair (`confusion_<dim>_E1_vs_E2.csv`, …) |
| item agreement | for each item, the share of evaluator pairs that agree (`item_agreement.csv`) |
| graph | `items_<dim>.png`: the 10 lowest- and 10 highest-agreement items, with each evaluator's label (`--top` changes the number) |

**Leave one evaluator out**

This checks whether a single evaluator strongly affects agreement. For each evaluator, agreement is recomputed with that evaluator's labels removed.
- **Δα > 0:** agreement goes *up* without that evaluator, so they pull it down.
- **Δα < 0:** that evaluator is in line with the group, and removing them lowers agreement.
- **The 95% CI** comes from resampling the items (`--bootstrap 1000` resamples, `--seed 0`, so runs are reproducible). It shows whether Δα is more than sampling noise.
- **Verdict:** **lowers agreement** if the whole CI is above 0, **raises agreement** if it is below 0, otherwise **no clear effect**. ⚑ marks |Δα| ≥ `--loo-threshold` (default 0.05).
- **κ with others** is the evaluator's mean Cohen κ with each of the others. **κ among others** is the mean κ of the remaining evaluators without them.
- The report starts with a one-line conclusion per dimension, e.g. "E3 lowers agreement. Without E3, α goes from 0.394 to 0.451 (Δα +0.057, 95% CI +0.006 to +0.113)."
- It needs at least 3 evaluators.

- Items are referred to by their **`N/total` position**, the same number the GUI shows, in the report tables, the graphs and the `position` column of `item_agreement.csv`. To look an item up, use **☰ Go to item** in the GUI.
- Everything goes to `evaluation/results/batch_N/`. `report.md` collects all the numbers and tables, with a Landis & Koch interpretation (slight / fair / moderate / substantial / almost perfect).
- Empty labels count as missing.
- Without matplotlib, the script still produces `report.md` and the CSVs, but not the PNGs or `report.pdf`.
- You can also pass evaluator files directly: `inter_annotator_agreement.py a.json b.json c.json --out evaluation/results/x`.

### 5. LLM test

```bash
.venv/bin/pip install anthropic                                   # or openai / google-genai
.venv/bin/python llm_test/build_examples.py --batch 4             # few-shot examples from another batch
.venv/bin/python llm_test/run_llm.py --batch 3 --dry-run          # check the prompt, no API call
.venv/bin/python llm_test/run_llm.py --batch 3                    # label batch 3 (default: Claude Opus 5.5)
.venv/bin/python evaluation/inter_annotator_agreement.py \
  maualLabeling/data/organized/batch_3_{1,2,3,4}.json llm_test/results/batch_3_anthropic_claude-opus-5-5.json \
  --out llm_test/results/batch_3_opus_vs_humans                   # the model as a 5th evaluator
```

A model labels a batch one item at a time, using the codebook in `llm_test/prompt/`. Its labels are written in the same format as an evaluator file, so the agreement script can compare the model with the humans. The provider, model and API key are all swappable (`--provider`, `--model`, `--base-url`, `--api-key-env`), so models can be compared with each other. See [llm_test/README.md](llm_test/README.md).

## Labelling scheme

Each post or comment gets **one emotion** and **one emotional target**.

- **Emotions:** anxiety, fear, sadness, annoyed, anger, embarrassment, guilt, confusion, sympathy, gratitude, pride, hopeful, satisfied, neutral
- **Emotional targets:** Crisis severity, Public Entities, Private entities, Front line workers, Victims, Individual coping strategies, Crisis Individual Impact, The original poster (OP), Other commenters, The platform, No target

## Batches

| batch | source | format | size |
|---|---|---|---|
| 1 | `coding schema_test_20261127(Sheet1).csv` | `posts_1.csv` + `comments_1.csv` | 12 posts + 23 comments; the comments are not linked to these posts |
| 2 | `raw/`, seed 42 | `batch_2.json` (+ CSV) | 10 threads: 10 posts + 90 comments = 100 items |
| 3 | `raw/`, seed 45 | `batch_3.json` (+ CSV) | 24 threads: 24 posts + 76 comments = 100 items |

Evaluator labels are stored next to each sample as `batch_N_1.json` … `batch_N_4.json`.

`label_gui.py 1` still opens the CSV-based batch 1.

## Requirements

- Python 3.10+. The data scripts and the GUI use only the standard library.
- tkinter for the GUI. On Debian/Ubuntu, install it with `sudo apt install python3-tk`.
- matplotlib, only for the agreement graphs: `pip install -r requirements.txt`.
- For `llm_test/`, the SDK of the provider you use (`anthropic`, `openai` or `google-genai`), plus an API key.
