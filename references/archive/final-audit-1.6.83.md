# 1.6.83 Final audit

| Item | Result |
| --- | --- |
| Modified adapter | scripts/research_youtube_invidious_tree.py |
| New offline test | tests/test_youtube_root_paging_1683.py, 2 passed |
| Main receipt | assets/live-receipts-1.6.83/youtube_root_tree/ |
| Main SHA-256 | a66d42d72dd194ad5cbd305616c2727b7a3de65dbf998b9be48b7d853b3f5f8a |
| Main coverage | 6 root pages / 120 roots / 30 reply pages / 359 nodes / 239 edges |
| Deep SHA-256 | 673cc9c6f4795f531a8e0ce8e068dbbab3f21920356593ba891987b9e0c9dbed |
| Deep boundary | 16 root pages / 300 roots / 100 reply pages / 541 nodes / 241 edges; 69 x 429 |
| Smoke SHA-256 | 034ff5f5ab1202faebbb6c8b38609976d1dbdff08d13f77fcb9e3a55b1e57522 |
| Smoke coverage | 3 root pages / 60 roots / 5 reply pages / 100 nodes / 40 edges, no 429 |
| Completion | complete=false |

All JSON and reader files replace continuation values with SHA-256 and length. HTTP 429 sets reply_stop_reason or root_stop_reason to rate_limited and ends further requests. Platform hint is a coverage clue only; a public Invidious instance is not a complete live tree.
