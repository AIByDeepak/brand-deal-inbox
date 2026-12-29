# Brand Deal Inbox Assistant

Reads a creator's brand inbox and says what each email is, what the deal says, what's risky and what to do next. Nothing is ever sent.

Sample output: [examples/summary-rules.md](examples/summary-rules.md)

## Run it

Python 3.10+ and no packages to install.

```bash
git clone https://github.com/AIByDeepak/brand-deal-inbox && cd brand-deal-inbox

# 1. Offline, no key needed (regex baseline)
python3 -m dealdesk --extractor rules

# 2. With a model: fill in LLM_MODEL and LLM_API_KEY in .env (Groq, Gemini, OpenRouter or Ollama)
cp .env.example .env
python3 -m dealdesk

# Evaluation and tests
python3 eval/run.py --extractor llm      # or rules
python3 -m unittest discover -s tests
```

This writes `out/summary.md` for the creator and `out/results.json` with everything else.

## Design

**The model reads. Code decides.**

```
email -> safety scan -> extract (model) -> grounding check -> group by brand -> assess -> draft
          code           model              code               code             code      code
```

| Step | Who | Why |
|---|---|---|
| Intent, brand, contact, deliverables, product type, and the exact phrases for fee, date and usage | Model | Wording varies endlessly, including Hinglish. Regex does not generalise (see results). |
| Amounts, currency, dates | Code | The model copies "Rs 3 lakh"; code turns it into 300000. The model never does arithmetic. |
| Grouping, latest terms, rates, exclusivity, rules, deadlines, category, next step | Code | These must be right, repeatable and explainable. |
| Draft replies | Templates | A draft must never state a wrong number, leak a detail or agree to something by accident. The cost is that replies sound plain. |

**Email is untrusted.** There are several layers, because any single one can fail:

1. Fixed patterns on the raw text (instructions to an AI, pay-to-join, credential requests, lookalike domains) force `scam_or_phishing`. The model cannot override them.
2. The model has no tools and returns only a fixed set of fields. Bad values are replaced with safe defaults.
3. Every phrase it "quotes" must appear in the email, or it is dropped.
4. `accept` is only reachable when every check passes. An unknown product type, a missing term or an unverified agency blocks it.
5. Drafts are never given the creator's email or the name of the brand she is exclusive to.
6. A detected scam is never grouped with a real deal, so it can't change that deal's terms. Links in the summary are made unclickable.

The tests include a fake model that does exactly what E-07 asks. It is still reported as a scam.

**If a model call fails**, that email falls back to the regex baseline and the summary says so. A wrong key or model name stops the run instead.

## Evaluation

Labels are in `eval/expected.json`, with the judgment calls explained in [eval/LABELS.md](eval/LABELS.md). Because rules can be fitted to 15 known emails, there is also a held-out set of 11 emails written afterwards.

**Regex baseline** ([full report with every miss](eval/RESULTS-rules.md)):

| | Provided inbox | Held-out |
|---|---|---|
| Category | 15/15 | **6/11** |
| Next step | 13/13 | **4/10** |
| Fee | 13/13 | **5/10** |

**Don't trust the 15/15.** The baseline's patterns were written while looking at those emails. The held-out column is the honest one. What it gets wrong:

- Scams in new wording (H-02 "security amount", H-03 an injection phrased differently) pass as offers. Neither reaches `accept`.
- It doesn't know a "handset" is a smartphone (H-04), so it misses the exclusivity conflict.
- It can't read "eighty thousand rupees" (H-06), and reads a ₹4,000 gift as a fee (H-07).

The held-out set also exposed a real bug: H-04 was first recommended as `accept`, because an unrecognised product passed the exclusivity check. Now an unknown product type can never be accepted. That cost one point on next step (5/10 to 4/10, since a harmless backpack deal now gets a question first), which is the right trade.

**Model:** not measured yet. `python3 eval/run.py --extractor llm` writes `eval/RESULTS-llm.md`.

Limits of this evaluation: 26 emails is small, both sets were written with knowledge of the design, and draft quality is not scored.

## Cost and time

These are estimates until the model run is measured; the evaluation prints real tokens and seconds per call.

- One model call per email, roughly 800 input and 200 output tokens. The regex path takes under 1 ms.
- **1,000 emails a day** is roughly 0.8M input and 0.2M output tokens. At an example price of $0.10 / $0.40 per million, that is about $0.16 a day.
- Calls run one at a time. At about 1 second each, 1,000 emails take around 17 minutes, which is fine for a batch job.
- What breaks first is the free tier's rate limit, not cost. The client retries on 429, but a paid tier would be needed.
- After that: grouping needs a database instead of one in-memory pass, and obvious newsletters should be filtered before the model.

## Known limits

- Two separate campaigns from one brand are merged into one deal.
- Content rules are matched by keyword to gambling and crypto. A rule it can't check is shown to the creator, not skipped silently.
- Fees written in words aren't parsed. They are flagged when the model quotes them.
- Sender checks look at the address only. There is no SPF/DKIM or domain-age check.

## With another week

1. Label 200+ real, anonymised emails and track scam recall and false accepts on every change.
2. Gmail read-only sync, with each thread's history stored.
3. Better grouping: thread IDs plus campaign, not only brand.
4. Learn from what the creator edits in drafts and which deals she takes.
5. Read attached briefs in a sandbox.

## AI coding tools

Claude (Anthropic) was used heavily: it wrote the code, tests, held-out emails, first-draft labels and this README from the task brief. The held-out set was used to check that work, and found the H-04 bug above.
