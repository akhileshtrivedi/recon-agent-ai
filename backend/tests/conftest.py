import os, tempfile
from pathlib import Path
import pytest
# Test database is separate from developer data.
_tmp=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+str(Path(_tmp.name)/'test.db')
os.environ['AI_ENABLED']='false'
from fastapi.testclient import TestClient
from app.main import app
@pytest.fixture
def client():
    with TestClient(app) as c: yield c
