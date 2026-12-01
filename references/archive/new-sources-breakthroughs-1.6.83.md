# 1.6.83 YouTube root paging and real reply tree

The previous research_youtube_invidious_tree.py read only the first root page before following each parent's replies.continuation; live dQw4w9WgXcQ produced 52 nodes and 40 parent-child edges. The public root response also carries its own continuation. This release follows that cursor too, pages through root comments, deduplicates by comment id, then expands reply pages for parents with a reply hint. Signed continuations are used in memory and replaced by SHA-256 and length before disk.

Main live receipt: 6 root pages, 120 unique roots, 98 roots with reply hints, 30 reply pages, **359 nodes and 239 parent-child edges** (previous 52/40). Platform hint 2462490, still complete=false. A deeper run reached 541 nodes and 241 edges but Jina returned 429 on 69 reply pages; those failures are preserved as failures. The patched adapter stops immediately on HTTP 429. A post-patch smoke run produced 100 nodes / 40 edges with no 429.

No original continuation string appears in any receipt. No cookie, token, login state or browser profile was read; no identity rotation or rate-limit bypass was attempted.
