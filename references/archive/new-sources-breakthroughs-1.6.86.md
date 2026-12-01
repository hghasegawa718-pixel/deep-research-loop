# 1.6.86 Tieba public thread paging

The Tieba adapter already supported has_more paging, but its defaults (1 page, 10 floors) stopped long before the public window ended. This release raises the defaults to 10 pages and 30 floors per page, so an ordinary thread call follows the site-owned has_more cursor to its end while still bounded by explicit limits.

Live thread 10834691961 with no extra paging flags: 7 pages read, has_more=false, 193 floors and 54 embedded child comments; no errors or CAPTCHA. An explicit 20-page run reached the identical 193/54 window. Receipt: assets/live-receipts-1.6.86/tieba_default_full2/, SHA-256 2bfd0f4de05bc5ae0c845516278dd8fba2d71aca8dec90d5e16e148505ec5cc2. Each page has its own envelope receipt and SHA-256.

This removes the former bounded-sample gap for the public window of this thread. Hidden, deleted or login-only content remains outside the anonymous route, so the result is still complete=false and service totals are not claimed as full coverage.
