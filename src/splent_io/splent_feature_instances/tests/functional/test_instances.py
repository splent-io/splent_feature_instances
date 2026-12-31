"""Who makes another, what goes to it, and what each state allows."""

import pytest
from splent_framework.db import db
from splent_framework.helpers.test_helpers_auth import login
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_instances import services

PATH = "/admin/instances"


@pytest.fixture
def prepared(monkeypatch):
    told = []

    def note(name, given):
        told.append((name, given))

    monkeypatch.setattr(services, "start_preparing", note)
    monkeypatch.setattr("splent_framework.instances.create.start_preparing", note)
    return told


def _as(client, name):
    client.get("/logout")
    login(client, f"{name}@us.es", "test1234")


def _post(client, path="", **data):
    return client.post(PATH + path, data=data, follow_redirects=True)


def test_only_whoever_runs_the_current_one(test_client, accounts, site, prepared):
    _as(test_client, "ana")
    assert test_client.get(PATH).status_code == 404
    assert _post(test_client, name="2027", title="Next").status_code == 404
    _as(test_client, "root")
    page = test_client.get(PATH).text
    assert "Course 2025" in page and "Create another" in page
    # An administrator of one that is not the current one only looks.
    site.make_current("2025")
    page = test_client.get(PATH).text
    assert "Course 2025" in page and "Course 2026" in page
    assert "Create another" not in page and PATH + "/" not in page
    assert _post(test_client, name="2027", title="Next").status_code == 404
    assert _post(test_client, "/2026/close").status_code == 404
    assert prepared == [] and site.get("2026").state == "ready"


def test_another_is_created(test_client, accounts, site, prepared):
    _as(test_client, "root")
    for name, title in (("2025", "Again"), ("20 27", "X"), ("..", "X"), ("2027", " ")):
        assert _post(test_client, name=name, title=title).status_code == 400
    assert prepared == []
    page = _post(test_client, name="2027", title="Course  2027").text
    assert "Course 2027" in page and "Being prepared" in page
    [(name, given)] = prepared
    assert name == "2027" and given["email"] == "root@us.es"
    # Only how to sign in, and never as it is written.
    assert set(given) == {"email", "password", "name", "surname"}
    assert "test1234" not in str(given)


def test_its_first_account(test_client, accounts, site):
    app = test_client.application
    with app.app_context():
        given = services.account_of(User.query.filter_by(email="root@us.es").one())
        services.first_account(site.get("2025"), given)
        # There were people already: nobody is let in.
        assert User.query.count() == 2
        User.query.delete()
        db.session.commit()
        services.first_account(site.get("2025"), {})
        assert User.query.count() == 0
        services.first_account(site.get("2025"), given)
    _as(test_client, "root")
    with app.app_context():
        assert User.query.one().role == "admin"
    assert test_client.get(PATH).status_code == 200


def test_what_each_state_allows(test_client, accounts, site, prepared):
    _as(test_client, "root")
    assert "Make another it first" in _post(test_client, "/2026/close").text
    _post(test_client, "/2025/close")
    assert site.get("2025").state == "closed"
    assert "changed meanwhile" in _post(test_client, "/2025/current").text
    assert "changed meanwhile" in _post(test_client, "/2025/forget").text
    _post(test_client, "/2025/reopen")
    assert site.get("2025").state == "ready"
    assert "not on the list" in _post(test_client, "/2020/close").text
    site.failed("2025", "no room")
    assert "no room" in test_client.get(PATH).text
    _post(test_client, "/2025/again")
    assert [name for name, _given in prepared] == ["2025"]
    site.failed("2025", "no room")
    _post(test_client, "/2025/forget")
    assert site.get("2025") is None
