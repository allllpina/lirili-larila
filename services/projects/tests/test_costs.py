import pytest

from tests.helpers import (
    BOB,
    CAROL,
    collaborator,
    create_board,
    create_page,
    create_project,
    create_task,
)


@pytest.fixture
def costed(client, alice, bob, carol, mongo_db):
    project = create_project(
        client,
        alice,
        collaborators=[
            collaborator(BOB, salary=25.0, permission="editor"),
            collaborator(CAROL, salary=40.0, permission="viewer"),
        ],
    )
    page = create_page(client, alice, project["_id"])
    board = create_board(client, alice, page["_id"])
    task = create_task(client, alice, board["_id"], collaborators=[collaborator(BOB)])
    client.put(
        "/tasks/edit_task",
        headers=alice,
        params={"task_id": task["_id"]},
        json={"status": "complete", "time_to_complete": 2.0},
    )
    for collection, doc_id in (
        ("projects", project["_id"]),
        ("pages", page["_id"]),
        ("boards", board["_id"]),
    ):
        mongo_db[collection].update_one({"_id": doc_id}, {"$set": {"cost": 123.0}})
    return {
        "project": project["_id"],
        "page": page["_id"],
        "board": board["_id"],
        "task": task["_id"],
        "headers": {"owner": alice, "editor": bob, "viewer": carol},
    }


def costs_seen_by(client, headers, ids) -> dict:
    return {
        "project": client.get(
            f"/projects/get_project/{ids['project']}", headers=headers
        ).json()["cost"],
        "mine": client.get("/projects/my_projects", headers=headers).json()[0]["cost"],
        "page": client.get(f"/pages/get_page/{ids['page']}", headers=headers).json()[
            "cost"
        ],
        "board": client.get(
            f"/boards/get_board/{ids['board']}", headers=headers
        ).json()["cost"],
        "task": client.get(f"/tasks/get_task/{ids['task']}", headers=headers).json()[
            "cost"
        ],
    }


def test_the_owner_sees_every_cost(client, costed):
    seen = costs_seen_by(client, costed["headers"]["owner"], costed)

    assert seen == {
        "project": 123.0,
        "mine": 123.0,
        "page": 123.0,
        "board": 123.0,
        "task": 50.0,
    }


@pytest.mark.parametrize("role", ["editor", "viewer"])
def test_other_roles_never_see_a_cost(client, costed, role):
    seen = costs_seen_by(client, costed["headers"][role], costed)

    assert set(seen.values()) == {0.0}


def test_reading_as_another_role_does_not_damage_stored_costs(client, costed, mongo_db):
    costs_seen_by(client, costed["headers"]["viewer"], costed)

    assert mongo_db["tasks"].find_one({"_id": costed["task"]})["cost"] == 50.0
    assert mongo_db["boards"].find_one({"_id": costed["board"]})["cost"] == 123.0


def test_write_responses_carry_no_cost(client, costed):
    resp = client.put(
        "/pages/edit_page",
        headers=costed["headers"]["editor"],
        params={"page_id": costed["page"]},
        json={"name": "Renamed"},
    )

    assert resp.status_code == 200
    assert resp.json()["cost"] == 0.0


def test_websocket_events_carry_no_cost(client, costed, bob_token):
    url = f"/projects/ws/{costed['project']}?token={bob_token}"
    with client.websocket_connect(url) as ws:
        client.put(
            "/tasks/edit_task",
            headers=costed["headers"]["owner"],
            params={"task_id": costed["task"]},
            json={"priority": "high"},
        )
        message = ws.receive_json()

    assert message["content"]["cost"] == 0.0
