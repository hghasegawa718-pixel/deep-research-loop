# 脚本路由索引

本文件由 `tools/build_router_index.py` 从 `scripts/research_*.py` 的 docstring 自动生成。
SKILL.md 只保留主干路由；完整脚本清单以本表为准。

- 脚本总数：316
- 平台分组：74

## bilibili（41）

| 脚本 | 用途 |
|---|---|
| `research_bilibili_all_layers.py` | Read all publicly exposed B站 danmaku layers for one video. |
| `research_bilibili_anonymous_comment_boundary.py` | Certify the anonymous public boundary of one Bilibili video comment corpus. |
| `research_bilibili_anonymous_route_boundary_1683.py` | Record B站 anonymous-comment route boundary for one dynamic/opus oid. |
| `research_bilibili_article.py` | Read public Bilibili articles (专栏) and their visible replies anonymously. |
| `research_bilibili_article_media.py` | Read a public B站 article (专栏) with its full text and original media. |
| `research_bilibili_article_wbi_tree.py` | Read a public B站 article and its WBI-signed comment tree anonymously. |
| `research_bilibili_bas_package.py` | Read B站 BAS/command danmaku from a public special-danmaku package. |
| `research_bilibili_comments.py` | Read bounded public Bilibili video comments through the public web API. |
| `research_bilibili_danmaku_boundary.py` | Certify the anonymous danmaku boundary for one B站 video. |
| `research_bilibili_danmaku_browser.py` | Capture B站 anonymous WBI danmaku segment responses from a public video. |
| `research_bilibili_danmaku_corpus.py` | Build a B站 danmaku corpus from saved anonymous layer receipts. |
| `research_bilibili_danmaku_direct_segments.py` | Read B站 danmaku directly from public segmented protobuf endpoint. |
| `research_bilibili_danmaku_meta.py` | Read anonymous B站 danmaku metadata, including BAS and command pointers. |
| `research_bilibili_danmaku_segments.py` | Read public B站 danmaku through the anonymous segmented protobuf endpoint. |
| `research_bilibili_danmaku_union.py` | Union anonymous B站 segmented danmaku with command/interactive entries. |
| `research_bilibili_danmaku_wbi_app.py` | Read B站 danmaku through WBI public segments with one explicit APP fallback. |
| `research_bilibili_danmaku_xml.py` | Read public Bilibili danmaku XML in one anonymous request. |
| `research_bilibili_dual_cursor_tree.py` | Recover a maximal anonymous Bilibili comment tree with both child cursors. |
| `research_bilibili_dynamic_browser.py` | Read public B站 user dynamics through the site's own anonymous browser. |
| `research_bilibili_dynamic_browser_comments.py` | Read B站 dynamic comments through the site's own WBI-signed browser request. |
| `research_bilibili_dynamic_ceiling.py` | Reproducible anonymous-ceiling probe for one Bilibili dynamic comment tree. |
| `research_bilibili_dynamic_comments.py` | Read public comments on a Bilibili dynamic through the reply/main API. |
| `research_bilibili_dynamic_gate_1785.py` | — |
| `research_bilibili_dynamic_guest_limit.py` | Record the anonymous guest-limit boundary for one B站 dynamic comment tree. |
| `research_bilibili_dynamic_media.py` | Download and expose all public media inside a B站 dynamic for model review. |
| `research_bilibili_dynamic_offset_window_1184.py` | Read Bilibili dynamic root comments with the server-issued WBI offset cursor. |
| `research_bilibili_dynamic_oid_comments.py` | Resolve a B站 dynamic/opus id to its real comment oid and read public comments. |
| `research_bilibili_dynamic_pn_boundary.py` | Record the anonymous WBI pagination_str PN boundary on a Bilibili dynamic. |
| `research_bilibili_dynamic_reply_tree.py` | Read a B站 dynamic comment tree through anonymous public web endpoints. |
| `research_bilibili_dynamic_route_probe.py` | Bounded anonymous route probe for one Bilibili dynamic comment thread. |
| `research_bilibili_dynamic_tree_full.py` | Read a Bilibili dynamic comment tree with the cursor its type supports. |
| `research_bilibili_dynamic_union.py` | Union anonymous B站 dynamic comment tree results from multiple sort windows. |
| `research_bilibili_dynamic_window_recheck.py` | Recheck the B站 dynamic comment anonymous window with a site visitor session. |
| `research_bilibili_guest_limit_routes.py` | Exhaust anonymous public Bilibili comment routes for one dynamic/opus oid. |
| `research_bilibili_legacy_reply_boundary_1182.py` | Probe the legacy public Bilibili reply endpoint without credentials. |
| `research_bilibili_main_roots.py` | Read public Bilibili video comments through the non-WBI main endpoint. |
| `research_bilibili_union_tree.py` | Build a bounded Bilibili tree from WBI sort union roots plus public child pages. |
| `research_bilibili_wbi_comments.py` | Read Bilibili root comments with the public WBI-signed endpoint. |
| `research_bilibili_wbi_search.py` | Anonymous Bilibili video search through the WBI-signed public web API. |
| `research_bilibili_wbi_typed_comments.py` | Read public Bilibili typed comment trees via the site's WBI-signed endpoint. |
| `research_bilibili_wbi_union.py` | Merge B站 public WBI root comments from both sort orders. |

