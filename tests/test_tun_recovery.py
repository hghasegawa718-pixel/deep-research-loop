"""No external traffic: exercise the DNS boundary and main workbench API."""
import json
import sys

import pytest
import round_support as cases

sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb

public = wb.rounds.public
HOST = 'docs.example.org'


def answer(*ips):
    return json.dumps({'Status': 0, 'TC': False, 'Question': [{'name': HOST+'.', 'type': 1}],
                       'Answer': [{'type': 1, 'name': HOST, 'data': ip} for ip in ips]}).encode()


@pytest.mark.parametrize('ips', [('127.0.0.1',), ('8.8.8.8','10.0.0.1'), ('198.18.1.2',), ('::1',)])
def test_bad_dns_answers_fail_closed(ips):
    with pytest.raises(ValueError):
        public._dns_answer(answer(*ips), HOST)


def test_question_owner_and_alias():
    doc = json.loads(answer('8.8.8.8'))
    doc['Answer'][0]['name'] = 'edge.example.org.'
    with pytest.raises(ValueError):
        public._dns_answer(json.dumps(doc).encode(), HOST)
    doc['Question'] = doc['Question'][0]
    doc['Answer'].append({'type':5, 'name':HOST, 'data':'edge.example.org.'})
    assert str(public._dns_answer(json.dumps(doc).encode(), HOST)) == '8.8.8.8'
    with pytest.raises(ValueError):
        public._dns_answer(json.dumps(doc).encode(), 'another.example.org')


def test_tun_opt_in_only_for_pure_synthetic_dns(monkeypatch):
    ips = ['198.18.0.1']
    monkeypatch.setattr(public.socket, 'getaddrinfo', lambda *a, **kw: [(2,1,6,'',(ip,443)) for ip in ips])
    calls = []
    def get(parts, ip, deadline):
        calls.append((parts, str(ip), deadline))
        return answer('8.8.8.8') if len(calls)==1 else b'Actual article text for test'
    monkeypatch.setattr(public, '_https_get', get)
    monkeypatch.delenv('DRL_TUN_DNS', raising=False)
    url = 'https://'+HOST+'/private-path?q=private-value'
    with pytest.raises(ValueError, match='synthetic DNS'):
        public.fetch_public(url)
    monkeypatch.setenv('DRL_TUN_DNS','alidns')
    for bad in ('10.0.0.1','1.1.1.1'):
        ips.append(bad)
        with pytest.raises(ValueError):
            public.fetch_public(url)
        ips.pop()
    with pytest.raises(ValueError):
        public.fetch_public('https://198.18.0.1/')
    assert not calls
    with public.fetch_trace() as trace:
        assert public.fetch_public(url).startswith(b'Actual article')
    assert calls[0][0].query == 'name='+HOST+'&type=A'
    assert calls[0][1] == '223.5.5.5' and calls[1][1] == '8.8.8.8'
    assert calls[1][0].hostname == HOST and calls[0][2] == calls[1][2]
    assert trace['resolver']=='alidns' and trace['fake_ip'] is True


