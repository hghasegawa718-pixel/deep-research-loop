"""Execution gates, using isolated stores; no live research or reviewer accounts."""
from pathlib import Path
import copy
import json
import sys
import pytest
import round_support as cases
sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path/'gateway'))
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path/'tasks'))
    monkeypatch.setenv('DRL_LEAD_SESSION_ID','session:author-v2')
    monkeypatch.setattr(wb,'ROLE','main')
    monkeypatch.setattr(wb.rounds.public,'fetch_public',lambda u:cases.BODIES[u].encode())
    return monkeypatch


def ready(mode='forensic', draft=None):
    opened=wb.op_task_open('Study the printed record.',mode=mode)
    assert opened['mode_contract']['mode']==mode and opened['delivery_blocked']
    tid=opened['task_id']
    assert wb.op_investigate(tid,cases.plan())['ok']
    assert wb.op_article_write(tid,'v0001',draft or cases.paper())['ok']
    return tid


def begin(patch):
    tid=ready()
    assert wb.op_ground(tid,packet=cases.packet())['review_ready']
    ticket=wb.op_review_request(tid)['ticket_id']
    assert wb.op_review_bind(ticket,'session:AUTHOR-v2')['errors']==['LEAD_CANNOT_REVIEW']
    assert wb.op_review_bind(ticket,'session:proof-v2')['ok']
    patch.setattr(wb,'ROLE','reviewer')
    patch.setenv('DRL_REVIEWER_SESSION_ID','session:proof-v2')
    return tid,ticket


def opinion():
    return dict(verdict='pass',summary='Bound claims verified.',findings=[],claim_checks=cases.checks())


@pytest.mark.parametrize('mode',wb.rounds.MODES)
def test_mode_contract_cannot_be_omitted(env, mode):
    tid=ready(mode)
    packet=cases.packet()
    del packet['mode_evidence']
    assert not wb.op_ground(tid,packet=packet)['ok']
    assert not wb.op_review_request(tid)['ok'] and not wb.op_publish(tid)['ok']
    assert wb.op_status(tid)['delivery_blocked']


def test_academic_disclosure_grounded(env):
    tid=ready('academic-tech')
    p=cases.packet()
    p['claims'].append(dict(p['claims'][0],quote='no publication date'))
    m=p['mode_evidence']=dict(foundation='C2',comparison='C1',corrections='C3',track='history',exclusion='This disclosure is missing.')
    assert not wb.op_ground(tid,packet=p)['ok']
    m['exclusion']=p['limitations']
    assert wb.op_ground(tid,packet=p)['review_ready']
    m.update(track='papers')
    del m['exclusion']
    assert not wb.op_ground(tid,packet=p)['ok']
    m.update(track='software',release='C2',commit='C2',issue='C2')
    assert not wb.op_ground(tid,packet=p)['ok']
    assert not wb.op_review_request(tid)['ok']


def test_provenance_requires_exact_anchor(env):
    tid=ready('detective')
    p=cases.packet()
    p['mode_evidence']=dict(provenance='C2',alternative='C1',trace='fabrication')
    assert not wb.op_ground(tid,packet=p)['ok']
    p['mode_evidence']['trace']='publication'
    assert wb.op_ground(tid,packet=p)['review_ready']


def test_sensitivity_uses_quoted_endpoints(env):
    env.setattr(wb.rounds.public,'fetch_public',lambda u:(cases.BODIES[u]+' Inventory: 10 to 30 with base 20.').encode())
    tid=ready('due-diligence')
    p=cases.packet()
    p['claims'][1]['quote']='Inventory: 10 to 30 with base 20'
    p['calculation']=dict(inputs={'n':{'value':20,'source_id':'S002'}},expression='n*2')
    p['mode_evidence']=dict(filing='C2',risk='C1',sensitivity=dict(variable='n',low=11,high=30))
    assert not wb.op_ground(tid,packet=p)['ok']
    p['mode_evidence']['sensitivity']['low']=10
    result=wb.op_ground(tid,packet=p)
    assert result['review_ready'] and result['analysis']['derived']['scenarios']=={'base':40,'low':20,'high':60}


@pytest.mark.parametrize('n,v,valid',[('minus -12.0',12,False),('score 1,234.5',1234.5,True),('rate 0.25',25,False),('10,20',1020,False)])
def test_numbers(n,v,valid):
    assert wb.rounds._has_number(n,v) is valid


def test_superseded_sources(env):
    tid=ready()
    assert wb.op_investigate(tid,cases.plan())['ok']
    assert 'SUPERSEDED_CITATION_REGROUND' in wb.op_ground(tid,packet=cases.packet())['errors']


def test_refusal_not_auto_retried_after_restart(env):
    calls=[]
    def stop(u):
        calls.append(u)
        raise ValueError('public source HTTP 429')
    env.setattr(wb.rounds.public,'fetch_public',stop)
    tid=wb.op_task_open('Check boundary',mode='forensic')['task_id']
    assert not wb.op_investigate(tid,cases.plan())['ok']
    assert wb.op_restart_round(tid)['ok']
    result=wb.op_investigate(tid,cases.plan())
    assert not result['attempted'] and len(calls)==2
    assert wb.op_status(tid)['next']=='resolve_access_boundary'


