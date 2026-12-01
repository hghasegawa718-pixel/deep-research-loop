# Social platform route review for 1.3.1

Observed on 2026-11-17 from the same Windows host and through the bundled
private Agent Reach runtime. A login wall or challenge is a real platform state,
not proof that a different unauthenticated library can bypass it.

## Social source set

Facebook was already in the original twelve-platform catalog. The canonical
set remains:

`douyin, xiaohongshu, tieba, bilibili, weibo, x, youtube, tiktok, tumblr, instagram, facebook, reddit`

The package test reads `assets/social-routes.json` and fails if Facebook is
removed from that catalog.

## Actual bounded checks

| Platform | 1.3.1 observation | Integrated route | Remaining obstacle |
| --- | --- | --- | --- |
| Facebook | Public search returned 2 items | Agent Reach | Complete reactions and comment trees are not guaranteed |
| Reddit | Public search returned 2 items; public read previously passed | Agent Reach | Expanded reply completeness is unverified |
| X | `NEED_LOGIN` because `ct0` is absent | Agent Reach + normal login handoff | User-owned X session is required |
| Xiaohongshu | `NEED_LOGIN` at the real search wall | Agent Reach + normal login handoff | User-owned Xiaohongshu session is required |
| Instagram | `NEED_LOGIN` | Agent Reach + normal login handoff | User-owned Instagram session is required |
| Tieba | Public global search returned 3 candidates; one thread returned 2 bounded floors | `aiotieba` 4.8.4 | Samples do not prove the complete server-side reply tree |
| TikTok | Region notice or anti-bot response on selected pages | Public browser then bounded yt-dlp | Region and automation controls can block a page |
| Douyin | Public page may expose visible text; yt-dlp can request fresh cookies | Public browser then bounded yt-dlp | Fresh cookies or official-platform access may be required |
| Tumblr | First-party RSS returned 200 and parsed | RSS/feed reader | A feed window is not a complete archive |
| Bilibili | Metadata and a bounded media segment passed | yt-dlp | Search and comments can be blocked separately |
| YouTube | Metadata, bounded media, and captions passed | yt-dlp | Network/proxy availability can vary |
| Weibo | Public detail text passed | Public browser | Complete comment coverage is not guaranteed |

## Additional routes searched

- `instaloader/instaloader` 4.15.1, MIT: a real anonymous Instagram test was
  run on this host. It returned HTTP 403, then HTTP 401 with “Please wait a few
  minutes before you try again.” It does not remove the login boundary and was
  not bundled as a claimed fix.
- `davidteather/TikTok-Api` 7.3.5, MIT: installation succeeded, but the first
  launch required a separate Playwright Chromium download. Reusing it would add
  another large browser and still face TikTok region/anti-automation controls,
  so the existing public-browser plus yt-dlp route remains the narrow default.
- `vladkens/twscrape`, MIT: its documented model rotates authenticated X
  accounts. It does not create public access without accounts and therefore
  does not replace the normal user login handoff.
- `tamnd/x-cli`, AGPL-3.0: no API key is claimed, but it still depends on
  session material and has a different distribution license. It remains a
  reviewed external candidate rather than a bundled dependency.
- `jackwener/xiaohongshu-cli`: the repository exposes no detected license and
  its reverse-engineered actions still depend on login/session state. It was
  not copied into the plugin.
- Official TikTok Research API, Meta Content Library/Page public-content
  access, and X API are authorized-service routes. Their documentation does not
  grant this host access; eligibility, approval, scopes, and quotas are separate.

The package includes Agent Reach, aiotieba, OpenCLI, the OpenCLI extension, and
offline Python wheels. It intentionally does not distribute cookies, account
profiles, passwords, or a login bypass.
