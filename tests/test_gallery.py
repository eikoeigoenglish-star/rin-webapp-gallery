import importlib.util
import re
from pathlib import Path
base=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('catalog',base/'scripts/update_catalog.py')
cat=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cat)

def test_repo_list():
    assert len(cat.REPOSITORIES)==10
    assert len(set(x[0] for x in cat.REPOSITORIES))==10
    assert cat.REPOSITORIES[-1][0]=='forest-school-express'

def test_mock_api(monkeypatch):
    def fake(path,params=None,token=None):
        if path.endswith('/commits'):
            if params and params.get('path')=='data':
                return [{'sha':'c'*40,'commit':{'committer':{'date':'2026-12-25T00:00:00Z'}}}]
            if params and params.get('path'): return []
            return [{'sha':'d'*40,'commit':{'committer':{'date':'2026-12-26T00:00:00Z'}}}]
        return {'private':False}
    monkeypatch.setattr(cat,'request_json',fake)
    monkeypatch.setattr(cat, 'collect_study_stats', lambda *a: {'questionCount': 2000, 'coverage':'過去問11回・模試8回'})
    a=cat.fetch_one('kyoto-kentei','京都検定','certification',None)
    assert a['status']=='ok'
    assert a['questionCount']==2000
    assert a['dataUpdatedAt']=='2026-12-25T00:00:00Z'
    assert a['codeUpdatedAt']=='2026-12-26T00:00:00Z'

def test_failure_is_not_reported_as_fresh(monkeypatch):
    def bad(*a,**kw): raise cat.GitHubError(403,'rate limit')
    monkeypatch.setattr(cat,'request_json',bad)
    a=cat.fetch_one('kyoto-kentei','京都検定','certification',None)
    assert a['status']=='unavailable' and a['codeUpdatedAt'] is None

def test_gallery_links_and_order():
    apps=(base/'apps.js').read_text()
    assert apps.index('label: "VIRTUAL WORLD"') < apps.index('label: "HISTORY"')
    assert 'https://eikoeigoenglish-star.github.io/forest-school-express/' in apps
    assert apps.count('repo: "') == 10
    assert apps.count('id: "') == 14 # 4 category ids + 10 app ids

def test_html_and_scripts():
    html=(base/'index.html').read_text()
    assert 'id="simple-link-groups"' in html
    assert 'id="catalog-last-checked"' in html
    assert 'apps.js?v=20261226' in html
    js=(base/'app.js').read_text()
    assert 'cache: "no-store"' in js
    assert 'data/catalog.json' in js and 'raw.githubusercontent.com' in js
    assert 'codeUpdatedAt' in js and 'dataUpdatedAt' in js


def test_question_totals_and_coverage(monkeypatch):
    sample = {
        'data/questions.json': [{'exam':2008}, {'exam':2010}, {'exam':2025}],
    }
    monkeypatch.setattr(cat, 'read_remote_json', lambda repo, branch, path: sample[path])
    totals = cat.collect_study_stats('rin-japanese-history-1st-grade','main',None)
    assert totals == {'questionCount':3,'coverage':'2008〜2025年度（3年度分）'}


def test_kyoto_scope_includes_three_distinct_datasets(monkeypatch):
    samples = {'data/questions.json':[{'exam':12},{'exam':13}],
               'data/theme-2026-toyotomi.json':[{'id':1}],
               'data/mock-2026-01.json':{'questions':[{'id':'m1'},{'id':'m2'}]}}
    monkeypatch.setattr(cat, 'list_data_files', lambda *_:['questions.json','mock-2026-01.json'])
    monkeypatch.setattr(cat, 'read_remote_json', lambda repo, branch, path:samples[path])
    totals = cat.collect_study_stats('kyoto-kentei','main',None)
    assert totals['questionCount']==5
    assert totals['coverage']=='過去問2回・2026年公開テーマ・模試1回'


def test_missing_stats_are_not_invented(monkeypatch):
    def fail(*a): raise cat.GitHubError(404, 'missing source')
    monkeypatch.setattr(cat, 'read_remote_json', fail)
    monkeypatch.setattr(cat,'request_json', lambda path,params=None,token=None:
        {'private':False, 'default_branch':'main'} if path.endswith('kyoto-kentei') else [])
    row = cat.fetch_one('kyoto-kentei','京都検定','certification',None)
    assert row['status']=='partial'
    assert row['questionCount'] is None
    assert row['coverage'] is None
