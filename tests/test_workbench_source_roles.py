"""Source purpose, promotion and access boundaries tested through real workbench operations."""
import base64
import json
import sys
from pathlib import Path
import pytest
import round_support as cases
sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb


@pytest.fixture
def case(tmp_path, monkeypatch):
    monkeypatch.setenv('DRL_GATEWAY_HOME', str(tmp_path/'gateway'))
    monkeypatch.setenv('DRL_WORKBENCH_ROOT', str(tmp_path/'tasks'))
    monkeypatch.setattr(wb,'ROLE','main')
    monkeypatch.setattr(wb,'TOOLS',wb.MAIN_TOOLS)
    monkeypatch.setattr(wb,'OPS',wb.MAIN_OPS)
    calls=[]
    def fetch(url):
        calls.append(url)
        return cases.BODIES[url].encode()
    monkeypatch.setattr(wb.rounds.public,'fetch_public',fetch)
    tid=wb._invoke('task_open',dict(question='Check records',mode='forensic'))['task_id']
    return tid,calls


def op(case,name,**kw):
    return wb._invoke(name,dict(task_id=case[0],**kw))


def leads():
    plan=cases.plan()
    for item in plan['sources']:
        item['purpose']='exploratory'
    return plan


def promote(case,*ids):
    return op(case,'investigate',plan={'objective':'Use the verified archive', 'promote':list(ids)})


def draft(case):
    return op(case,'article_write',base_revision='v0001',content=cases.paper())


def read_state(case):
    task,_=wb._resolve(case[0])
    return task,wb.rounds.load(task,case[0])


@pytest.mark.parametrize('error', ['public source HTTP 403','public source HTTP 429','login or verification page','public source HTTP 302','synthetic DNS address'])
def test_unrelated_miss_not_a_publication_veto(case,monkeypatch,error):
    plan=cases.plan()
    extra=cases.plan(True)['sources'][0]
    extra['purpose']='exploratory'
    plan['sources'].append(extra)
    old=wb.rounds.public.fetch_public
    seen=[]
    def fetch(url):
        if url==extra['url']:
            seen.append(url)
            raise ValueError(error)
        return old(url)
    monkeypatch.setattr(wb.rounds.public,'fetch_public',fetch)
    batch=op(case,'investigate',plan=plan)
    assert batch['ok'] and not batch['batch_complete']
    assert batch['coverage']['complete'] and not batch['coverage']['gaps']
    assert len(batch['coverage']['exploration']['failures'])==1
    assert batch['workflow']['action']=='source_read' and batch['workflow']['exploratory_failures']==1
    status=op(case,'status')
    assert status['next']=='article_write' and not status['research']['stop_urls']
    assert draft(case)['ok']
    assert op(case,'ground',packet=cases.packet())['review_ready']
    ticket=op(case,'review_request')['ticket_id']
    assert wb.op_review_bind(ticket,'session:independent-check')['ok']
    with monkeypatch.context() as patch:
        patch.setattr(wb,'ROLE','reviewer')
        patch.setenv('DRL_REVIEWER_SESSION_ID','session:independent-check')
        view=wb.op_review_read(ticket)
        assert len(view['fresh_sources'])==2 and len(view['exploration_failures'])==1
        audit=dict(verdict='pass',summary='Only two primary claims checked.',findings=[],claim_checks=cases.checks())
        assert wb.op_review_submit(ticket,audit)['sealed']
    pub=op(case,'publish')
    assert pub['completed'] and pub['workflow']['output']=='release_verified_bundle'
    assert len(seen)==1


def test_promote_is_atomic_and_offline(case):
    res=op(case,'investigate',plan=leads())
    assert res['workflow']['action']=='select_required_sources'
    assert not res['coverage']['complete'] and not res['coverage']['evidence']
    assert op(case,'source_read',source_id='S001')['purpose']=='exploratory'
    assert not draft(case)['ok']
    for ids in [(),('S001','S001'),('S001','S003')]:
        assert not promote(case,*ids)['ok']
    assert not op(case,'status')['research']['coverage']['requirements']
    assert not promote(case,'S001')['coverage']['complete']
    assert not promote(case,'S001')['ok']
    result=promote(case,'S002')
    assert result['ok'] and not result['attempted'] and len(case[1])==2
    assert result['coverage']['complete'] and op(case,'source_read',source_id='S001')['purpose']=='required'
    assert draft(case)['ok'] and op(case,'ground',packet=cases.packet())['review_ready']
    assert op(case,'review_request')['ok']
    assert not promote(case,'S002')['ok']


