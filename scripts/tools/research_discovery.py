"""Controller-owned anonymous search. Only extracted candidate metadata leaves this module."""
import json
import re
import time
from urllib.parse import urlencode, urlsplit

import research_rounds as rounds
from research_rounds import public, require

PROVIDERS = ('google', 'searxng', 'bing_cn', 'ddg_html', 'github', 'hn', 'wikipedia', 'openalex', 'crossref')
# Google + SearXNG are the default pair. Bing is a single sequential substitute only.
DEFAULT_PROVIDERS = ['google', 'searxng', 'bing_cn']


def _endpoint(name, q, language, limit):
    wiki_lang = language.split('-')[0].lower()
    if wiki_lang not in ('en', 'zh', 'ja', 'fr', 'de', 'es', 'it', 'ru', 'pt', 'ko'):
        wiki_lang = 'en'
    base, params = {
        'searxng': ('https://searx.be/search', dict(q=q, format='json', language=language)),
        'google': ('https://www.google.com/search', dict(q=q, hl=language, num=limit)),
        'bing_cn': ('https://cn.bing.com/search', dict(q=q, setlang=language)),
        'ddg_html': ('https://html.duckduckgo.com/html/', dict(q=q)),
        'github': ('https://api.github.com/search/repositories', dict(q=q, per_page=limit)),
        'hn': ('https://hn.algolia.com/api/v1/search', dict(query=q, tags='story', hitsPerPage=limit)),
        'wikipedia': (f'https://{wiki_lang}.wikipedia.org/w/api.php',
                      dict(action='opensearch', search=q, limit=limit, format='json')),
        'openalex': ('https://api.openalex.org/works', {'search': q, 'per-page': limit, 'select':'id,title,doi,primary_location'}),
        'crossref': ('https://api.crossref.org/works', dict(query=q, rows=limit, select='title,URL,DOI')),
    }[name]
    return base + '?' + urlencode(params)


def _extract(name, raw, endpoint):
    if name == 'searxng':
        data = json.loads(raw)
        rows = data.get('results') if isinstance(data, dict) else None
        require(isinstance(rows, list), 'INVALID_RESPONSE')
        for row in rows:
            if isinstance(row, dict):
                yield row.get('url'), row.get('title')
        return
    if name in ('google', 'bing_cn', 'ddg_html'):
        # Only reuse the shared parser. No external transport, warmup, cookies or endpoint overrides.
        from runtime import research_search_backends as engine
        host = urlsplit(endpoint).netloc
        hints = (engine.BING_HINTS if name == 'bing_cn' else engine.DDG_HINTS)
        if name == 'google':
            hints = engine.HtmlHints(title=('MjjYud','LC20lb','BNeawe','yuRUbf'),
                                     snippet=('VwiC3b','IsZvec','aCOpRe'),
                                     drop=('google.com/preferences','accounts.google.com','support.google.com'))
        rows = engine._parse_html_results(raw.decode('utf-8-sig'), 'https://' + host, hints,
                                          min_title_len=2, drop=hints.drop)
        if not rows:
            raise ValueError('NO_PARSEABLE_RESULTS')
        for row in rows:
            yield row['url'], row['title']
        return
    data = json.loads(raw)
    if name == 'wikipedia':
        if not isinstance(data, list) or len(data) != 4 or not isinstance(data[1], list) or not isinstance(data[3], list):
            raise ValueError('INVALID_RESPONSE')
        yield from zip(data[3], data[1], strict=True)
        return
    if name == 'crossref':
        data = data['message']
    rows = data[{'github':'items', 'crossref':'items', 'hn':'hits', 'openalex':'results'}[name]]
    if not isinstance(rows, list):
        raise ValueError('INVALID_RESPONSE')
    for row in rows:
        if name == 'github':
            yield row['html_url'], row['full_name']
        elif name == 'hn':
            yield row.get('url') or 'https://news.ycombinator.com/item?id=' + str(row['objectID']), row.get('title')
        elif name == 'openalex':
            yield (row.get('primary_location') or {}).get('landing_page_url') or row.get('doi') or row.get('id'), row.get('title')
        else:
            yield row.get('URL'), (row.get('title') or [None])[0]


def _attempt(name, query, language, limit, emit):
    url = _endpoint(name, query, language, limit)
    started = time.monotonic()
    row = dict(provider=name, started_at=rounds.now(), endpoint=url, results=[], count=0,
               raw_count=None, error=None, rejected=0)
    emit('search.start', f'{name} · {query}')
    try:
        raw = public.fetch_public(url)
        row.update(bytes=len(raw), response_sha256=rounds.digest(raw))
        results = list(_extract(name, raw, url))
        row.update(raw_count=len(results), truncated=len(results) > limit)
        for rank, (link, title) in enumerate(results[:limit], 1):
            try:
                url = public.validate_url(link)
                title = rounds.text(title, 'BAD_TITLE', maximum=4000)[:250]
            except ValueError:
                row['rejected'] += 1
                continue
            row['results'].append(dict(url=url, title=title, rank=rank))
        row['count'] = len(row['results'])
        if results and not row['count']:
            row['error'] = 'NO_USABLE_RESULTS'
    except ImportError:
        row['error'] = 'SEARCH_PARSER_MISSING'
    except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError, RecursionError) as exc:
        row['error'] = (public.failure_code(exc) if 'response_sha256' not in row else
                        'NO_PARSEABLE_RESULTS' if str(exc) == 'NO_PARSEABLE_RESULTS' else 'INVALID_RESPONSE')
    row.update(finished_at=rounds.now(), elapsed_ms=round((time.monotonic()-started)*1000))
    emit('search.end', f"{name} · {row['error'] or str(row['count'])+' 条'} · {row['elapsed_ms']} ms")
    return row


