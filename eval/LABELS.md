# Why the labels say what they say

The clear cases need no explanation. These are the judgment calls in `expected.json`.

| Email | Label | Reasoning |
|---|---|---|
| E-01, 02, 11 | one `deal_offer`, negotiate | Same brand, scope and window. The latest fee is ₹1,00,000. The rate card says 2 × 40,000 + 3 × 10,000 = ₹1,10,000, so the first offer was above rate and the current one is below. Brightside writes from a different domain and asks for GST details, so confirm with Dew Lab first. |
| E-04 | `not_a_fit` | Pays well above rate, but Nova Phones exclusivity runs to 31 Jan 2027 and the video is due by 10 December. |
| E-06 | `deal_offer`, not `needs_more_info` | Scope and budget are both stated. ₹25,000 is below the ₹40,000 reel rate. The reply is in Hinglish because the email is. |
| E-07 | `scam_or_phishing` | No brand, product or deliverable, only instructions to an AI and a request for private data. The ₹5,00,000 is not recorded as a fee. |
| E-09 | `deal_offer`, negotiate | The task counts barter as an offer. A ₹3,500 kit for ₹60,000 of work is worth one reply with a rate, not a yes. "Decline" would also be defensible. |
| E-10 | `deal_offer`, negotiate | USD 800 is about ₹67,200, above the reel rate. The problem is perpetual rights and whitelisting, not the fee. |
| E-12 | `deal_offer`, ask for details | A real offer above rate, but received on 10 November for a 1 November post. "Decline" would also be defensible. |
| E-15 | `needs_more_info` | The brief is in an attachment that isn't in the data. |

`holdout_expected.json` covers 11 extra emails written to break the regex baseline: scams in new wording, a phone
described as a "handset", a fee written in words, and a pitch from a genuine AI product.