## instagram（18）

| 脚本 | 用途 |
|---|---|
| `research_instagram_adlicio.py` | Read a bounded public Instagram comment sample through a public viewer. |
| `research_instagram_anon_comments.py` | Read Instagram public comments through the site's anonymous Relay pagination. |
| `research_instagram_child_docid_1794.py` | — |
| `research_instagram_comment_union.py` | Merge anonymous public Instagram comment receipts by comment id. |
| `research_instagram_current_docids.py` | Discover current public Instagram comment GraphQL doc ids from site bundles. |
| `research_instagram_embed.py` | Read bounded public Instagram post metadata from the anonymous embed page. |
| `research_instagram_embed_rest_boundary_1183.py` | Record the anonymous Instagram embed-to-REST comment boundary. |
| `research_instagram_graphql_union_input.py` | Normalize an Instagram public GraphQL comment result for the comment-union adapter. |
| `research_instagram_http_comments.py` | Read anonymous Instagram comments from the logged-out post SSR payload over plain HTTP. |
| `research_instagram_igwatcher_replies.py` | Anonymous Instagram comment replies through IgWatcher's public widget API. |
| `research_instagram_jina_comments.py` | Read bounded public Instagram comments from a post page via Jina reader. |
| `research_instagram_loggedout_comments.py` | Read public Instagram comments through a fresh logged-out web session. |
| `research_instagram_proxy_recovery_1791.py` | — |
| `research_instagram_public_graphql.py` | Anonymous public Instagram GraphQL reader (comments, post, search). |
| `research_instagram_public_posts.py` | Anonymous Instagram public profile posts through IgWatcher's signed public API. |
| `research_instagram_ssr_comments.py` | Read anonymous Instagram comments embedded in the logged-out post SSR payload. |
| `research_instagram_toolzer_union.py` | Union the bundled ToolzerHub logged-out Instagram comment window with an existing receipt. |
| `research_instagram_video_media.py` | Read a public Instagram Reel/post video anonymously from its embed page. |

## wechat（16）

| 脚本 | 用途 |
|---|---|
| `research_wechat_channels.py` | Read a public WeChat Channels (视频号) short-link feed anonymously. |
| `research_wechat_channels_comment_gate.py` | Record the anonymous comment boundary of a public WeChat Channels feed. |
| `research_wechat_channels_gate_1784.py` | — |
| `research_wechat_channels_preview_api.py` | Read a public WeChat Channels feed through the anonymous finder-preview API. |
| `research_wechat_channels_video_media.py` | — |
| `research_wechat_comment_boundary.py` | Record the anonymous boundary for WeChat official-account article comments. |
| `research_wechat_comment_jina.py` | Probe WeChat article comment endpoints through the public Jina Reader. |
| `research_wechat_comment_token_variants.py` | Record WeChat comment endpoint boundary with empty site-issued token variants. |
| `research_wechat_comment_wayback_boundary.py` | Certify the anonymous WeChat article-comment boundary. |
| `research_wechat_gate_1781.py` | — |
| `research_wechat_index_body.py` | Resolve public 微信公众号 articles from public WeChat/Baidu search indexes. |
| `research_wechat_message_digest.py` | Read publicly published WeChat 留言回复汇总 digests without login. |
| `research_wechat_mp_article.py` | Read a public WeChat Official Account article from mp.weixin.qq.com. |
| `research_wechat_search.py` | Anonymous WeChat article search through the public Sogou WeChat index. |
| `research_wechat_search_baidu.py` | Anonymous 微信公众号 search fallback through the public Baidu site: index. |
| `research_wechat_token_boundary_1795.py` | — |

## reddit（14）