def _awr_leads(receipt, stops):
    """Project a supplied find/list receipt to leads. Never import text, evidence or paths."""
    require(isinstance(receipt, dict) and isinstance(receipt.get('schema'), str), 'AWR_RECEIPT_INVALID')
    schema = receipt['schema']
    allowed = {'research-v2ex-v1': ('hot','node','member-topics'), 'research-github-v1': ('search',),
               'research-bilibili-video-v1': ('hot','search'),
               'research-x-union-v1': ('search',), 'research-instagram-union-v1': ('search',),
               'research-xiaohongshu-union-v1': ('search',), 'research-youtube-video-v1': ('search',),
               'research-reddit-public-v1': ('subreddit','search'), 'research-web-public-v1': ('search',),
               'research-xueqiu-v1': ('search',)}
    if schema != 'awr-find-v1':
        scope = schema.removeprefix('research-').split('-')[0]
        if schema in ('research-linkedin-public-v1','research-boss-public-v1','research-facebook-public-v1'):
            require(receipt.get('content_scope') in ('index_only','site_listing','mixed_listing') and receipt.get('action') == 'search', 'AWR_RECEIPT_INVALID')
        else:
            require(schema in allowed and receipt.get('action', receipt.get('mode')) in allowed[schema], 'AWR_RECEIPT_INVALID')
        require(receipt.get('platform', 'web') == scope and receipt.get('access_mode') == 'anonymous'
                and receipt.get('status') == 'ok', 'AWR_RECEIPT_INVALID')
    require(not receipt.get('boundary') and receipt.get('stop_reason') in (None,'OK')
                and receipt.get('http_status') not in (401,403,429), 'SOURCE_ACCESS_STOP')
    items = receipt.get('items')
    require(isinstance(items, list) and 1 <= len(items) <= 40 and receipt.get('status') in (None, 'ok')
            and receipt.get('ok') is not False, 'AWR_RESULTS_INVALID')
    leads = {}
    blocked = set()
    if schema == 'awr-find-v1':
        summaries = receipt.get('platforms_summary', [])
        require(isinstance(summaries, list), 'AWR_RESULTS_INVALID')
        for summary in summaries:
            require(isinstance(summary, dict), 'AWR_RESULTS_INVALID')
            if summary.get('boundary') or summary.get('status') in ('partial','blocked','error'):
                blocked.add(str(summary.get('platform')))
    for row in items:
        require(isinstance(row, dict) and isinstance(row.get('url'), str), 'AWR_RESULT_INVALID')
        require(not row.get('boundary') and str(row.get('source')) not in blocked, 'SOURCE_ACCESS_STOP')
        url = public.validate_url(row.get('url'))
        require(url not in stops, 'SOURCE_ACCESS_STOP')
        title = rounds.text(row.get('title'), 'TITLE_INVALID', maximum=250)
        leads.setdefault(url, {'url': url, 'title': title})
    return {'tool': 'awr:' + receipt['schema'], 'results': list(leads.values())}


def _external(data):
    require(isinstance(data, dict) and set(data) == {'tool', 'results'}, 'EXTERNAL_SEARCH_INVALID')
    name = rounds.text(data['tool'], 'TOOL_INVALID', maximum=80)
    require(isinstance(data['results'], list) and len(data['results']) <= 40, 'EXTERNAL_RESULTS_INVALID')
    rows = []
    for rank, row in enumerate(data['results'], 1):
        require(isinstance(row, dict) and set(row) == {'url','title'}, 'EXTERNAL_RESULT_INVALID')
        rows.append(dict(url=public.validate_url(row['url']), rank=rank,
                         title=rounds.text(row['title'], 'TITLE_INVALID', maximum=250)))
    return [dict(provider=name, count=len(rows), raw_count=len(rows), results=rows, error=None)]


def summary(flow):
    history = flow.get('searches', [])
    return {'controlled': sum(s['origin'] == 'controlled' for s in history),
            'external_unverified': sum(s['origin'] != 'controlled' for s in history),
            'attempts': sum(len(s['attempts']) for s in history if s['origin'] == 'controlled'),
            'unique_urls': len({c['url'] for s in history for c in s['candidates']}),
            'stopped_providers': sorted(flow.get('search_stops', [])),
            'latest_id': history[-1]['id'] if history else None}


