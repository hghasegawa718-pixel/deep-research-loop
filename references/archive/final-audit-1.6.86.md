# 1.6.86 Final audit

| Item | Result |
| --- | --- |
| Modified adapter | scripts/research_tieba_aiotieba.py |
| New defaults | --pages 10, --limit 30, --comment-limit 200 |
| Updated offline test | tests/test_tieba_deep_comments_1552.py, 1 passed |
| Live receipt | assets/live-receipts-1.6.86/tieba_default_full2/ |
| Receipt SHA-256 | 2bfd0f4de05bc5ae0c845516278dd8fba2d71aca8dec90d5e16e148505ec5cc2 |
| Coverage | 7 pages, 193 floors, 54 child comments, has_more=false |
| Errors | none; no CAPTCHA or login was encountered |
| Completion | complete=false |

The default call now reaches the public has_more end on the tested thread. Per-page envelopes and SHA-256 values are kept; the explicit 20-page run is a separate confirmation receipt. Hidden/deleted content and the platform's full internal tree remain outside this anonymous route.