| 脚本 | 用途 |
|---|---|
| `research_reddit_adlicio.py` | Read a bounded public Reddit post comment sample through a public viewer. |
| `research_reddit_archive.py` | Read a Reddit post's public comment tree from Arctic Shift. |
| `research_reddit_archive_union.py` | Merge two credential-free public Reddit comment archives. |
| `research_reddit_arctic_window.py` | Read a Reddit post's archived comments through Arctic Shift time windows. |
| `research_reddit_fetcher.py` | Plan one audited reddit.fetcher.sh licensed call; no automatic payment. |
| `research_reddit_gql.py` | Read public Reddit posts and comments through the Android app's anonymous GraphQL. |
| `research_reddit_public.py` | Bounded, credential-free attempt at Reddit's ordinary public JSON endpoint. |
| `research_reddit_public_endpoints_1179.py` | Fresh anonymous Reddit endpoint boundaries (1.6.179). |
| `research_reddit_read.py` | Read a public Reddit post with a documented fallback chain. |
| `research_reddit_receipt_union.py` | Deterministically union comment nodes from several bounded Reddit GQL receipts. |
| `research_reddit_redlib.py` | Read public Reddit comment trees through public Redlib frontends. |
| `research_reddit_redlib_jina.py` | Read public Reddit comment trees via official Redlib instances over Jina Reader. |
| `research_reddit_shreddit_boundary.py` | Probe keyless Reddit shreddit comment partials and public-reader fallback. |
| `research_reddit_video_media.py` | Read a public Reddit-hosted video anonymously and perform full media extraction. |

## douyin（13）

| 脚本 | 用途 |
|---|---|
| `research_douyin_abogus.py` | Offline-first Douyin a_bogus signer + deep comment pagination adapter. |
| `research_douyin_browser_api.py` | Read public Douyin comments through the page's own same-origin fetch. |
| `research_douyin_child_replies_sfkj.py` | Read a bounded Douyin child-reply page through a keyless public signer. |
| `research_douyin_comments.py` | Read a bounded public Douyin comment window without user login state. |
| `research_douyin_complete_reply_tree.py` | Rebuild complete Douyin reply trees from the public v2 web reply endpoint. |
| `research_douyin_native_scroll.py` | Bounded Douyin comments from the page's own signed request stream. |
| `research_douyin_parent_gate_1788.py` | — |
| `research_douyin_reply_boundary.py` | Record Douyin reply boundaries with a fresh root comment id. |
| `research_douyin_reply_gate.py` | Record whether anonymous Douyin reply expansion issues a public RPC. |
| `research_douyin_reply_tree_sfkj.py` | Close one Douyin anonymous reply tree through the keyless signer route. |
| `research_douyin_video.py` | Download a public Douyin video via the anonymous browser's media URL. |
| `research_douyin_video_media.py` | — |
| `research_douyin_window_union.py` | Deterministically union bounded anonymous Douyin comment windows by cid. |

## x（12）

| 脚本 | 用途 |
|---|---|
| `research_x_adlicio_profile.py` | Read a bounded public X profile sample through a public viewer. |
| `research_x_cli.py` | Read public X surfaces with the bundled x-cli binary, anonymously. |
| `research_x_gql_hash_discovery.py` | Discover X's current logged-out SearchByRawQuery GraphQL hash and test guest access. |
| `research_x_guest_gql.py` | Read public X timelines through X's anonymous guest GraphQL route. |
| `research_x_nitter_search_recovery.py` | Recover anonymous X search through a freshly verified public Nitter RSS instance. |
| `research_x_nitter_search_union.py` | Union anonymous X search across several freshly verified Nitter RSS mirrors. |
| `research_x_public.py` | Read bounded public X content through FxTwitter's credential-free v2 API. |
| `research_x_syndication_timeline.py` | Read a public X profile timeline from the site's anonymous syndication embed. |
| `research_x_timeline_gate_1786.py` | — |
| `research_x_twitterviewer.py` | Read public X conversation replies through the anonymous TwitterViewer API. |
| `research_x_video_media.py` | Read public X/Twitter post video anonymously via FxTwitter metadata. |
| `research_x_xcrap.py` | Read a bounded public X sample through XCrap's keyless public API. |

## tumblr（11）

| 脚本 | 用途 |
|---|---|
| `research_tumblr_bare_embed_boundary.py` | Record the anonymous Tumblr bare-post embed boundary without keeping tokens. |
| `research_tumblr_canonical_notes.py` | Resolve a public Tumblr reblog to its canonical post, then read its notes. |
| `research_tumblr_notes.py` | Read public Tumblr notes/replies through the site's own anonymous page API. |
| `research_tumblr_oembed.py` | Read bounded Tumblr oEmbed metadata for one known public post URL. |
| `research_tumblr_post.py` | Read one public Tumblr post from its first-party server-rendered page. |
| `research_tumblr_post_media.py` | Read public Tumblr post images from the canonical path, anonymously. |
| `research_tumblr_public.py` | Standalone CLI for the first-party public Tumblr RSS reader. |
| `research_tumblr_readv1.py` | Read a public Tumblr post through its first-party v1 read endpoint. |
| `research_tumblr_reply_union.py` | Union anonymous Tumblr notes and first-party reply-thread receipts. |
| `research_tumblr_resolve.py` | Resolve a bare Tumblr /post/<id> URL through public index results. |
| `research_tumblr_thread.py` | Read public Tumblr reply threads through the site's anonymous in-page API. |

## weibo（11）

