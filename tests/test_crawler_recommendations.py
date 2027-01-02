import importlib.util
from pathlib import Path
import pytest

ENTRY=Path(__file__).resolve().parents[1]/'capabilities/plan.py'
spec=importlib.util.spec_from_file_location('crawler_plan',ENTRY)
router=importlib.util.module_from_spec(spec)
spec.loader.exec_module(router)
data=router.load()


@pytest.fixture(autouse=True)
def _assume_local_readiness(monkeypatch):
    """These tests cover routing semantics only; host readiness is covered by adapter_status tests."""
    monkeypatch.setattr(router.st, 'assess', lambda *a, **k: {
        'status': 'READY', 'reason': 'test fixture', 'missing': [], 'evidence': []})

def picks(need, have):
    route=router.plan(data,'generic',[need],have)
    return [Path(s['script']).stem for s in route['next_steps']]

@pytest.mark.parametrize('name,need,have',[
    ('scrapy','static-site',['public-seed','same-domain','page-budget','scrapy-ready']),
    ('crawlee','static-site',['public-seed','same-domain','page-budget','crawlee-ready']),
    ('crawl4ai','render',['public-url','js-required','browser-ready','time-budget']),
])
def test_agent_nominates_only_when_ready(name,need,have,monkeypatch):
    monkeypatch.setattr(router.st, 'assess', lambda root, path, action=None, probe=False, _n='research_'+name: {
        'status': 'READY' if Path(path).stem == _n else 'UNVERIFIED',
        'reason': 'test fixture', 'missing': [], 'evidence': []})
    assert picks(need,have)==['research_'+name]
    for token in have:
        if token.endswith('-ready'):
            continue  # readiness comes from the assessment fixture above, not from --have tokens
        assert not picks(need,[x for x in have if x!=token])
    assert not picks(need,['access-denied'])

def test_one_framework_and_no_duplicate_collection():
    inputs=['public-seed','same-domain','page-budget','crawlee-ready','scrapy-ready']
    route=router.plan(data,'generic',['static-site'],inputs)
    assert picks('static-site',inputs)==['research_crawlee']
    assert {Path(i['path']).stem for i in route['requirements'][0]['choices'] if not i['missing']}=={'research_scrapy','research_crawlee'}
    assert picks('batch',['public-urls','budget'])==['research_public_fetch_batch']
    assert not picks('static-site',['public-urls','budget'])


@pytest.mark.parametrize('have,mode', [(['public-url','saved-model'],'reuse-model'),(['public-url','example'],'learn-visible-value'),(['public-url','example','saved-model'],'reuse-model')])
def test_structured_modes(have,mode):
    lane=router.plan(data,'generic',['structured'],have)['requirements'][0]
    assert lane['first'].endswith('research_autoscraper.py')
    assert next(x for x in lane['choices'] if x['path']==lane['first'])['mode']==mode
    assert not picks('structured',['html','example'])
    assert not picks('structured',['http-403','public-url','saved-model'])

@pytest.mark.parametrize('boundary',sorted(router.BOUNDARY_FACTS))
def test_boundary_overrides_even_ready_network_inputs(boundary):
    have=['public-url','js-required','browser-ready','time-budget',boundary]
    route=router.plan(data,'generic',['render'],have)
    assert route['requirements'][0]['state']=='blocked_by_facts' and not route['next_steps']
    assert not route['requirements'][0]['review_only']
    for n in ('extract','markdown'):
        assert len(picks(n,['html',boundary]))==1

@pytest.mark.parametrize('n,facts',[('static-site',['public-seed','same-domain','page-budget','scrapy-ready','crawlee-ready']),('batch',['public-urls','budget']),('render',['public-url','js-required','browser-ready','time-budget'])])
def test_page_budget_is_not_wire_request_cap(n,facts):
    assert picks(n,facts) and not picks(n,facts+['hard-request-cap'])

def test_static_render_contradiction():
    assert not picks('render',['public-url','js-required','browser-ready','time-budget','static-html-sufficient'])
    assert not picks('static-site',['public-seed','same-domain','page-budget','crawlee-ready','js-required'])


def test_network_denial_does_not_invalidate_existing_corpus():
    route=router.plan(data,'generic',['sample','render'],['corpus','public-url','js-required','time-budget','browser-ready','http-403'])
    assert [(lane['need'],lane['state']) for lane in route['requirements']]==[('sample','candidate'),('render','blocked_by_facts')]
    assert [x['needs'] for x in route['next_steps']]==[['sample']]


def test_multineed_candidates_are_scheduled_once():
    route=router.plan(data,'reddit',['body','roots'],['url'],'post')
    assert len(route['next_steps'])==1
    assert route['next_steps'][0]['script'].endswith('research_reddit_public.py')
    assert route['next_steps'][0]['needs']==['body','roots']
    route=router.plan(data,'generic',['fulltext','table'],['document'])
    assert len(route['next_steps'])==1
    assert route['next_steps'][0]['needs']==['fulltext','table']


def test_dependency_dag_schedules_only_ready_parent():
    route=router.plan(data,'youtube',['thread'],['url'],'video')
    assert route['order']==[['roots'],['replies']]
    assert route['next_steps'][0]['needs']==['roots']
    checked=router.check(route,[])
    assert checked['blocked_by']=={'replies':['roots']}
    assert checked['next_steps'][0]['needs']==['roots']


def test_catalog_is_generated_and_has_one_entry_per_card():
    path=ENTRY.parent/'SCRIPT_CATALOG.md'
    assert path.read_bytes()==router.render_catalog(data)
    assert path.read_bytes().count(b'\n### `')==len(data['cards'])


def test_registry_contract_rejects_missing_failure_branch():
    broken={'schema':1,'skill':'DRL','cards':[dict(data['cards'][0])]}
    broken['cards'][0]['failure_branches'].pop('boundary')
    assert any(x.startswith('invalid-failure-branches:') for x in router.audit(broken,router.ROOT)['errors'])


def test_plan_reports_selected_inputs_outputs_exclusions_and_failure_paths():
    route=router.plan(data,'generic',['render'],['public-url','js-required','browser-ready','time-budget'],'page')
    choice=next(x for x in route['requirements'][0]['choices'] if x['path']==route['requirements'][0]['first'])
    assert choice['input_modes'][0]['name']=='default'
    assert choice['outputs'] and choice['failure_branches'] and choice['category']
    assert choice['dependencies']=={'local_scripts':[],'optional':[]}
    assert route['requirements'][0]['depends_on']==[] and route['executed'] is False
