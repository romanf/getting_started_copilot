from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src import app as app_module


client = TestClient(app_module.app)
initial_activities = deepcopy(app_module.activities)


@pytest.fixture(autouse=True)
def restore_activities():
    app_module.activities.clear()
    app_module.activities.update(deepcopy(initial_activities))
    yield
    app_module.activities.clear()
    app_module.activities.update(deepcopy(initial_activities))


def test_root_redirects_to_static_index():
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_details():
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Chess Club"] == initial_activities["Chess Club"]


def test_signup_adds_trimmed_email_to_activity():
    response = client.post(
        "/activities/Chess%20Club/signup",
        params={"email": "  student@mergington.edu  "},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Signed up student@mergington.edu for Chess Club"
    }
    assert "student@mergington.edu" in app_module.activities["Chess Club"]["participants"]


def test_signup_rejects_unknown_activity():
    response = client.post(
        "/activities/Unknown%20Club/signup",
        params={"email": "student@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_empty_email():
    response = client.post(
        "/activities/Chess%20Club/signup",
        params={"email": "   "},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email cannot be empty"


def test_signup_rejects_duplicate_participant():
    response = client.post(
        "/activities/Chess%20Club/signup",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 400
    assert "already signed up" in response.json()["detail"]


def test_unregister_removes_participant():
    response = client.request(
        "DELETE",
        "/activities/Chess%20Club/unregister",
        params={"email": "michael@mergington.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered michael@mergington.edu from Chess Club"
    }
    assert "michael@mergington.edu" not in app_module.activities["Chess Club"]["participants"]


def test_unregister_rejects_unknown_activity():
    response = client.request(
        "DELETE",
        "/activities/Unknown%20Club/unregister",
        params={"email": "student@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_empty_email():
    response = client.request(
        "DELETE",
        "/activities/Chess%20Club/unregister",
        params={"email": "   "},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Email cannot be empty"


def test_unregister_rejects_non_participant():
    response = client.request(
        "DELETE",
        "/activities/Chess%20Club/unregister",
        params={"email": "student@mergington.edu"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student is not signed up for this activity"
