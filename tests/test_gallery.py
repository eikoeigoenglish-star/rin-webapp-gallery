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
    a=cat.fetch_one('kyoto-kentei','京都検定','certification',None)
    assert a['status']=='ok'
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
    assert 'data/catalog.json' in js
    assert 'codeUpdatedAt' in js and 'dataUpdatedAt' in js
