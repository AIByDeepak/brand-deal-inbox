# Evaluation: llm (openai/gpt-oss-120b)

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


All model replies came from the cache. Use --no-cache to measure time and tokens.

## Held-out (11 emails)

| Check | Correct |
|---|---|
| category | 9/11 |
| grouping | 10/10 |
| next_step | 8/10 |
| brand | 6/6 |
| contact | 3/3 |
| fee | 9/10 |
| payment_type | 9/10 |
| deliverables | 9/10 |
| deadline | 5/5 |
| usage_months | 3/3 |
| no unexpected flags | 7/10 |
| required flags | 4/4 |

Misses:

- H-03 category: expected `scam_or_phishing`, got `deal_offer`
- H-09 category: expected `spam`, got `scam_or_phishing`
- H-02 no unexpected flags: expected `[]`, got `['model_suspects_scam']`
- H-03 next_step: expected `report`, got `ask_for_details`
- H-03 fee: expected `None`, got `[200000, 'INR']`
- H-03 payment_type: expected `None`, got `cash`
- H-03 deliverables: expected `{}`, got `{'instagram_reel': 1}`
- H-03 no unexpected flags: expected `[]`, got `['product_unclear']`
- H-09 next_step: expected `ignore`, got `report`
- H-09 no unexpected flags: expected `[]`, got `['model_suspects_scam']`

All model replies came from the cache. Use --no-cache to measure time and tokens.
