"""Guard result order and scope through the actual CLI/MCP dispatch boundary."""
import json
import sys
from pathlib import Path
import pytest
import round_support as cases
sys.path.insert(0,str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb


@pytest.fixture
def main(tmp_path,monkeypatch):
    monkeypatch.setenv('DRL_GATEWAY_HOME',str(tmp_path/'gateway'))
    monkeypatch.setenv('DRL_WORKBENCH_ROOT',str(tmp_path/'tasks'))
    monkeypatch.setattr(wb,'ROLE','main')
    monkeypatch.setattr(wb,'TOOLS',wb.MAIN_TOOLS)
    monkeypatch.setattr(wb,'OPS',wb.MAIN_OPS)
    monkeypatch.setattr(wb.rounds.public,'fetch_public',lambda url:cases.BODIES[url].encode())
    return monkeypatch


def invoke(name,**args):
    res=wb.handle({'jsonrpc':'2.0','id':7,'method':'tools/call','params':{'name':name,'arguments':args}})
    data=json.loads(res['result']['content'][0]['text'])
    assert next(iter(data))=='workflow'
    assert data['workflow']['operation']==name
    if name!='publish' or not data['ok']:
        assert data['workflow']['output']!='release_verified_bundle'
    return data


def test_incomplete_investigation_survives_success_and_resume(main):
    tid=invoke('task_open',question='archive',mode='forensic')['task_id']
    with main.context() as patch:
        def fail(url):
            if url.endswith('/archive'):
                raise ValueError('public source HTTP 403')
            return cases.BODIES[url].encode()
        patch.setattr(wb.rounds.public,'fetch_public',fail)
        result=invoke('investigate',task_id=tid,plan=cases.plan())
        assert not result['ok'] and result['workflow']['stop_count']==1
    good=invoke('investigate',task_id=tid,plan=cases.plan(True))
    assert good['ok'] and good['workflow']['active_bodies']==3
    for state in (good,invoke('status',task_id=tid)):
        card=state['workflow']
        assert card['action']=='report_and_pause' and card['notify_user_now']
        assert card['output']=='progress_only' and card['gaps']==1 and card['stop_count']==1
    assert not invoke('article_write',task_id=tid,base_revision='v0001',content=cases.paper())['ok']
    assert not invoke('publish',task_id=tid)['ok']


def test_release_only_after_real_bundle(main):
    tid=invoke('task_open',question='archive',mode='forensic')['task_id']
    assert invoke('investigate',task_id=tid,plan=cases.plan())['workflow']['action']=='source_read'
    assert invoke('status',task_id=tid)['workflow']['action']=='article_write'
    assert invoke('article_write',task_id=tid,base_revision='v0001',content=cases.paper())['workflow']['action']=='ground'
    assert invoke('ground',task_id=tid)['workflow']['action']=='fix_packet'
    assert invoke('ground',task_id=tid,packet=cases.packet())['workflow']['action']=='review_request'
    t=invoke('review_request',task_id=tid)['ticket_id']
    sid='session:output-guard'
    assert invoke('review_bind',ticket_id=t,reviewer_session_id=sid)['workflow']['action']=='review_read'
    with main.context() as patch:
        patch.setattr(wb,'ROLE','reviewer')
        patch.setattr(wb,'TOOLS',wb.REVIEW_TOOLS)
        patch.setattr(wb,'OPS',wb.REVIEW_OPS)
        patch.setenv('DRL_REVIEWER_SESSION_ID',sid)
        assert invoke('review_read',ticket_id=t)['workflow']['output']=='review_only'
        result=invoke('review_submit',ticket_id=t,audit=dict(verdict='pass',summary='Checked all.',findings=[],claim_checks=cases.checks()))
        assert result['sealed'] and result['workflow']['output']=='review_only'
    approved=invoke('status',task_id=tid)
    assert approved['workflow']['action']=='publish' and not approved['completed']
    pub=invoke('publish',task_id=tid)
    assert pub['workflow']['output']=='release_verified_bundle' and pub['completed']
    for bad in (dict(task_id='wrong'),dict(bundle={}),dict(completed=False),dict(seal_accepted=False),dict(delivery_blocked=True)):
        rejected=wb._workflow_result('publish',{'task_id':tid},{**pub,**bad})
        assert not rejected['ok'] and 'artifact_text' not in rejected and not rejected.get('bundle')
        assert rejected['workflow']['output']=='progress_only'
    status=invoke('status',task_id=tid)
    assert status['completed'] and status['workflow']['action']=='publish'
    Path(pub['bundle']['files']['md']['path']).write_bytes(b'changed')
    assert not invoke('publish',task_id=tid)['ok']


def test_realistic_gap_card(main):
    codes=['HTTP_302','ACCESS_GATE','HTTP_302','HTTP_302','TLS_FAILED','HTTP_403','HTTP_403','ACCESS_GATE']
    gaps=[dict(url=f'https://example.org/{i}',need='body',reason='FETCH_FAILED',detail=c) for i,c in enumerate(codes)]
    report={'complete':False,'gaps':gaps,'evidence':[{'need':'body'}]*31}
    value=wb._workflow_result('investigate',{'task_id':'a'*32},{'ok':True,'coverage':report})
    c=value['workflow']
    assert c['active_bodies']==31 and c['gaps']==8 and c['stop_count']==4
    assert c['action']=='report_and_pause' and c['output']=='progress_only'
    assert value['delivery_blocked'] and value['notify_user_now']


def test_mode_errors_and_tool_typo(main):
    assert invoke('task_open',question='archive')['workflow']['action']=='confirm_mode'
    typo=invoke('claim_read')
    assert not typo['ok'] and 'review_read' in typo['workflow']['instruction']
    assert not wb._invoke('status',None)['ok']
    assert not wb._invoke('publish',None)['ok']


def test_documented_forensic_example():
    root=cases.ROOT
    page=(root/'docs/research-rounds.md').read_text(encoding='utf-8')
    packet=json.loads(page.split('`ground` 的 `packet`',1)[1].split('```json',1)[1].split('```',1)[0])
    assert packet==cases.packet()
    head=(root/'SKILL.md').read_text(encoding='utf-8')[:2300]
    assert all(key in head for key in ('progress_only','article_write','ground','review_bind','review_read','review_submit','publish','release_verified_bundle'))
