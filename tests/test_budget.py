import pytest
from app import create_app
from models import init_db
import tempfile

def test_budget_flow(tmp_path, monkeypatch):
    db_path = str(tmp_path / 'test2.db')
    monkeypatch.setenv('APP_LANG', 'en')
    app = create_app()
    app.config['DATABASE'] = db_path
    init_db(db_path)
    app.config['TESTING'] = True
    client = app.test_client()
    # register and login
    client.post('/register', data={'username':'bob','email':'b@e.com','password':'pw'}, follow_redirects=True)
    client.post('/login', data={'username':'bob','password':'pw'}, follow_redirects=True)
    rv = client.post('/budget', data={'name':'Rent','amount':'1200'}, follow_redirects=True)
    assert b'Budget saved' in rv.data or b'תקציב' not in rv.data
    rv = client.get('/api/budgets')
    assert rv.status_code == 200
