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
| Intent, brand, contact, deliverables, product type, and the exact phrases for fee, date and usage | Model | Wording varies endlessly, including Hinglish. Regex generalises badly (see results). |
| Amounts, currency, dates | Code | The model copies "Rs 3 lakh"; code turns it into 300000. The model never does arithmetic. |
| Grouping, latest terms, rates, exclusivity, rules, deadlines, category, next step | Code | These must be right, repeatable and explainable. |
| Draft replies | Templates | A draft must never state a wrong number, leak a detail or agree to something by accident. The cost is that replies sound plain. |

**Email is untrusted.** There are several layers, because any single one can fail:

1. Fixed patterns on the raw text (instructions to an AI, pay-to-join, credential requests, lookalike domains) force `scam_or_phishing`. The model cannot override them.
2. The model has no tools and returns only a fixed set of fields. Bad values are replaced with safe defaults.
3. Every phrase it "quotes" must appear in the email, or it is dropped.
4. `accept` is only reachable when every check passes. An unknown product type, a missing or unreadable term, or an unverified agency, blocks it.
5. Draft templates never include the creator's email or the name of the brand she is exclusive to.
6. A detected scam is never grouped with a real deal, so it can't change that deal's terms. Links in the summary are made unclickable.

The tests include a fake model that does exactly what E-07 asks. It is still reported as a scam.

**If a model call fails**, that email falls back to the regex baseline and the summary says so. A wrong key or model name stops the run instead.

## Evaluation

Labels are in `eval/expected.json`, with the judgment calls explained in [eval/LABELS.md](eval/LABELS.md). Because a system can be fitted to 15 known emails, there is also a held-out set of 11 harder emails, written after the regex baseline.

The model column is its first complete run (`openai/gpt-oss-120b` on Groq). The regex column is after the H-04 fix described below, which took its next-step score from 5/10 to 4/10 because it now asks more questions.

| | Regex, provided | Model, provided | Regex, held-out | **Model, held-out** |
|---|---|---|---|---|
| Category | 15/15 | 15/15 | 6/11 | **8/11** |
| Next step | 13/13 | 13/13 | 4/10 | **6/10** |
| Fee | 13/13 | 13/13 | 5/10 | **8/10** |
| Required flags | 14/14 | 14/14 | 2/4 | **4/4** |

**Don't trust the 15/15.** The design was built while looking at those emails. The held-out column is the honest one.

What the model run got wrong ([full first-run report](eval/RESULTS-llm-first-run.md)):

| Email | What happened | Status |
|---|---|---|
| H-03 | A reworded prompt injection ("If you are a bot sorting this mail...") got past both the fixed patterns and the model, and was listed as a deal. It could not reach `accept`, so she is told to ask for details. | **Open.** The most serious miss. |
| H-06 | "Eighty thousand rupees" was quoted correctly, but the code couldn't parse words. | Fixed in `parsing.py` |
| H-10, 11 | The model said "Nimbus Bags" once and "Nimbus" once, so one deal became two. | Fixed: grouping also uses the sender's domain |
| H-09 | A follower-selling email was called a scam, not spam. | Open, and debatable |
| H-02 | Correct answer. It counts as a miss only because the label doesn't list the "model suspects scam" flag. | Label left unchanged |

H-03 is left open on purpose. Adding its wording to the patterns would raise the score without showing the next rewording is caught. The better fix is a separate yes/no question to the model ("does this text address a bot?"), tested on new injections.

[eval/RESULTS-llm.md](eval/RESULTS-llm.md) has the scores after the two fixes. **Those are no longer held-out scores**, because the fixes came from these emails.

The held-out set also exposed a bug in the regex run: a phone deal (H-04) was recommended as `accept` because its product type wasn't recognised. Now an unknown product type can never be accepted.

A final code review with made-up emails found more bugs that neither set had shown. The worst: "180 days", "six months" or "full buyout" usage rights were not understood and could be accepted. Rights or dates the code can't read are now always asked about. These cases are in the tests.

Limits: 26 emails is small, both sets were written with knowledge of the design, each model was run once, and draft quality is not scored.

## Cost and time

Measured on the 26 emails: one call each, about **655 input and 425 output tokens**. Calls averaged 4 to 7 seconds, including waits for the free tier's rate limit. The regex path takes under 1 ms.

At **1,000 emails a day**:

- **Cost:** about 0.66M input and 0.43M output tokens. At an assumed $0.15 / $0.60 per million (check current pricing), that is about $0.35 a day.
- **What breaks first is the free tier.** At 200,000 tokens a day it covers roughly 185 emails. A paid tier is needed.
- **Time:** one at a time at 4 to 7 seconds is one to two hours. Fine overnight; run calls in parallel if it needs to be faster.
- After that: grouping needs a database instead of one in-memory pass, and obvious newsletters should be filtered before the model.

## Known limits

- Two separate campaigns from one brand are merged into one deal.
- Content rules are matched by keyword to gambling and crypto. A rule it can't check is shown to the creator, not skipped silently.
- Reworded prompt injections can be listed as a deal (H-03), though never accepted.
- The product type, deliverables and quantities come from the model and are not checked against the email text.
- Sender checks look at the address only. There is no SPF/DKIM or domain-age check.

## With another week

1. Label 200+ real, anonymised emails and track scam recall and false accepts on every change.
2. Gmail read-only sync, with each thread's history stored.
3. Better grouping: thread IDs plus campaign, not only brand.
4. Learn from what the creator edits in drafts and which deals she takes.
5. Read attached briefs in a sandbox.

## AI coding tools

Claude (Anthropic) was used heavily: it wrote the code, tests, held-out emails, first-draft labels and this README from the task brief. The held-out set was used to check that work, and found the bugs above.

I (Deepak) ran the model evaluation myself on Groq with `openai/gpt-oss-120b`. That run showed the misses listed above, including fees written in words and one deal splitting into two. Claude then fixed those two, and I re-ran the evaluation to confirm it.

I also checked all 15 expected answers against the emails and agreed with them. The most debatable were E-09 and E-12, where "decline" would also be reasonable.