| 脚本 | 用途 |
|---|---|
| `research_weibo_comments.py` | Read bounded public Weibo comments and embedded replies without credentials. |
| `research_weibo_deep_param_gate_1787.py` | — |
| `research_weibo_jina_hotflow.py` | Anonymous Weibo hot-comment fallback through the public Jina Reader. |
| `research_weibo_new_param_probe.py` | Bounded anonymous parameter probe for Weibo deep comments. |
| `research_weibo_pc_search.py` | Anonymous Weibo PC search through the public statuses/search endpoint. |
| `research_weibo_public.py` | Read the public Weibo hot-search endpoint without account credentials. |
| `research_weibo_receipt_union.py` | Deterministically union bounded anonymous Weibo comment receipts by max_id_type. |
| `research_weibo_search.py` | Anonymous Weibo search: expand across mobile tabs and related topics. |
| `research_weibo_service_gate_1787.py` | Record anonymous access status of public Weibo comment service candidates. |
| `research_weibo_video_media.py` | Read a public Weibo video anonymously and perform full media extraction. |
| `research_weibo_visitor_boundary.py` | Test whether site-minted anonymous Weibo visitor cookies unlock deep comments. |

## kuaishou（10）

| 脚本 | 用途 |
|---|---|
| `research_kuaishou_amagi_comments.py` | Bounded anonymous 快手 comments through the bundled amagi H5 signer. |
| `research_kuaishou_comment_ceiling.py` | Re-run and summarize the current anonymous Kuaishou comment ceiling. |
| `research_kuaishou_comment_closure.py` | Close a 快手 public comment tree by decomposing the service hint. |
| `research_kuaishou_comment_gate_1789.py` | — |
| `research_kuaishou_comment_union.py` | Union anonymous Kuaishou comment receipts from tesla GraphQL and amagi H5. |
| `research_kuaishou_dom_comments.py` | Read public Kuaishou video comments from the rendered desktop page. |
| `research_kuaishou_h5_photo.py` | Read public Kuaishou video metadata through the unsigned H5REST endpoint. |
| `research_kuaishou_sub_gate.py` | Record and project the anonymous Kuaishou sub-comment window from the site's own UI. |
| `research_kuaishou_tesla_tree.py` | Read public Kuaishou root comments and their child replies anonymously. |
| `research_kuaishou_video_media.py` | — |

## nitter（10）

| 脚本 | 用途 |
|---|---|
| `research_nitter_instance_probe_1200.py` | One-shot anonymous probe of candidate Nitter search RSS instances. |
| `research_nitter_instance_probe_1203.py` | One-shot anonymous probe of Nitter search RSS instances found by public search. |
| `research_nitter_instances.py` | Discover a usable anonymous Nitter instance from a small public candidate set. |
| `research_nitter_public.py` | Read bounded public X pages through an anonymous Nitter instance. |
| `research_nitter_readiness.py` | Per-capability anonymous Nitter readiness probe. |
| `research_nitter_rss_union.py` | Deterministically union anonymous Nitter search RSS receipts. |
| `research_nitter_search_rss_1180.py` | Read anonymous public X search results through a Nitter search RSS route. |
| `research_nitter_thread_union_1646.py` | — |
| `research_nitter_timeline_union_1643.py` | — |
| `research_nitter_timeline_union_1644.py` | — |

## public（10）

| 脚本 | 用途 |
|---|---|
| `research_public_browser.py` | Read one public social page through an optional headed-browser bridge. |
| `research_public_egress_recovery_1790.py` | — |
| `research_public_egress_route.py` | Probe direct and optional local anonymous proxy routes for public URLs. |
| `research_public_fetch_batch.py` | Batch fetch public URLs into hashed receipts (stdlib only; no cookies/login). |
| `research_public_index.py` | Anonymous Agent Reach web search without recording CLI health state. |
| `research_public_metadata.py` | Read bounded public metadata for one known social post or video URL. |
| `research_public_reader.py` | Read a public page through the third-party Jina reader, without login state. |
| `research_public_reader_boundary_1189.py` | Fresh anonymous boundary receipts for X, WeChat comments and FxTwitter. |
| `research_public_source_reader.py` | Read selected public consumer/community pages through the Jina reader. |
| `research_public_text.py` | Isolated stdlib-only adapters for host web text and public Tumblr RSS. |

## tiktok（10）

| 脚本 | 用途 |
|---|---|
| `research_tiktok_adlicio.py` | Read a bounded public TikTok comment sample through a public viewer. |
| `research_tiktok_cli.py` | Read public TikTok metadata with the bundled tiktok-cli binary, anonymously. |
| `research_tiktok_cli_meta.py` | Read one public TikTok video record with the bundled Apache-2.0 tt CLI. |
| `research_tiktok_comment_union.py` | Union multiple anonymous TikTok signed-comment sweep receipts by comment id. |
| `research_tiktok_comments.py` | Read bounded public TikTok comments through the site's anonymous JSON API. |
| `research_tiktok_direct_replies.py` | Read TikTok public comment replies through the site's anonymous reply endpoint. |
| `research_tiktok_direct_window.py` | Read TikTok public comments through the site's own anonymous web comment list. |
| `research_tiktok_signed_comments.py` | Anonymous TikTok signed comment/reply reader with a vendored MIT scraper. |
| `research_tiktok_signed_media.py` | Anonymous TikTok signed video/metadata/caption reader with mandatory media review. |
| `research_tiktok_sort_variants.py` | Probe TikTok anonymous comment sort_type variants against one fixed exit. |

