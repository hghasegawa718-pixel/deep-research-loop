# Known-post public metadata fallback

Use `scripts/adapters/misc/research_public_metadata.py` when the research already has a
canonical public X, Reddit, YouTube or TikTok URL and the normal account-backed
route is unavailable. It accepts only known public object URLs, performs no
retry and never imports cookies, tokens, passwords or browser profiles.

```text
python scripts/adapters/misc/research_public_metadata.py --platform x --url https://x.com/OpenAI/status/2122123437141553630 --output-dir task/x-metadata
python scripts/adapters/misc/research_public_metadata.py --platform reddit --url https://www.reddit.com/r/example/comments/abc123/title/ --output-dir task/reddit-metadata
python scripts/adapters/misc/research_public_metadata.py --platform youtube --url https://www.youtube.com/watch?v=VIDEOID --output-dir task/youtube-metadata
python scripts/adapters/misc/research_public_metadata.py --platform tiktok --url https://www.tiktok.com/@account/video/123 --output-dir task/tiktok-metadata
```

The output is `public-metadata-result.json` plus the bounded public response.
X first requests the public syndication `tweet-result` endpoint and falls back
to public oEmbed. The syndication result can include one tweet's public text,
creation time, author, favourite count, advertised conversation count and
expanded links. Reddit and YouTube use oEmbed metadata. TikTok oEmbed is treated
as a successful route only if it returns the requested object; a redirect to a
region or access page is recorded as `region_or_access_limited`.

These are separate scopes:

- One X tweet is not a profile timeline, search result or complete thread.
- The advertised conversation count is not proof of complete reply retrieval.
- Reddit oEmbed is title/author metadata, not post body or comments.
- YouTube oEmbed is identity metadata, not captions, transcript or comments.
- A TikTok redirect records the current access path and does not prove deletion.
- Public metadata does not make a site-wide search possible.
