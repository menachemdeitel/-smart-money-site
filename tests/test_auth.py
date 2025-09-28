import os
import tempfile
import pytest
from app import create_app
from models import init_db

@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / 'test.db')
    monkeypatch.setenv('APP_LANG', 'en')
    app = create_app()
    app.config['DATABASE'] = db_path
    init_db(db_path)
    app.config['TESTING'] = True
    client = app.test_client()
    yield client

def test_register_and_login(client):
    rv = client.post('/register', data={'username':'alice','email':'a@example.com','password':'pass'}, follow_redirects=True)
    assert b'Registered successfully' in rv.data or b'Registered' in rv.data
    rv = client.post('/login', data={'username':'alice','password':'pass'}, follow_redirects=True)
    assert b'Logged in' in rv.data or b'Hi alice' in rv.data