## zhihu（10）

| 脚本 | 用途 |
|---|---|
| `research_zhihu_answer_comments.py` | Read public Zhihu answer comments anonymously from the legacy first-party API. |
| `research_zhihu_article_comments.py` | Read public Zhihu article comments anonymously from the first-party comment API. |
| `research_zhihu_article_cursor_comments.py` | Read Zhihu article comments via cursor-style paging, anonymously. |
| `research_zhihu_comments.py` | Read public Zhihu answer comments through the endpoint used by Tardis pages. |
| `research_zhihu_proxy_window_1793.py` | — |
| `research_zhihu_question_answer_corpus.py` | Expand one public Zhihu question into answer comments read anonymously. |
| `research_zhihu_question_comment_boundary.py` | Record the anonymous boundary for Zhihu question comments. |
| `research_zhihu_question_hot_comments.py` | Read anonymously rendered Zhihu question hot comments from initialData. |
| `research_zhihu_salt_market.py` | Anonymous Zhihu Salt Market catalog, section and free media reader. |
| `research_zhihu_tardis.py` | Read public Zhihu answer/article text from the official Tardis SSR mirror. |

## xhs（8）

| 脚本 | 用途 |
|---|---|
| `research_xhs_api.py` | Read Xiaohongshu note comments/sub-comments via the bundled xiaohongshu-cli guest runtime. |
| `research_xhs_browser.py` | Read public Xiaohongshu note comments from an ephemeral stealth browser. |
| `research_xhs_comment_boundary.py` | Record the anonymous XHS/rednote comment-window boundary for one public note. |
| `research_xhs_dom_full.py` | Deep anonymous DOM extraction for Xiaohongshu/rednote public note comments. |
| `research_xhs_note_media.py` | Read public Xiaohongshu note media (video/images) anonymously. |
| `research_xhs_notes.py` | Discover and read public Xiaohongshu notes via the bundled browser bridge. |
| `research_xhs_rednote_comments.py` | Read XHS/rednote public note comments and replies via the current anonymous API host. |
| `research_xhs_ssr_state.py` | Read a public Xiaohongshu/rednote note's inline SSR state over plain HTTP. |

## youtube（8）

| 脚本 | 用途 |
|---|---|
| `research_youtube_comment_union.py` | Union two anonymous YouTube comment samples by comment ID. |
| `research_youtube_comments_api.py` | Read public YouTube comments through the site's anonymous Innertube next API. |
| `research_youtube_invidious_direct_tree.py` | Read YouTube comment parent/child structure directly from a public Invidious instance. |
| `research_youtube_invidious_tree.py` | Read YouTube comment parent/child structure via public Invidious over Jina Reader. |
| `research_youtube_invidious_union.py` | Union saved anonymous YouTube comment receipts by comment id. |
| `research_youtube_nested_tree.py` | Project a YouTube union receipt into an explicit parent/child tree. |
| `research_youtube_piped_tree.py` | Read YouTube comment parent/child pages from public Piped API instances. |
| `research_youtube_transcript.py` | Read bounded excerpts from an explicitly supplied browser YouTube transcript. |

## anonymous（6）

| 脚本 | 用途 |
|---|---|
| `research_anonymous_boundary.py` | Save reproducible anonymous boundary receipts for gated public sources. |
| `research_anonymous_boundary_1658.py` | Collect hash-bound anonymous boundary receipts for public platform endpoints. |
| `research_anonymous_boundary_certifier.py` | Certify an anonymous boundary from a hash-bound receipt manifest. |
| `research_anonymous_boundary_refresh_1185.py` | Fresh anonymous boundary receipts for X, WeChat comments and FxTwitter. |
| `research_anonymous_boundary_refresh_1213.py` | One-shot anonymous interface boundaries refreshed in turn 1213. |
| `research_anonymous_route_boundaries_1178.py` | Fresh anonymous route boundaries for five public endpoints (1.6.178). |

## facebook（6）