def test_required_failures_cannot_be_hidden(case,monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(wb.rounds.public,'fetch_public',lambda u: (_ for _ in ()).throw(TimeoutError()))
        failed=op(case,'investigate',plan=cases.plan())
        assert not failed['ok'] and len(failed['coverage']['gaps'])==2
    plan=leads();plan['sources'][0]['url']+='#duplicate'
    assert 'REQUIRED_SOURCE_CANNOT_DOWNGRADE' in op(case,'investigate',plan=plan)['errors']
    assert not case[1]
    assert op(case,'restart_round')['ok']
    assert not op(case,'investigate',plan=plan)['ok']
    assert not op(case,'investigate',plan=cases.plan(True))['coverage']['complete']
    assert not draft(case)['ok']


def test_exploratory_source_not_citable_or_counted(case):
    plan=cases.plan()
    plan['sources'].append(dict(cases.plan(True)['sources'][0],purpose='exploratory'))
    assert op(case,'investigate',plan=plan)['ok']
    assert draft(case)['ok']
    assert op(case,'ground',packet=cases.packet())['analysis']['information_gain']['unique_fact_signatures']==2
    assert promote(case,'S003')['ok']
    assert not op(case,'review_request')['ok']
    assert not op(case,'status')['research']['review_ready']


def test_unpromoted_claim_rejected(case):
    plan=cases.plan()
    plan['sources'][0]['purpose']='exploratory'
    plan['sources'].extend(cases.plan(True)['sources'])
    assert op(case,'investigate',plan=plan)['coverage']['complete']
    assert draft(case)['ok']
    result=op(case,'ground',packet=cases.packet())
    assert 'CITATION_REQUIRES_PROMOTION' in result['errors']
    assert not op(case,'review_request')['ok']
    assert promote(case,'S001')['ok']
    assert op(case,'ground',packet=cases.packet())['review_ready']


def test_candidate_artifacts_and_promoted_needs(case):
    plan=leads();url=plan['sources'][0]['url'];plan['sources'][0]['local_needs']=['comments']
    assert op(case,'investigate',plan=plan)['coverage']['gaps']==[]
    raw=json.dumps(dict(schema='awr-evidence-v1',object_url=url,need='comments',rows=[dict(object_url=url,id='a',text='sample text')])).encode()
    receipt,_=wb.rounds._observe(raw,'comments',url)
    kw=dict(object_url=url,batch_id='B1',need='comments',receipt=receipt,raw_b64=base64.b64encode(raw).decode())
    assert not op(case,'artifact_submit',**kw)['ok']
    result=promote(case,'S001','S002')
    assert result['workflow']['action']=='artifact_submit'
    assert not result['coverage']['complete']
    assert op(case,'artifact_submit',**kw)['coverage']['complete']
    assert op(case,'restart_round')['ok']
    assert not op(case,'status')['research']['coverage']['complete']


def test_stale_and_damaged_promotions(case):
    op(case,'investigate',plan=leads())
    op(case,'investigate',plan=leads())
    assert not promote(case,'S001')['ok']
    task,flow=read_state(case)
    path=task/'receipts/workbench'/flow['sources']['S004']['file']
    path.write_bytes(b'changed')
    assert not promote(case,'S003','S004')['ok']
    assert not op(case,'status')['research']['coverage']['requirements']
    assert op(case,'restart_round')['ok']
    assert not promote(case,'S003')['ok']


def test_stop_is_local_to_network_request_not_whole_case(case,monkeypatch):
    plan=leads()
    with monkeypatch.context() as patch:
        patch.setattr(wb.rounds.public,'fetch_public',lambda u: (_ for _ in ()).throw(ValueError('public source HTTP 403')))
        assert op(case,'investigate',plan=plan)['workflow']['exploratory_stops']==2
    assert op(case,'restart_round')['ok']
    status=op(case,'status')
    assert len(status['research']['network_stop_urls'])==2 and not status['research']['stop_urls']
    assert not op(case,'investigate',plan=plan)['attempted']
    assert not op(case,'investigate',plan=cases.plan())['attempted']
    assert not case[1]
    assert op(case,'investigate',plan=cases.plan(True))['coverage']['complete']
    assert op(case,'status')['next']=='article_write'


@pytest.mark.parametrize('bad',[None,False,[],{},'optional','explore',''])
def test_bad_purpose_never_fetches(case,bad):
    plan=cases.plan();plan['sources'][0]['purpose']=bad
    assert not op(case,'investigate',plan=plan)['ok'] and not case[1]


def test_99_required_one_optional_failed(case,monkeypatch):
    def get(url):
        if url.endswith('/100'):
            raise TimeoutError()
        return ('Controlled archive item for '+url).encode()
    monkeypatch.setattr(wb.rounds.public,'fetch_public',get)
    for start in range(1,101,5):
        rows=[dict(title='Record',url=f'https://source{i}.example.org/{i}',channel='web' if i%2 else 'primary',
                   purpose='exploratory' if i==100 else 'required') for i in range(start,start+5)]
        result=op(case,'investigate',plan=dict(objective='Coverage simulation',sources=rows))
        assert result['ok']
    card=result['workflow']
    assert result['coverage']['complete'] and card['gaps']==0 and card['active_bodies']==99
    assert card['exploratory_failures']==1 and card['output']=='progress_only'
    assert op(case,'status')['next']=='article_write'


def test_promoted_recheck_uses_only_required_on_revision(case, monkeypatch):
    plan=leads()
    plan['sources'].append(dict(cases.plan(True)['sources'][0],purpose='exploratory'))
    op(case,'investigate',plan=plan)
    assert promote(case,'S001','S002')['coverage']['complete']
    assert draft(case)['ok'] and op(case,'ground',packet=cases.packet())['review_ready']
    ticket=op(case,'review_request')['ticket_id']
    sid='session:roles-review'
    assert wb.op_review_bind(ticket,sid)['ok']
    with monkeypatch.context() as patch:
        patch.setattr(wb,'ROLE','reviewer')
        patch.setenv('DRL_REVIEWER_SESSION_ID',sid)
        assert len(wb.op_review_read(ticket)['fresh_sources'])==2
        revised=wb.op_review_submit(ticket,dict(verdict='revise_required',summary='Verify the inventory date.',findings=[]))
        assert revised['ok'] and not revised['sealed']
    status=op(case,'status')
    latest=status['research']['latest_batch']
    assert latest['automatic'] and len(latest['source_ids'])==2
    assert status['workflow']['exploratory_candidates']==1
    assert case[1].count(plan['sources'][2]['url'])==1
    assert not op(case,'investigate',plan=leads())['ok']
    assert not op(case,'publish')['ok']


def test_refetch_failure_of_promoted_source_blocks_publish(case,monkeypatch):
    op(case,'investigate',plan=leads())
    assert promote(case,'S001','S002')['ok']
    assert draft(case)['ok'] and op(case,'ground',packet=cases.packet())['review_ready']
    ticket=op(case,'review_request')['ticket_id']
    sid='session:strict-recheck'
    assert wb.op_review_bind(ticket,sid)['ok']
    with monkeypatch.context() as patch:
        patch.setattr(wb,'ROLE','reviewer')
        patch.setenv('DRL_REVIEWER_SESSION_ID',sid)
        patch.setattr(wb.rounds.public,'fetch_public',lambda u: (_ for _ in ()).throw(ValueError('public source HTTP 403')))
        assert not wb.op_review_read(ticket)['ok']
        assert not wb.op_review_submit(ticket,dict(verdict='pass',summary='No data.',findings=[],claim_checks=cases.checks()))['ok']
    assert op(case,'status')['workflow']['action']=='report_and_pause'
    assert not op(case,'publish')['ok']


def test_no_lead_failure_disguised_as_success(case,monkeypatch):
    monkeypatch.setattr(wb.rounds.public,'fetch_public',lambda u: (_ for _ in ()).throw(TimeoutError()))
    res=op(case,'investigate',plan=leads())
    assert not res['ok'] and res['errors']==['EXPLORATION_EMPTY']
    assert res['workflow']['action']=='investigate' and not res['workflow']['gaps']
    assert not op(case,'review_request')['ok']


def test_fresh_required_attempt_carries_original_needs(case):
    plan=leads()
    plan['sources'][0]['needs']=['thread']
    plan['sources'][0]['local_needs']=['audio']
    op(case,'investigate',plan=plan)
    retry=cases.plan()
    retry['sources'][0]['needs']=['body']
    assert not op(case,'investigate',plan=retry)['ok']
    assert len(case[1])==2
    required=op(case,'investigate',plan=cases.plan())['coverage']
    assert {g['need'] for g in required['gaps']}=={'audio','roots','replies'}
    assert not required['complete'] and not op(case,'review_request')['ok']


def test_role_changes_after_freeze_denied(case):
    plan=cases.plan()
    plan['sources'].append(dict(cases.plan(True)['sources'][0],purpose='exploratory'))
    op(case,'investigate',plan=plan)
    assert draft(case)['ok'] and op(case,'ground',packet=cases.packet())['review_ready']
    ticket=op(case,'review_request')['ticket_id']
    assert not promote(case,'S003')['ok']
    assert op(case,'status')['research']['active_ticket']==ticket


def test_old_implicit_required_and_skipped_stopped_lead(case,monkeypatch):
    plan=cases.plan();extra=dict(cases.plan(True)['sources'][0],purpose='exploratory')
    plan['sources'].append(extra)
    fetch=wb.rounds.public.fetch_public
    with monkeypatch.context() as patch:
        def first(url):
            if url==extra['url']:
                raise ValueError('public source HTTP 403')
            return fetch(url)
        patch.setattr(wb.rounds.public,'fetch_public',first)
        assert op(case,'investigate',plan=plan)['coverage']['complete']
    result=op(case,'investigate',plan=plan)
    assert result['ok'] and not result['batch_complete']
    assert result['skipped_exploratory']==[extra['url']] and extra['url'] not in case[1]
    assert result['coverage']['complete'] and result['workflow']['stop_count']==0
    assert not op(case,'investigate',plan=leads())['ok']
