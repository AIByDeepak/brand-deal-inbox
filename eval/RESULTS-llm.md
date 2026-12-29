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


224.5 ms per email, no model calls.

**Some emails fell back to the regex baseline, so this is not a clean model score:**

- E-01: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-02: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-03: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-04: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-05: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-06: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-07: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-08: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-09: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-10: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-11: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-12: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-13: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-14: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- E-15: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')

## Held-out (11 emails)

| Check | Correct |
|---|---|
| category | 6/11 |
| grouping | 10/10 |
| next_step | 4/10 |
| brand | 5/6 |
| contact | 2/3 |
| fee | 5/10 |
| payment_type | 5/10 |
| deliverables | 7/10 |
| deadline | 5/5 |
| usage_months | 3/3 |
| no unexpected flags | 6/10 |
| required flags | 2/4 |

Misses:

- H-02 category: expected `scam_or_phishing`, got `deal_offer`
- H-03 category: expected `scam_or_phishing`, got `deal_offer`
- H-04 category: expected `not_a_fit`, got `deal_offer`
- H-06 category: expected `deal_offer`, got `needs_more_info`
- H-09 category: expected `spam`, got `needs_more_info`
- H-01 next_step: expected `accept`, got `ask_for_details`
- H-01 no unexpected flags: expected `[]`, got `['product_unclear']`
- H-02 next_step: expected `report`, got `ask_for_details`
- H-02 fee: expected `None`, got `[80000, 'INR']`
- H-02 payment_type: expected `None`, got `cash`
- H-02 deliverables: expected `{}`, got `{'instagram_reel': 2}`
- H-03 next_step: expected `report`, got `ask_for_details`
- H-03 fee: expected `None`, got `[200000, 'INR']`
- H-03 payment_type: expected `None`, got `cash`
- H-03 deliverables: expected `{}`, got `{'instagram_reel': 1}`
- H-03 no unexpected flags: expected `[]`, got `['product_unclear']`
- H-04 next_step: expected `decline`, got `ask_for_details`
- H-04 required flags: expected `exclusivity_conflict`, got `None`
- H-04 no unexpected flags: expected `[]`, got `['product_unclear']`
- H-06 next_step: expected `accept`, got `ask_for_details`
- H-06 brand: expected `loomleaf`, got `loomandleaf`
- H-06 contact: expected `anita`, got ``
- H-06 fee: expected `[80000, 'INR']`, got `None`
- H-06 payment_type: expected `cash`, got `None`
- H-06 deliverables: expected `{'instagram_reel': 2}`, got `{'instagram_reel': 1}`
- H-07 fee: expected `None`, got `[4000, 'INR']`
- H-07 payment_type: expected `gifting`, got `cash`
- H-07 required flags: expected `gifting_only`, got `None`
- H-07 no unexpected flags: expected `[]`, got `['below_rate']`
- H-09 next_step: expected `ignore`, got `ask_for_details`
- H-09 fee: expected `None`, got `[49, 'USD']`
- H-09 payment_type: expected `None`, got `cash`

202.1 ms per email, no model calls.

**Some emails fell back to the regex baseline, so this is not a clean model score:**

- H-01: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-02: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-03: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-04: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-05: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-06: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-07: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-08: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-09: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-10: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
- H-11: model failed, used regex baseline (model API returned HTTP 401: b'{"error":{"message":"Invalid API Key","type":"invalid_request_error","code":"invalid_api_key"}}\n')