| 脚本 | 用途 |
|---|---|
| `research_facebook_adlicio.py` | Read a bounded public Facebook post comment sample through a public viewer. |
| `research_facebook_cli.py` | Read public Facebook posts, comments and reactions with the bundled fb CLI. |
| `research_facebook_comment_plugin_boundary.py` | Record the anonymous Facebook comment-plugin boundary with SHA-256 receipts. |
| `research_facebook_jina_comments.py` | Read a bounded public comment/reply sample from a Facebook post via Jina. |
| `research_facebook_mobile_replies.py` | Read public Facebook reply bodies from the anonymous mobile page. |
| `research_facebook_reply_union.py` | Merge Facebook public root comments with anonymous mobile reply windows. |

## dianping（5）

| 脚本 | 用途 |
|---|---|
| `research_dianping_boundary_recheck.py` | Fresh anonymous Dianping/Meituan review-gate boundary probe. |
| `research_dianping_gate_1782.py` | — |
| `research_dianping_rank.py` | Read a public Dianping (大众点评) ranklist page's inline SSR state anonymously. |
| `research_dianping_rank_pages.py` | Read more public Dianping ranklist rows through anonymous start windows. |
| `research_dianping_review_boundary.py` | Record anonymous Dianping public review-endpoint boundaries. |

## visible（5）

| 脚本 | 用途 |
|---|---|
| `research_visible_domestic.py` | Pure parsers for supplied Weibo/Douyin visible exports; no I/O or inference. |
| `research_visible_social.py` | Parse explicitly supplied normal-browser visible exports. No fetch or hidden state. |
| `research_visible_tieba.py` | Pure stdlib parser for explicitly supplied normal-browser Tieba exports. |
| `research_visible_tumblr.py` | Pure stdlib parser for supplied visible-tumblr-conversation-v1 captures. |
| `research_visible_youtube.py` | Read-only parser for visible-youtube-video-v1; no fetch, files or hidden state. |

## ctrip（4）

| 脚本 | 用途 |
|---|---|
| `research_ctrip_ask.py` | Read public Ctrip Q&A and attraction reviews through the public reader. |
| `research_ctrip_ask_browser.py` | Read a public Ctrip Q&A page in an anonymous real browser. |
| `research_ctrip_comments.py` | Anonymous Ctrip public comment API adapter. |
| `research_ctrip_travel.py` | Read public Ctrip travel notes through a third-party public page reader. |

## douban（4）

| 脚本 | 用途 |
|---|---|
| `research_douban_comment_replies.py` | Read Douban group topic replies through the public mobile rexxar endpoints. |
| `research_douban_group_topic.py` | Read public Douban group topics and visible replies anonymously. |
| `research_douban_rexxar_tree.py` | Read a public Douban group topic's full comment tree through anonymous rexxar. |
| `research_douban_topic_closure.py` | Certify that a public Douban topic's anonymous comment corpus is closed. |

## jd（4）

| 脚本 | 用途 |
|---|---|
| `research_jd_alt_probe2_16240.py` | — |
| `research_jd_alt_probe_16240.py` | — |
| `research_jd_comment_gate.py` | Record the anonymous JD product-comment boundary from the site's own browser. |
| `research_jd_gate_1780.py` | — |

## mafengwo（4）

| 脚本 | 用途 |
|---|---|
| `research_mafengwo_anonymous_boundary.py` | Certify the anonymous boundary of a Mafengwo POI review corpus. |
| `research_mafengwo_poi_comments.py` | Anonymous Mafengwo POI comment adapter with two disjoint public windows. |
| `research_mafengwo_weng.py` | Read public Mafengwo short notes through a third-party public page reader. |
| `research_mafengwo_wxapp_closure_1775.py` | Anonymous Mafengwo POI comment closure through the public wxapp window. |

## qwen（4）

| 脚本 | 用途 |
|---|---|
| `research_qwen_openrouter.py` | One complete Qwen article request through OpenRouter. |
| `research_qwen_web_attempt.py` | Keep a Qwen web attempt resumable across chats without operating a browser. |
| `research_qwen_web_guest.py` | Qwen normal web guest writer with site-local storage recovery. |
| `research_qwen_writer.py` | Plan, then explicitly send one frozen whole-prompt request to official Qwen. |

## scrapling（4）

| 脚本 | 用途 |
|---|---|
| `research_scrapling_boundary_1776.py` | Scrapling full-feature boundary adapter for WeChat/Zhihu public pages. |
| `research_scrapling_doc_audit_1777.py` | Read the Scrapling full-documentation audit receipt without executing network calls. |
| `research_scrapling_full_gate.py` | Full documented Scrapling method gate, extending the legacy 26-method gate. |
| `research_scrapling_gate.py` | Mandatory Scrapling full-method gate for every platform research item. |

## social（4）

| 脚本 | 用途 |
|---|---|
| `research_social_compare.py` | Audit an explicit public-community comparison table; never infer opinion or truth. |
| `research_social_content.py` | Candidate Bilibili public detail and hot-comment reader; not installed. |
| `research_social_mcp.py` | Run-scoped read-only social content MCP (official mcp==1.26.0 SDK). |
| `research_social_search.py` | Plan per-platform searches and read three narrow public metadata/embed APIs. |

