# Product recommender — fine-tuning on Azure OpenAI

Fine-tunes **gpt-4.1-mini** to reproduce a rule-based skincare product
recommender. From a customer's skin-quiz answers, the model returns:

- a **skin profile** (skin type, sensitivity, oiliness, hydration, barrier,
  concerns, whether to see a dermatologist first),
- **Box #1**: one catalogue product for each function of the first routine box
  (e.g. gel cleanser, soothing toner, barrier-repair cream),
- **For you**: a ranked list of 10 shop products, each with short reasons.

The training answers are produced by the app's own deterministic rules, so the
model learns to imitate them. The catalogue is **not** given to the model in the
prompt: it has to learn the 149 products from the training data.

## Architecture

```
                 ┌──────────────────────────────────────────────┐
 random but      │  App rules (TypeScript, read from APP_DIR)   │
 valid quiz  ──► │  buildCycle1Report → profile + Box #1 slots  │
 answers         │  matchProducts     → product for each slot   │
 (seeded)        │  rankShop          → "For you" list + reasons│
                 └──────────────────────┬───────────────────────┘
                                        │ scripts/reco_build.ts
                                        ▼
                    data/reco/train.jsonl · val.jsonl · test.jsonl
                    (chat format: system · quiz answers → JSON answer)
                                        │ scripts/aoai_finetune.py
                                        ▼
                    Azure OpenAI fine-tuning job (gpt-4.1-mini)
                                        │ deploy the fine-tuned model
                                        ▼
                    Deployment ──► scripts/reco_eval.py
                                   compares every answer with the rules'
                                   answer on the 150 test profiles
```

### One training row

**Input** (user message), the quiz answers in words:

```
QUIZ ANSWERS:
Skin type: Combination
By midday: Tight and dry
In the morning: Oily, especially T-zone
Concerns (in her order): Rough texture · Enlarged pores · Wrinkles and fine lines
Reacts to products: No, my skin adapts easily
...
Goal: Calm redness and sensitivity
```

**Output** (assistant message), JSON only:

```json
{
  "profile": {"skin_type": "Combination", "sensitivity": "High", "oiliness": "Moderate",
              "hydration": "Slightly dehydrated", "barrier": "Moderate",
              "concerns": ["Uneven skin tone", "Breakouts"], "dermatologist_first": false},
  "box_1": [{"function": "Gel cleanser", "product": null},
            {"function": "Soothing toner", "product": "Anua Heartleaf 77% Soothing Toner"}, ...],
  "for_you": [{"product": "...", "reasons": ["Treats uneven skin tone — your #1 concern", ...]}, ...]
}
```

`"product": null` means the rules found **no safe product** in the catalogue
for that slot; the model must learn to leave it empty too.

## Repository layout

```
scripts/
  reco_build.ts       quiz answers → app rules → data/reco/{train,val,test}.jsonl
  aoai_finetune.py    upload files, start / check the Azure fine-tuning job
  reco_eval.py        score a deployment against the rules on test.jsonl
  reco_gaps.ts        which Box #1 slots the rules leave empty, and why
  reco_candidates.py  draft catalogue labels for new products that fill those gaps
data/reco/
  catalog.json        the 149 products the rules choose from
  train / val / test  2,700 / 150 / 150 rows (~650 tokens each)
  gaps.csv            empty Box #1 slots by customer profile
  candidates_*.json, cleanser_gap_candidates_REVIEW.xlsx
                      researched cleanser candidates + draft labels, for review
out/
  aoai_last_job.json  the last fine-tuning job started
  reco_eval_*.jsonl   every answer of a scored deployment
.env.example          settings template (copy to .env)
```

## Setup

Requirements: [Deno](https://deno.com) 2.x, Python 3.10+ (standard library
only), an Azure OpenAI resource in a region that supports fine-tuning, and a
copy of the app (for its rules).

```
cp .env.example .env
```

| Setting | Meaning |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | `https://<resource>.openai.azure.com/` |
| `AZURE_OPENAI_KEY` | the resource's API key |
| `AZURE_OPENAI_DEPLOYMENT` | default deployment for scripts (e.g. a base `gpt-4.1`) |
| `APP_DIR` | path to the app folder, relative to this folder; rules are read from `supabase/functions/_shared/cycle1/` |

