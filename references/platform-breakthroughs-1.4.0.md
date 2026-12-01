# Platform breakthroughs in 1.4.0

## Bilibili comments

`research_bilibili_comments.py` resolves BV/av IDs, reads the public video metadata and requests bounded comment pages from the public comment API. Live validation on `BV1yxX5BjEsB` returned 3 root comments and nested replies. Receipt: `work/social-v130/live-tests/bilibili-comments-v140`.

## YouTube comments

`research_video_ytdlp.py --mode comments` now prefers the bundled yt-dlp, disables extraction beyond one video and requests a bounded top-sorted comment sample. Live validation returned 5 comments for a public video. Receipt: `work/social-v130/live-tests/youtube-comments-v140`.

## Weibo hot search

`research_weibo_public.py` reads the public `ajax/side/hotSearch` endpoint without a login. Live validation returned 5 ranked topics. The same page can still be read for post text. Complete comments remain outside this route.

## Facebook public comments

Facebook was added to `research_public_browser.py`. The OpenAI public post returned the post body, a 38-comment count and several visible comment bodies in a bounded page sample. It is correctly marked partial because a login prompt is visible. Receipt: `work/social-v130/live-tests/facebook-public-browser-v140-bundled2`.

## Public search-index fallback

`research_public_index.py` performs site-restricted Agent Reach web discovery. Actual results:

- X: public mirror result contained an OpenAI tweet; a separate read returned the full short post.
- Instagram: NASA post description plus one visible comment.
- Xiaohongshu: known note body returned even though the native channel required login.
- Douyin: video title/date, visible comments and view-count hint.
- Reddit: topic post plus several top-level comment excerpts.

Receipts are under `work/social-v130/live-tests/` using the prefixes `x-public`, `instagram-public`, `xhs-index-comments`, `douyin-public`, `reddit-public-index-comments`, and `public-index-x-v140`.

## Known-post public metadata without login

`research_public_metadata.py` adds a known-link route independent of the normal
X session. On 2026-11-17 the X syndication endpoint returned the OpenAI post
`2122123437141553630` with its text, creation time, author, public favourite
count, advertised conversation count and expanded destination URL. The raw
public JSON is retained separately. Receipt:
`work/social-v130/live-tests/x-public-metadata-v140`.

The same bounded route returned a Reddit oEmbed identity for a public post and
recorded that oEmbed does not provide the body or comments. Receipt:
`work/social-v130/live-tests/reddit-public-metadata-v140`.

## TikTok REA redirect confinement

REA passively observed the known TikTok URL issue a `302` to
`https://www.tiktok.com/in/about`, followed by a public region notice. The
capture evidence is
`ev_3fa6c0985cc83191cf356ca9a8a470ec88e51c5af014c7207686bd01dd3a8205`
in `work/social-v130/rea-tiktok-evidence.json`. No video/comment API ran before
the redirect. A second probe through public oEmbed reproduced the same redirect.
Receipt: `work/social-v130/live-tests/tiktok-public-metadata-v140`.

## Complete local toolchain

The plugin now includes the CloakBrowser Windows archive, Node.js, Playwright browser modules, FFmpeg/ffprobe and all Python wheels. `research_agent_reach_setup.py --install` creates the private venv and extracts the runtime tools; `--prepare-browser` extracts the browser and OpenCLI assets. The normal wrappers prepend these private tools to `PATH`.

## Remaining hard limits

TikTok region/anti-automation responses, X native search/profile timelines,
Xiaohongshu/Instagram native-session requirements, Weibo visitor verification
for some mobile comment calls, Tumblr HTML verification and completeness limits
for Reddit/Bilibili/YouTube comment trees remain real. Known X posts can now be
read through public syndication, but this does not bypass the native-session
requirements. None of these limits is bypassed by changing identity, cookies or
proxy state.