def test_incomplete_opinions_and_replays(env):
    tid,t=begin(env)
    view=wb.op_review_read(t)
    assert len(view['claim_targets'])==2
    for rows in (None,[],cases.checks()[:1],cases.checks()[0:1]*2,cases.checks(True)):
        assert not wb.op_review_submit(t,{**opinion(),'claim_checks':rows})['ok']
    bad=opinion()
    bad['claim_checks'][0]['assessment']=bad['claim_checks'][1]['assessment']
    assert not wb.op_review_submit(t,bad)['ok']
    assert wb.op_review_submit(t,opinion())['sealed']
    assert not wb.op_review_submit(t,opinion())['ok']
    env.setattr(wb,'ROLE','main')
    st=wb.op_status(tid)
    assert st['delivery_blocked'] and not st['completed']
    pub=wb.op_publish(tid)
    assert not pub['delivery_blocked'] and pub['completed'] and not pub['e2e_accepted']
    path=Path(pub['bundle']['files']['verification']['path'])
    info=json.loads(path.read_bytes())
    info['parity']['within_1pct']=False
    path.write_bytes(json.dumps(info).encode())
    bundle=copy.deepcopy(pub['bundle'])
    bundle['files']['verification']['sha256']=wb.bundle.digest(path)
    task,_=wb._resolve(tid)
    assert not wb.bundle.validate_bundle(task,t,pub['article_sha256'],bundle)
    assert not wb.op_publish(tid)['ok'] and wb.op_status(tid)['delivery_blocked']


def test_changed_prompt_after_read(env):
    tid,t=begin(env)
    assert wb.op_review_read(t)['ok']
    task,_=wb._resolve(tid)
    (task/'receipts'/f'workbench-prompt-R1-{t}.md').write_bytes(b'changed')
    assert wb.op_review_submit(t,opinion())['errors']==['REVIEW_PROMPT_CHANGED']


def test_refetch_stops_persist(env):
    tid,t=begin(env)
    def fail(u):
        raise ValueError('public source HTTP 403')
    env.setattr(wb.rounds.public,'fetch_public',fail)
    assert not wb.op_review_read(t)['ok']
    env.setattr(wb.rounds.public,'fetch_public',lambda u:pytest.fail('network call after access stop'))
    assert not wb.op_review_read(t)['ok']
    env.setattr(wb,'ROLE','main')
    assert wb.op_status(tid)['next']=='resolve_access_boundary'
    assert wb.op_restart_round(tid)['ok']
    assert not wb.op_investigate(tid,cases.plan())['attempted']


@pytest.mark.parametrize('value',[True,1.2,-1,'1',10**13])
def test_likes_invalid(value):
    url=cases.plan()['sources'][0]['url']
    raw=json.dumps(dict(schema='awr-evidence-v1',need='comments',object_url=url,
                        rows=[dict(id='x',text='sample',object_url=url,likes=value)])).encode()
    with pytest.raises(wb.rounds.Blocked):
        wb.rounds._observe(raw,'comments',url)


def test_lead_binding_survives_environment_change(env):
    tid=ready()
    env.delenv('DRL_LEAD_SESSION_ID')
    assert wb.op_ground(tid,packet=cases.packet())['review_ready']
    ticket=wb.op_review_request(tid)['ticket_id']
    assert wb.op_review_bind(ticket,'session:author-v2')['errors']==['LEAD_CANNOT_REVIEW']


def test_ticket_ttl_visible_before_review(env):
    tid=ready()
    assert wb.op_ground(tid,packet=cases.packet())['review_ready']
    assert wb.op_review_request(tid)['ok']
    env.setattr(wb,'TICKET_TTL_SECONDS',-1)
    status=wb.op_status(tid)
    assert status['next']=='restart_round' and status['delivery_blocked'] and status['notify_user_now']


def test_academic_papers_and_software_require_real_bindings():
    module=wb.rounds
    sources=[dict(id=f'S{i}',origin_family=f'{i}.example.org',channel='web' if i==2 else 'primary',sha256='a'*64) for i in range(1,6)]
    claims=[dict(id=f'C{i}',source_id=f'S{i}') for i in range(1,6)]
    def check(**fields):
        spec=dict(foundation='C1',comparison='C2',corrections='C3',**fields)
        return module.mode_receipt(None,{'mode':'academic-tech'},{'mode_evidence':spec},claims,sources,{},'',None)
    assert check(track='papers',core=['C1','C4'],backward='C4',forward='C5')['mode']=='academic-tech'
    assert check(track='software',release='C1',commit='C4',issue='C5')['mode']=='academic-tech'
    for core in (['C1'],['C1','C1'],['C1','C2'],['C1','C9']):
        with pytest.raises(module.Blocked):
            check(track='papers',core=core,backward='C4',forward='C5')
