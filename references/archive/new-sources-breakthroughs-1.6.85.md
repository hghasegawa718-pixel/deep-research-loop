# 1.6.85 B站 dynamic reply tree depth

The previous 20-page budget on dynamic 1270116370284019812 stopped at 1006 nodes and 507 parent edges against a 1199 hint. A deeper run reached 1161 nodes and 593 edges by raising root pages to 40 and child pages to 10. Both public root sorts (mode=2 and mode=3) independently reach 568 roots. A transient empty mode=3 page had is_end=false and an advancing next cursor; the adapter now continues through a bounded number of such pages instead of treating them as exhaustion.

Live receipt: assets/live-receipts-1.6.85/bilibili_dynamic_tree_emptyfix/, SHA-256 0f7fbaf6a439c0f061f1589e4c626c80b205af27833fe72103486277c229db7f. Root pages and child pages retain raw JSON plus per-response SHA-256. The remaining 38 hinted nodes are not exposed by either anonymous sort; child expansion also ended with all available pages read. No login, cookie, token or browser profile was used, and the result remains complete=false.