def index(flow):
    return {c['id']: c for s in flow.get('searches', []) for c in s['candidates']}


def execute(task, flow, plan, emit):
    rounds.verify_rules(task, flow)
    require(flow['phase'] in ('collect', 'draft', 'reinvestigate'), 'ROUND_NOT_COLLECTING')
    require(isinstance(plan, dict), 'SEARCH_PLAN_INVALID')
    if 'exclude' in plan:
        require(set(plan) == {'exclude'} and isinstance(plan['exclude'], dict) and 1 <= len(plan['exclude']) <= 100,
                'SEARCH_EXCLUSIONS_INVALID')
        known = index(flow)
        used = {cid for b in flow['batches'] for a in b['attempts'] for cid in a.get('candidate_ids', [])}
        reasons = {}
        for cid, reason in plan['exclude'].items():
            require(cid in known and cid not in used and cid not in flow.get('excluded', {}), 'CANDIDATE_NOT_PENDING')
            reasons[cid] = rounds.text(reason, 'EXCLUSION_REASON_REQUIRED', maximum=500)
        flow.setdefault('excluded', {}).update(reasons)
        rounds.save(flow)
        emit('search.exclude', '、'.join(reasons))
        return {'ok': True, 'excluded': reasons, 'search_summary': summary(flow)}
    if 'awr' in plan:
        require(set(plan) <= {'query', 'language', 'awr'}, 'SEARCH_FIELDS_INVALID')
        plan = dict(plan)
        plan['external'] = _awr_leads(plan.pop('awr'), set(rounds.stop_urls(flow)))
    external = 'external' in plan
    allowed = {'query', 'language'} | ({'external'} if external else {'providers','limit'})
    require(set(plan) <= allowed, 'SEARCH_FIELDS_INVALID')
    query = rounds.text(plan.get('query'), 'SEARCH_QUERY_INVALID', maximum=250)
    lang = plan.get('language', 'zh')
    require(isinstance(lang, str) and re.fullmatch(r'[a-zA-Z]{2,3}(?:-[a-zA-Z]{2,8})?', lang), 'SEARCH_LANGUAGE_INVALID')
    history = flow.setdefault('searches', [])
    sid = f'Q{len(history)+1:03d}'
    start = rounds.now()
    if external:
        attempts = _external(plan['external'])
        emit('search.import', '外部自报，未验证 · ' + query)
    else:
        explicit = 'providers' in plan
        providers, limit = plan.get('providers', DEFAULT_PROVIDERS), plan.get('limit', 10)
        require(isinstance(providers, list) and 1 <= len(providers) <= 4 and all(p in PROVIDERS for p in providers)
                and len(set(providers)) == len(providers), 'SEARCH_PROVIDERS_INVALID')
        require(type(limit) is int and 1 <= limit <= 20, 'SEARCH_LIMIT_INVALID')
        require(not set(providers).intersection(flow.get('search_stops', [])), 'SEARCH_PROVIDER_STOP')
        stops = set(rounds.stop_urls(flow))
        require(not any(public.validate_url(_endpoint(p, query, lang, limit)) in stops for p in providers), 'SOURCE_ACCESS_STOP')
        if not explicit and providers == DEFAULT_PROVIDERS:
            # Google and SearXNG are the normal pair, strictly sequential. Bing is
            # never a third result set: it fills only the first unavailable lane.
            attempts = []
            primary = [_attempt('google', query, lang, limit, emit),
                       _attempt('searxng', query, lang, limit, emit)]
            attempts.extend(primary)
            if any(a['error'] or a['count'] == 0 for a in primary):
                emit('search.fallback', 'Google/SearXNG 有失败，顺序启用 Bing 候补')
                attempts.append(_attempt('bing_cn', query, lang, limit, emit))
        else:
            # Explicit provider lists are also strictly sequential; no search fan-out.
            attempts = [_attempt(provider, query, lang, limit, emit) for provider in providers]
        blocked = {a['provider'] for a in attempts if a['error'] in rounds.HARD_STOPS}
        flow['search_stops'] = sorted(blocked.union(flow.get('search_stops', [])))
    by_url = {}
    for attempt in attempts:
        for row in attempt['results']:
            candidate = by_url.setdefault(row['url'], dict(id=f'{sid}.{len(by_url)+1}', url=row['url'],
                                                           title=row['title'], providers=[]))
            if attempt['provider'] not in candidate['providers']:
                candidate['providers'].append(attempt['provider'])
    record = dict(id=sid, round=flow['round'], query=query, language=lang, started_at=start,
                  finished_at=rounds.now(), origin='external_unverified' if external else 'controlled',
                  attempts=attempts, candidates=list(by_url.values()))
    record['sha256'] = rounds.digest(rounds.encode(record))
    history.append(record)
    rounds.save(flow)
    errors = [a['error'] for a in attempts if a['error']]
    ok = len(errors) < len(attempts)
    return {'ok': ok, 'errors': [] if ok else ['SEARCH_FAILED'], 'partial': bool(errors) and ok,
            'discovery': record, 'search_summary': summary(flow), 'evidence': False}
