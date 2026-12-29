# Tumblr visible page MCP input and output

`parse_tumblr_visible_context(db, run_id, question_sha256, prompt_id, visible_json)` parses a string containing one `visible-tumblr-conversation-v1` object. Each call reloads and checks the current research consent in a database within the configured workspace, bound to the exact run, question hash, prompt, and selected Tumblr platform. Parsing uses no HTTP journal reservation, network request, browser access, or supplied local file path.

The JSON string is limited to 2,000,000 UTF-8 bytes. It contains these fields; the [parser](../scripts/adapters/tumblr/research_visible_tumblr.py) validates the precise contract:

| Field | Meaning and constraints |
| --- | --- |
| `schema` | Exactly `visible-tumblr-conversation-v1`. |
| `source_url` | A public Tumblr post URL matching `page_post.blog/id/url`. HTTPS only, first-party Tumblr host, no userinfo, port, query, or fragment. |
| `page_post` | Explicit `blog`, string `id`, `url`, visible `body`, `is_reblog_visible`, and `media_read:false`; displayed time is optional and remains display text. |
| `original_post` | Explicit original `blog/id/url/body`, `media_read:false`, optional title and observed body/time basis. For an original page it has the same identity and body as `page_post`. A reblog requires a different consistent original identity. |
| `source_family` | `visible_original_blog` and `visible_original_post_id` must match `original_post`; `comments_directly_target_page_post_verified:false`. This is a visible family anchor, not a server family ID. |
| `comments` | Supplied visible rows, at most 300. Each has a unique `comment[n]` locator, `author_blog/author_url`, actual `body`, original-author badge flag, optional display time, optional `displayed_under_locator`, and null server comment/parent IDs. Likes, reblogs, and original-post markers cannot be comment rows. |
| `coverage` | `selected_tab:"comments"`, `recommended_posts_included:false`, optional observed body/group counts, reported notes components, sort, expansions, and remaining buttons. Supplied visible counts must agree with the rows. |
| `notes_pagination_observation` | Optional separately observed original-blog pagination; repeated original-post markers remain excluded from comment bodies. |
| `tags_read` | Optional visible tag strings, without inferred tag authorship or stance. |

The result is `visible-tumblr-content-v1`, with canonical and observed source URLs, separate `page_post` and `original_post` body attribution, the visible original-family anchor, and each comment body, author, display locator, and display time. Empty or control-only bodies remain `body_visible:false` / `empty_or_unavailable`; they do not increase `visible_text_comment_bodies`.

`displayed_under_locator` is a GUI grouping observation, including whether the referenced row is in the returned subset. It never becomes a server parent ID, depth, or verified reply relation. Comments visible on a reblog page can share the original family's notes; they are not proven direct responses to that reblog's added wording. Authors, original-author badges, and all page/original identities must agree with their public URLs.

The output always keeps `complete:false`, `server_completeness:"unknown"`, null server IDs, no absolute dates, `browser_observation_attested_by_parser:false`, `new_transport_attempts:0`, and `execution_mode:"supplied_visible_export_parse"`. Matching displayed counts and zero remaining expansion buttons do not certify complete server notes. Media and stance are not inferred.

SDK acceptance separately replayed two earlier ordinary guest-browser observations: a reblog page with original-family notes supplied 14 text bodies (5 GUI ungrouped, 9 grouped), and an original page followed from the global keyword search supplied 7 ungrouped text bodies. These are two different original families, giving 21 supplied text rows. Their raw posts, comments, fixtures and SDK receipts remain in the research workspace and are not part of this skill payload. The separately opened original of the first family must not add another 14. This parser does not add a live Tumblr search, notes API, RSS-comment reader, or native-chat connection.
