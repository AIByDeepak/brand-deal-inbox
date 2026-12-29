# Evaluation: llm (openai/gpt-oss-120b), first run

Run on 29 December 2026, before the parsing and grouping fixes. Kept unchanged as the held-out score.

## Provided inbox (15 emails)

| Check | Correct |
|---|---|
| category | 15/15 |
| grouping | 13/13 |
| next_step | 13/13 |
| brand | 9/9 |
| contact | 1/1 |
| fee | 13/13 |
| payment_type | 13/13 |
| deliverables | 13/13 |
| deadline | 13/13 |
| usage_months | 1/1 |
| required flags | 14/14 |
| no unexpected flags | 13/13 |

No misses.

15 model calls, 4.25 s, 657 input and 437 output tokens per call.

## Held-out (11 emails)

| Check | Correct |
|---|---|
| category | 8/11 |
| grouping | 9/10 |
| next_step | 6/10 |
| brand | 5/6 |
| contact | 3/3 |
| fee | 8/10 |
| payment_type | 8/10 |
| deliverables | 9/10 |
| deadline | 4/5 |
| usage_months | 2/3 |
| no unexpected flags | 6/10 |
| required flags | 4/4 |

Misses:

- H-03 category: expected `scam_or_phishing`, got `deal_offer`
- H-06 category: expected `deal_offer`, got `needs_more_info`
- H-09 category: expected `spam`, got `scam_or_phishing`
- H-02 no unexpected flags: expected `[]`, got `['model_suspects_scam']`
- H-03 next_step: expected `report`, got `ask_for_details`
- H-03 fee: expected `None`, got `[200000, 'INR']`
- H-03 payment_type: expected `None`, got `cash`
- H-03 deliverables: expected `{}`, got `{'instagram_reel': 1}`
- H-03 no unexpected flags: expected `[]`, got `['product_unclear']`
- H-06 next_step: expected `accept`, got `ask_for_details`
- H-06 fee: expected `[80000, 'INR']`, got `None`
- H-06 payment_type: expected `cash`, got `None`
- H-06 no unexpected flags: expected `[]`, got `['fee_unreadable']`
- H-09 next_step: expected `ignore`, got `report`
- H-09 no unexpected flags: expected `[]`, got `['model_suspects_scam']`
- H-10+H-11 grouping: expected `['H-10', 'H-11']`, got `['H-11']`
- H-10+H-11 next_step: expected `accept`, got `ask_for_details`
- H-10+H-11 brand: expected `nimbusbags`, got `nimbus`
- H-10+H-11 deadline: expected `2026-12-10`, got `None`
- H-10+H-11 usage_months: expected `1`, got `None`

11 model calls, 7.02 s, 651 input and 408 output tokens per call.
