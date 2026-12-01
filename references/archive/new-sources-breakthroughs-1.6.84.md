# 1.6.84 Tumblr notes + thread union

Two anonymous first-party routes read different parts of the same public Tumblr conversation. research_tumblr_canonical_notes.py resolves a reblog to its canonical post and pages the site's notes API; research_tumblr_thread.py reads the in-page reply-thread API with real parent_id edges. This release adds research_tumblr_reply_union.py, which joins them conservatively by casefolded author, exact stripped text and whole-second timestamp. Overlapping replies keep both source labels and receive the thread id and parent edge.

Live post staff/832577330595643392 resolved to safety/832558375726366720. The canonical notes API read 235 replies (hint 273); both sort=desc and sort=asc exhausted with next=null and returned the same bounded window. The thread API read 86 replies (50 roots, 36 children). Exact join found 67 overlaps, 19 thread-only replies and 168 notes-only replies: **254 unique replies with 36 resolved parent-child edges**. No cookie, token, login state or browser profile was read.

The union is still complete=false. Service counts are hints; edited replies can fail the exact join; a public reply sample is not a full nested conversation tree.
