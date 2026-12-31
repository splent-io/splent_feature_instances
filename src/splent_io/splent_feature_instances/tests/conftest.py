from splent_framework.fixtures.fixtures import *  # noqa: F401,F403

import pytest
from splent_framework.db import db
from splent_framework.instances.catalog import Catalog
from splent_framework.instances.settings import EXTENSION
from splent_io.splent_feature_auth.models import User


@pytest.fixture(autouse=True)
def site(test_app, monkeypatch, tmp_path):
    """As if the app under test were the one of 2026."""
    uri = f"sqlite:///{tmp_path}/list"
    monkeypatch.setitem(test_app.config, "BABEL_SUPPORTED_LOCALES", ["en"])
    monkeypatch.setitem(test_app.config, "BABEL_DEFAULT_LOCALE", "en")
    monkeypatch.setitem(test_app.config, "SPLENT_INSTANCES", "true")
    monkeypatch.setitem(test_app.config, "SPLENT_INSTANCE", "2026")
    monkeypatch.setitem(test_app.extensions, EXTENSION, {"uri": uri})
    known = Catalog.at(uri)
    for name in ("2025", "2026"):
        known.add(name, f"Course {name}")
        known.ready(name)
    known.make_current("2026")
    return known


@pytest.fixture
def accounts(test_client):
    with test_client.application.app_context():
        for name in ("root", "ana"):
            role = "admin" if name == "root" else "user"
            user = User(email=f"{name}@us.es", active=True, role=role)
            user.set_password("test1234")
            db.session.add(user)
        db.session.commit()