`.env` is git-ignored; never commit it.

## Retraining (the full loop)

Retrain whenever the **catalogue** or the **rules** change. The model has learned
the old catalogue by heart, so it will not pick up new products on its own.

**1. Update the catalogue** (if products were added or changed): export the
products to `data/reco/catalog.json` in the same format.

**2. Rebuild the data** from the rules:

```
deno run --env-file --allow-env --allow-read --allow-write scripts/reco_build.ts 3000 11
```

Arguments: number of profiles (default 3000) and random seed (default 11). The
same seed, catalogue and rules always give byte-identical files. The split is
2,700 train / 150 validation / 150 test.

**3. Check which models can be fine-tuned**, then start the job:

```
python3 -I scripts/aoai_finetune.py models
python3 -I scripts/aoai_finetune.py start --model gpt-4.1-mini-2025-04-14 \
  --train data/reco/train.jsonl --val data/reco/val.jsonl --epochs 3 --suffix reco
```

This uploads both files, waits until Azure has processed them and creates the
job. The job id is saved in `out/aoai_last_job.json`.

**4. Follow the job** until it reports `succeeded` (this can take an hour or more):

```
python3 -I scripts/aoai_finetune.py status        # last job
python3 -I scripts/aoai_finetune.py jobs          # all jobs
```

**5. Deploy** the fine-tuned model (Azure AI Foundry → Deployments, or `az
cognitiveservices account deployment create`). The Developer tier is enough for
testing; it is removed automatically after about 24 hours, but the trained model
stays and can be deployed again.

**6. Evaluate** it on the test set:

```
python3 -I scripts/reco_eval.py <deployment-name> [--limit 150] [--workers 6]
```

Prints: valid JSON · each profile field · Box #1 product per slot · "For you"
overlap, order and reasons · invented product names · whole answer identical.
Every answer is written to `out/reco_eval_<deployment-name>.jsonl`. Run it on a
base model too (e.g. plain `gpt-4.1`) for a baseline.

### Tuning knobs

| Knob | Where | Effect |
|---|---|---|
| number of profiles | `reco_build.ts` 1st argument | more rows → better coverage of rare quiz combinations, longer training |
| epochs | `--epochs` | more passes → closer copy of the rules; watch validation loss for overfitting |
| base model | `--model` | `gpt-4.1` instead of `-mini` for higher accuracy, slower and larger |
| system prompt | `SYSTEM` in `reco_build.ts` | must be the same at training and at inference |

## Finding catalogue gaps

Some customer profiles get an empty Box #1 slot because no catalogue product is
safe for them. To see which, and why the existing products are refused:

```
deno run --env-file --allow-env --allow-read --allow-write scripts/reco_gaps.ts 20000
```

To test whether new products would fill the gaps, label them in the catalogue's
format and pass them as extras:

```
python3 -I scripts/reco_candidates.py
deno run --env-file --allow-env --allow-read --allow-write scripts/reco_gaps.ts 20000 data/reco/candidates_labelled.json
```

Once approved products are added to the catalogue, rebuild the data and retrain
(steps 1–6).

## Results (first run)

gpt-4.1-mini, 3 epochs, 2,700 rows, scored on 150 test profiles:

| Measure | Plain gpt-4.1 | Fine-tuned gpt-4.1-mini |
|---|---|---|
| Box #1 products right | 0 / 450 | 442 / 450 (98.2%) |
| "For you" products right | 0 / 1,481 | 1,237 / 1,481 (83.5%) |
| Profile fields right | — | 98–100% |
| Whole answer identical | 0% | 30.7% |
| Product names not in the catalogue | 89% | 9 / 1,869 |

**Safety note:** in 3 cases the fine-tuned model filled a Box #1 slot that the
rules had deliberately left empty (no product safe for that profile). A model
must therefore never replace the rules' safety step: either check its output
against the rules, or use the rules for the safety-critical parts.