## amap（3）

| 脚本 | 用途 |
|---|---|
| `research_amap_gate_1778.py` | — |
| `research_amap_review_gate.py` | Record the anonymous Amap POI comment boundary from the site's own browser. |
| `research_amap_search_browser.py` | Capture the anonymous Amap search response through the site's own browser. |

## fliggy（3）

| 脚本 | 用途 |
|---|---|
| `research_fliggy_detail.py` | Read public Fliggy travel-product detail and visible reviews anonymously. |
| `research_fliggy_jina_detail.py` | Read a public Fliggy item detail page through Jina Reader as a fallback. |
| `research_fliggy_review_closure_1774.py` | Print the Fliggy anonymous review-closure receipt manifest. |

## qq（3）

| 脚本 | 用途 |
|---|---|
| `research_qq_channel.py` | Read public Tencent QQ Channel guild feeds and posts via a public reader. |
| `research_qq_channel_comments.py` | Read public Tencent QQ Channel post comments through the site's own browser. |
| `research_qq_channel_replies.py` | Read QQ Channel next-page replies through the site's anonymous RPC. |

## adlicio（2）

| 脚本 | 用途 |
|---|---|
| `research_adlicio_comments.py` | Anonymous public comment samples from Adlicio's public tool API. |
| `research_adlicio_reddit_search.py` | Anonymous Reddit comment search through Adlicio's public tool API. |

## agent（2）

| 脚本 | 用途 |
|---|---|
| `research_agent_reach.py` | Run one bounded read-only Agent Reach action and preserve its receipt. |
| `research_agent_reach_setup.py` | Validate and install the Agent Reach runtime bundled with this skill. |

## baidu（2）

| 脚本 | 用途 |
|---|---|
| `research_baidu_map_comments.py` | Read public Baidu Map POI comments through the site's choicepage API. |
| `research_baidu_map_places.py` | Read public Baidu Map POI search results, ratings and visible comments. |

## community（2）

| 脚本 | 用途 |
|---|---|
| `research_community.py` | Per-run optional community-source consent and executor admission checks. |
| `research_community_coverage.py` | Check current selected-platform search receipts and honest reading gaps. |

## cooperative（2）

| 脚本 | 用途 |
|---|---|
| `research_cooperative.py` | Optional cooperating-role host setup and idle phase changes; no model/network tools. |
| `research_cooperative_ledger.py` | Task-side canonical write gate using the frozen Skill's existing checker/writer. |

## external（2）

| 脚本 | 用途 |
|---|---|
| `research_external_writer.py` | Freeze a complete UTF-8 prompt; explicitly send at most one external request. |
| `research_external_writer_configured.py` | Launch the unchanged writer with the selected locally configured credential. |

## media（2）

| 脚本 | 用途 |
|---|---|
| `research_media_discovery_enforce.py` | Enforce mandatory media reading across social-platform receipts. |
| `research_media_full_read.py` | Force full media acquisition and information extraction for research. |

## piped（2）

| 脚本 | 用途 |
|---|---|
| `research_piped_instance_probe_1199.py` | One-shot anonymous probe of public Piped comment API instances. |
| `research_piped_instance_probe_1204.py` | One-shot anonymous probe of public Piped comment API instances. |

## smzdm（2）

| 脚本 | 用途 |
|---|---|
| `research_smzdm_article.py` | Read public SMZDM article pages with their visible comments and replies. |
| `research_smzdm_comments.py` | Read SMZDM article comments and replies through its public comment endpoint. |

## xianyu（2）

| 脚本 | 用途 |
|---|---|
| `research_xianyu_item_mtop.py` | Read public Xianyu item descriptions through the anonymous MTOP gateway. |
| `research_xianyu_recommend.py` | Discover Xianyu items through the anonymous recommendation feed on a known item page. |

## acquisition（1）

| 脚本 | 用途 |
|---|---|
| `research_acquisition_gap.py` | Targeted acquisition-gap adapters for info the ten-question audit could not fetch. |

## anon（1）

| 脚本 | 用途 |
|---|---|
| `research_anon_tweet.py` | Anonymous X/Instagram public reads through anonTweet's public BFF API. |

## apify（1）

| 脚本 | 用途 |
|---|---|
| `research_apify_actor.py` | Plan and optionally run one licensed Apify actor request. |

## boundary（1）

| 脚本 | 用途 |
|---|---|
| `research_boundary_refresh_1197.py` | One-shot interface-level boundaries observed in turn 1197. |

## commerce（1）

| 脚本 | 用途 |
|---|---|
| `research_commerce_review_boundary_1761.py` | Print the sanitized JD/Taobao anonymous boundary evidence manifest. |

## crawlfeed（1）

| 脚本 | 用途 |
|---|---|
| `research_crawlfeed.py` | Plan and optionally run one licensed Crawlfeed public-data request. |

