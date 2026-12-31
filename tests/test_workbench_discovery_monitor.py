"""Controlled discovery and local dashboard contract tests."""
import json, os, sys, tempfile, urllib.request
from pathlib import Path
import pytest
import round_support as cases
sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb

@pytest.fixture
def main(tmp_path, monkeypatch):
    monkeypatch.setenv('DRL_GATEWAY_HOME',str(tmp_path/'gateway'))
    monkeypatch.setenv('DRL_WORKBENCH_ROOT',str(tmp_path/'tasks'))
    monkeypatch.setenv('DRL_DASHBOARD','off')
    monkeypatch.setattr(wb,'ROLE','main'); monkeypatch.setattr(wb,'TOOLS',wb.MAIN_TOOLS); monkeypatch.setattr(wb,'OPS',wb.MAIN_OPS)
    tid=wb.op_task_open('Search visibility',mode='forensic')['task_id']
    return tid, monkeypatch

def call(tid,name,**kwargs): return wb._invoke(name,dict(task_id=tid,**kwargs))

def test_google_and_searxng_are_primary_bing_is_substitute(main):
    tid,patch=main
    calls=[]
    def fake(url):
        calls.append(url)
        if 'google.com' in url or 'searx.be' in url:
            raise ValueError('public source HTTP 403')
        return b'<html><li class="b_algo"><h2><a href="https://example.org/archive">Research archive</a></h2><div class="b_caption">Archive record</div></li></html>'
    patch.setattr(wb.rounds.public,'fetch_public',fake)
    out=call(tid,'search',plan={'query':'archive','language':'en','limit':3})
    assert out['ok'] and [a['provider'] for a in out['discovery']['attempts']]==['google','searxng','bing_cn']
    assert 'Google/SearXNG' in next(e['detail'] for e in wb.monitor_state(tid)['events'] if e['kind']=='search.fallback')
    assert calls[0].startswith('https://www.google.com/') and calls[1].startswith('https://searx.be/') and calls[2].startswith('https://cn.bing.com/')


def test_controlled_search_records_backend_and_candidates(main):
    tid,patch=main
    patch.setattr(wb.rounds.public,'fetch_public',lambda url: b'<html><li class="b_algo"><h2><a href="https://example.org/archive">Research archive</a></h2><div class="b_caption">Archive record</div></li></html>')
    out=call(tid,'search',plan={'query':'archive','language':'en','providers':['bing_cn'],'limit':3})
    assert out['ok'] and out['discovery']['origin']=='controlled'
    assert out['discovery']['attempts'][0]['provider']=='bing_cn'
    assert out['discovery']['candidates'][0]['id']=='Q001.1'
    state=wb.monitor_state(tid); assert state['searches'][0]['attempts'][0]['count']==1
    assert state['sources']==[] and not state['sealed']

def test_external_search_is_explicitly_unverified(main):
    tid,_=main
    out=call(tid,'search',plan={'query':'archive','external':{'tool':'web_search','results':[{'url':'https://example.org/archive','title':'Archive'}]}})
    assert out['ok'] and out['discovery']['origin']=='external_unverified'
    assert wb.monitor_state(tid)['searches'][0]['origin']=='external_unverified'

def test_fetch_is_not_search_and_candidate_binding(main):
    tid,patch=main
    patch.setattr(wb.rounds.public,'fetch_public',lambda url: (b'<html><li class="b_algo"><h2><a href="https://example.org/archive">Research archive</a></h2><div class="b_caption">Archive record</div></li></html>' if 'cn.bing.com' in url else (cases.BODIES['https://example.org/archive'].encode() if 'archive' in url else cases.BODIES['https://example.com/index'].encode())))
    patch.setattr(wb.rounds,'_parallel',lambda rows:[({**row,'retrieved_at':'now','text_sha256':wb.rounds.digest(b'abc'),'sha256':wb.rounds.digest(b'abc'),'bytes':3},b'abc','abc') for row in rows])
    s=call(tid,'search',plan={'query':'archive','providers':['bing_cn'],'limit':2}); cid=s['discovery']['candidates'][0]['id']
    out=call(tid,'investigate',plan={'objective':'verify','sources':[{'candidate_id':cid,'url':'https://example.org/archive','title':'Archive','channel':'web'},{'url':'https://example.com/index','title':'Index','channel':'primary'}]})
    assert out['ok']; state=wb.monitor_state(tid); assert state['searches'][0]['candidates'][0]['source_ids']==['S001']; assert any(e['kind']=='fetch' for e in state['events'])

def test_dashboard_can_be_disabled_and_state_is_projected(main):
    tid,_=main
    assert wb.monitor_state(tid)['task_id']==tid
    assert 'private' not in json.dumps(wb.monitor_state(tid),ensure_ascii=False).lower()