def test_batch_repair_and_no_silent_downgrade(tmp_path, monkeypatch):
    monkeypatch.setenv('DRL_WORKBENCH_ROOT',str(tmp_path/'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME',str(tmp_path/'gateway'))
    monkeypatch.setattr(wb,'ROLE','main')
    tid=wb.op_task_open('Test source recovery',mode='academic-tech')['task_id']
    monkeypatch.setattr(public, 'fetch_public', lambda url: pytest.fail('unexpected fetch'))
    plan=cases.plan()
    plan['sources'][1].update(channel='web',url='http://example.com/path')
    invalid=wb.op_investigate(tid,plan)
    assert not invalid['attempted'] and set(invalid['errors'])=={'PARALLEL_CHANNELS_REQUIRED','HTTPS_REQUIRED'}
    assert wb.op_status(tid)['research']['batches']==0
    def fail(url):
        raise ValueError('synthetic DNS address')
    monkeypatch.setattr(public,'fetch_public',fail)
    bad=wb.op_investigate(tid,cases.plan())
    assert bad['notify_user_now'] and bad['failure_codes']==['DNS_FAKE_IP']
    assert bad['delivery_blocked'] and not bad['batch']['source_ids']
    assert wb.op_status(tid)['delivery_blocked']
    assert not wb.op_article_write(tid,'v0001',cases.paper())['ok']
    assert not wb.op_review_request(tid)['ok'] and not wb.op_publish(tid)['ok']
    with monkeypatch.context() as patch:
        patch.setattr(wb.rounds, 'verify_rules', lambda *a: wb.rounds.require(False,'RULES_CHANGED_RESTART_ROUND'))
        status=wb.op_status(tid)
        assert status['next']=='restart_round' and status['delivery_blocked'] and status['notify_user_now']
    monkeypatch.setattr(public,'fetch_public',lambda url: cases.BODIES[url].encode())
    other=wb.op_investigate(tid,cases.plan(True))
    assert other['delivery_blocked'] and not other['coverage']['complete']
    fixed=wb.op_investigate(tid,cases.plan())
    assert fixed['coverage']['complete'] and not fixed.get('delivery_blocked')
    assert wb.op_article_write(tid,'v0001',cases.paper())['ok']



def test_product_navigation_not_a_login_gate(monkeypatch):
    html = ('<title>Ib on Steam</title><a class="menuitem">Sign in</a> Store '
            '<div id="appHubAppName">Ib</div> Release Date About This Game ' + 'public game details ' * 50)
    assert public._parse(html.encode())[1]
    visible, blocked = public._parse(html.encode(), steam_product=True)
    assert visible.startswith('Sign in Store') and not blocked
    monkeypatch.setattr(public, '_resolve', lambda h, d: public._public_ip('1.1.1.1'))
    monkeypatch.setattr(public, '_https_get', lambda *args: html.encode())
    assert public.fetch_public('https://store.steampowered.com/app/1901370/') == html.encode()
    for url in ('https://example.org/app/1901370/', 'https://store.steampowered.com/login/'):
        with pytest.raises(ValueError, match='verification page'):
            public.fetch_public(url)
    for bad in (html.replace(' Store ', ' to continue '),html.replace('menuitem','other'),
                html.replace('Ib on Steam','Sign in'), html+'<input type="password">',
                html.replace(' Store ', ' Verify you are human '),html.replace('Release Date','')):
        assert public._parse(bad.encode(), steam_product=True)[1]


def test_exact_canonical_article_redirect(monkeypatch):
    url='https://www.chuapp.com/mobile.php?id=285982&c=Article&a=index'
    end='https://www.chuapp.com/?c=Article&a=index&id=285982'
    calls=[]
    monkeypatch.setattr(public, '_resolve', lambda h, d: public._public_ip('1.1.1.1'))
    def get(parts, ip, deadline):
        calls.append((parts.geturl(),ip,deadline))
        if len(calls)==1:
            raise public._Redirect(302, end)
        return b'Canonical article original bytes'
    monkeypatch.setattr(public, '_https_get',get)
    with public.fetch_trace() as trace:
        assert public.fetch_public(url).startswith(b'Canonical')
    assert calls[0][1:]==calls[1][1:] and trace['final_url']==end
    for bad in (end.replace('285982','285983'),end.replace('www.','other.'),end.replace('https:', 'http:'),
                end.replace('www.chuapp.com','127.0.0.1'),end+'&id=285982',end+'&token=x',end.replace('/?', '/login?')):
        with pytest.raises(ValueError):
            public._article_destination(public.urlsplit(url),public._Redirect(302,bad))
    monkeypatch.setattr(public,'_https_get',lambda *args: (_ for _ in ()).throw(public._Redirect(302,end)))
    with pytest.raises(public._Redirect):
        public.fetch_public(url)


def test_local_and_online_failure_codes_are_distinct():
    assert public.failure_code(public._Redirect(302,'https://example.org/'))=='HTTP_302'
    assert public.failure_code(TimeoutError())=='FETCH_TIMEOUT'
    assert public.failure_code(ValueError('synthetic DNS address'))=='DNS_FAKE_IP'
    assert public.failure_code(ValueError('sensitive-detail'))=='SOURCE_REJECTED'


def test_access_boundary_is_not_recommended_for_retry():
    gaps = [{'reason':'FETCH_FAILED','detail':code,'url':f'https://example.org/{i}'}
            for i,code in enumerate(['HTTP_403','HTTP_429','ACCESS_GATE','FETCH_TIMEOUT'])]
    result = wb.rounds.fetch_recovery({'gaps':gaps})
    assert result['stop_urls'] == [g['url'] for g in gaps[:3]]
    assert result['failed_count'] == 4 and result['notify_user_now']


def test_one_failed_source_does_not_erase_parallel_results(monkeypatch):
    def get(url):
        public._trace(stage='tls' if url.endswith('/index') else 'content')
        if url.endswith('/index'):
            raise TimeoutError()
        return cases.BODIES[url].encode()
    monkeypatch.setattr(public, 'fetch_public', get)
    first, second = wb.rounds._parallel(cases.plan()['sources'])
    assert first[1] and first[0]['transport']['stage']=='content'
    assert second[1] is None and second[0]['transport']['stage']=='tls'
    assert second[0]['reason']=='FETCH_TIMEOUT'
