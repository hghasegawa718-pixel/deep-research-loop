"""Uncapped citation counts, with bounded concurrent transport and full review."""
import sys
from pathlib import Path
import pytest
import round_support as cases
sys.path.insert(0, str(cases.ROOT / 'scripts/tools'))
import research_drl_workbench as wb


def word(i):
    return ''.join(chr(97 + (i // scale) % 26) for scale in (676,26,1))


def many(n):
    sources, claims, lines, refs, bodies = [], [], [], [], {}
    for i in range(1,n+1):
        tag = word(i)
        sid = f'S{i:03d}'
        url = f'https://{tag}.example.org/record' + ('_(v2)?a=1&b=2' if i == n else '')
        statement = 'The archive records item ' + tag
        quote = 'The catalog describes item ' + tag
        sources.append(dict(url=url,title=tag,channel='web' if i%2 else 'primary'))
        bodies[url] = (quote + ' in the manuscript series.').encode()
        claims.append(dict(source_id=sid,text=statement,quote=quote,
                           ratings=['inconsistent' if not i%2 else 'consistent','consistent','neutral']))
        lines.append(f'{statement} [{sid}].')
        refs.append(f'- [{sid}] Record {tag}. {url}')
    packet = dict(cases.packet(),claims=claims)
    article = chr(10).join(['# Inventory','','## Evidence','', (chr(10)*2).join(lines),'',
                            packet['limitations'],'','## References','',*refs,''])
    return sources, bodies, article, packet


@pytest.fixture
def env(tmp_path,monkeypatch):
    monkeypatch.setenv('DRL_WORKBENCH_ROOT',str(tmp_path/'tasks'))
    monkeypatch.setenv('DRL_GATEWAY_HOME',str(tmp_path/'gateway'))
    monkeypatch.setattr(wb,'ROLE','main')
    return monkeypatch


def reviewed(env,n):
    sources,bodies,article,packet=many(n)
    env.setattr(wb.rounds.public,'fetch_public',bodies.__getitem__)
    tid=wb.op_task_open('Archive inventory',mode='forensic')['task_id']
    for i in range(0,n,8):
        batch=wb.op_investigate(tid,dict(objective='Verify public records',sources=sources[i:i+8]))
        assert batch['ok'],batch.get('errors')
    assert wb.op_article_write(tid,'v0001',article)['ok']
    outcome=wb.op_ground(tid,packet=packet)
    assert outcome.get('review_ready'),str(outcome)[:500]
    assert outcome['analysis']['cited_sources']==n
    ticket=wb.op_review_request(tid)['ticket_id']
    assert wb.op_review_bind(ticket,'session:large-citation-review')['ok']
    env.setattr(wb,'ROLE','reviewer')
    env.setenv('DRL_REVIEWER_SESSION_ID','session:large-citation-review')
    view=wb.op_review_read(ticket)
    assert len(view['claim_targets'])==len(view['fresh_sources'])==n
    return tid,ticket,view


def test_many_review_and_export(env):
    n=502
    tid,ticket,view=reviewed(env,n)
    checks=[dict(claim_id=c['claim_id'],source_id=c['source_id'],quote=c['quote'],
                 assessment='The record supports the statement on '+c['source_id']) for c in view['claim_targets']]
    opinion=dict(verdict='pass',summary='Checked each source.',findings=[])
    assert not wb.op_review_submit(ticket,dict(opinion,claim_checks=checks[:-1]))['ok']
    assert wb.op_review_submit(ticket,dict(opinion,claim_checks=checks))['sealed']
    env.setattr(wb,'ROLE','main')
    result=wb._invoke('publish',{'task_id':tid})
    assert result.get('completed'),result.get('errors')
    assert result['workflow']['output']=='release_verified_bundle'
    from docx import Document
    doc=Document(result['bundle']['files']['docx']['path'])
    targets={rel.target_ref for rel in doc.part.rels.values() if rel.is_external}
    assert targets=={item['url'] for item in view['fresh_sources']}
    labels={run.text for para in doc.paragraphs for run in para.runs if run.font.superscript}
    assert {f'[S{i:03d}]' for i in range(1,n+1)} <= labels
    assert Path(result['bundle']['files']['md']['path']).read_bytes()==result['artifact_text'].encode()


def test_revision_rechecks_every_source(env):
    tid,ticket,view=reviewed(env,13)
    result=wb.op_review_submit(ticket,dict(verdict='revise_required',summary='Check date records.',findings=[]))
    assert result['ok'] and not result['sealed']
    env.setattr(wb,'ROLE','main')
    latest=wb.op_status(tid)['research']['latest_batch']
    assert latest['automatic'] and len(latest['source_ids'])==13


def test_window_size_and_tail(env):
    seen=[]
    def fetch(rows):
        seen.append(len(rows))
        return rows
    env.setattr(wb.rounds,'_parallel',fetch)
    assert list(wb.rounds._fetch_windows(list(range(1001))))==list(range(1001))
    assert max(seen)==8 and seen[-1]==1
    assert wb.rounds.grounding.extract_citations('Example [S1000].')==['S1000']


def test_per_request_limit_is_not_a_citation_limit(env):
    sources,_,_,_=many(9)
    tid=wb.op_task_open('Archive inventory',mode='forensic')['task_id']
    env.setattr(wb.rounds.public,'fetch_public',lambda url: pytest.fail('Invalid plan must fail before fetch'))
    assert wb.op_investigate(tid,dict(objective='Check input',sources=sources))['errors']==['SOURCE_BATCH_SIZE']


def test_case_can_continue_past_250_batches(env):
    sources, bodies, _, _ = many(2)
    env.setattr(wb.rounds.public,'fetch_public',bodies.__getitem__)
    tid=wb.op_task_open('Check historical retries',mode='forensic')['task_id']
    task,_=wb._resolve(tid)
    flow=wb.rounds.load(task,tid)
    flow['batches']=[dict(id=f'B{i}',round=0,source_ids=[],attempts=[dict(row,error='TimeoutError',
                     reason='FETCH_TIMEOUT') for row in sources]) for i in range(1,251)]
    result=wb.rounds.collect(task,flow,dict(objective='Check retry recovery',sources=sources))
    assert result['batch']['id']=='B251' and result['coverage']['complete']
