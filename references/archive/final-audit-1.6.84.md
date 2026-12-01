# 1.6.84 Final audit

| Item | Result |
| --- | --- |
| New adapter | scripts/research_tumblr_reply_union.py |
| Modified adapter | scripts/research_tumblr_notes.py now reads sort=desc and sort=asc |
| New offline test | tests/test_tumblr_reply_union_1684.py, 1 passed |
| Notes receipt | assets/live-receipts-1.6.84/tumblr_canonical_both/ |
| Thread receipt | assets/live-receipts-1.6.84/tumblr_thread_deep/ |
| Union receipt | assets/live-receipts-1.6.84/tumblr_reply_union/ |
| Union SHA-256 | dc95bdf951caf67272a41429a25f332cd029f954c360d778b3b0c3610c07511b |
| Coverage | 235 notes replies + 86 thread replies, 67 overlap, 19 thread-only, 254 unique |
| Parent edges | 36 total, 36 resolved |
| Completion | complete=false |

Both original receipts are referenced with byte size and SHA-256. The exact join never merges by text alone; author and whole-second timestamp must also match. HTTP/sort exploration showed both directions end with next=null on the same 235-reply window, recorded as an interface-level boundary rather than a full-tree claim.