## dashboard（1）

| 脚本 | 用途 |
|---|---|
| `research_dashboard.py` | Research progress/article projection, static export or loopback live viewer. |

## dataxapi（1）

| 脚本 | 用途 |
|---|---|
| `research_dataxapi.py` | Plan (and optionally make) one audited DataXAPI call for a research gap. |

## delivery（1）

| 脚本 | 用途 |
|---|---|
| `research_delivery_coverage.py` | Optional explicit claim disposition checks; never semantic approval. |

## egress（1）

| 脚本 | 用途 |
|---|---|
| `research_egress_boundary.py` | Record bounded anonymous egress evidence for public research endpoints. |

## everyinfra（1）

| 脚本 | 用途 |
|---|---|
| `research_everyinfra.py` | Plan and optionally make one audited EveryInfra licensed social-data call. |

## fetcher（1）

| 脚本 | 用途 |
|---|---|
| `research_fetcher_sh.py` | Plan one fetcher.sh licensed social-data request; send only with a user key. |

## frontier（1）

| 脚本 | 用途 |
|---|---|
| `research_frontier.py` | Optional source-duty review over existing runtime gaps/notes/leads/actions. |

## gate（1）

| 脚本 | 用途 |
|---|---|
| `research_gate_runtime_1792.py` | — |

## groq（1）

| 脚本 | 用途 |
|---|---|
| `research_groq_sdk_writer.py` | One deliberate Groq SDK recovery attempt; dry-run unless --send is present. |

## jina（1）

| 脚本 | 用途 |
|---|---|
| `research_jina_reader.py` | Public Jina Reader transport with the official China mirror first. |

## ledger（1）

| 脚本 | 用途 |
|---|---|
| `research_ledger.py` | Portable research-state checks and honest manuscript counts (stdlib only). |

## licensed（1）

| 脚本 | 用途 |
|---|---|
| `research_licensed_social.py` | Plan and optionally run one licensed social-data API request (Crawlora). |

## logged（1）

| 脚本 | 用途 |
|---|---|
| `research_logged_browser.py` | Read a public or user-authorized page in the local persistent browser. |

## manuscript（1）

| 脚本 | 用途 |
|---|---|
| `research_manuscript.py` | Assemble actual UTF-8 chapters into a durable, mechanically checked article. |

## platform（1）

| 脚本 | 用途 |
|---|---|
| `research_platform_search.py` | Robust public search across community platforms. |

## rea（1）

| 脚本 | 用途 |
|---|---|
| `research_rea_proxy_capture.py` | Prepare a proxy-aware Edge CDP target for REA browser scenario capture. |

## redlib（1）

| 脚本 | 用途 |
|---|---|
| `research_redlib_cursor.py` | Crawl one public Redlib instance's bounded comment cursors, anonymously. |

## resume（1）

| 脚本 | 用途 |
|---|---|
| `research_resume_pack.py` | Optional read-only runtime context plus hash-bound research-ledger retrieval index. |

## runtime（1）

| 脚本 | 用途 |
|---|---|
| `research_runtime.py` | Durable research dispatcher. Local readers execute; other tools use begin/finish. |

## socialfetch（1）

| 脚本 | 用途 |
|---|---|
| `research_socialfetch.py` | Thin adapter over the MIT-licensed, dependency-free socialfetch CLI. |

## socialtoai（1）

| 脚本 | 用途 |
|---|---|
| `research_socialtoai.py` | Plan (and optionally make) one audited SocialToAI call for a research gap. |

## sogou（1）

| 脚本 | 用途 |
|---|---|
| `research_sogou_wechat.py` | Read public Sogou WeChat search metadata without login or browser state. |

## state（1）

| 脚本 | 用途 |
|---|---|
| `research_state.py` | Cooperative research-state writer with prior-byte snapshots and record-ID preservation. |

## taobao（1）

| 脚本 | 用途 |
|---|---|
| `research_taobao_gate_1783.py` | — |

## tieba（1）

| 脚本 | 用途 |
|---|---|
| `research_tieba_aiotieba.py` | Read bounded public Baidu Tieba search results or thread posts with aiotieba. |

## video（1）

| 脚本 | 用途 |
|---|---|
| `research_video_ytdlp.py` | Search or download YouTube/Bilibili videos and read public TikTok/Instagram/Douyin |

## workbench（1）

| 脚本 | 用途 |
|---|---|
| `research_workbench.py` | Ensure a detached, loopback-only, read-only research workbench. |

## writing（1）

| 脚本 | 用途 |
|---|---|
| `research_writing_packet.py` | Freeze explicitly selected writing inputs; never sends them to a service. |

## zocialcomment（1）

| 脚本 | 用途 |
|---|---|
| `research_zocialcomment_comments.py` | Bounded anonymous comment samples from ZocialComment's public guest export BFF. |

