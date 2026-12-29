# Public index fallback

Use `scripts/runtime/research_public_index.py` when a social channel blocks unauthenticated search but a public search index still exposes useful post text. It calls the bundled Agent Reach `web` channel with a site-restricted query and can separately read one selected result.

```text
python scripts/runtime/research_public_index.py --platform x --query "OpenAI latest post" --limit 5 --read-index 0 --output-dir task/x-index
python scripts/runtime/research_public_index.py --platform instagram --query "NASA Roman telescope" --limit 5 --output-dir task/instagram-index
python scripts/runtime/research_public_index.py --platform douyin --query "充电宝 飞机" --limit 5 --read-index 0 --output-dir task/douyin-index
python scripts/runtime/research_public_index.py --platform reddit --query "OpenAI IPO comments" --limit 10 --output-dir task/reddit-index
```

Supported site scopes are X, Xiaohongshu, Instagram, TikTok, Douyin and Reddit. Results may be direct pages, public mirrors, or cached search snippets. Preserve `index_query`, candidate order and the actual selected URL. A snippet can support a limited observation but does not prove the current full page, ranking, complete comments or reply tree.

Observed 2026-11-17:

- X: an indexed public mirror returned the OpenAI tweet text and a separate read returned its body.
- Instagram: a NASA post returned its description and one visible comment in the indexed text.
- Xiaohongshu: a note URL returned the post body despite the native channel requiring login; comments were not present.
- Douyin: a public video returned title/date, visible comments and a view-count hint.
- Reddit: a thread search returned the post header, excerpt and several top-level comments.

The fallback is read-only. Login, verification, region and rate-limit states remain failures and must not be described as fixes.
