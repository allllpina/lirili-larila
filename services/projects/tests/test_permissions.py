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

RANK = {"viewer": 0, "editor": 1, "owner": 2}

# name -> (minimum role, call). Mirrors the permission table in the docs.
OPERATIONS = {
    "read_project": (
        "viewer",
        lambda c, h, t: c.get(f"/projects/{t['project']}", headers=h),
    ),
    "read_task": ("viewer", lambda c, h, t: c.get(f"/tasks/{t['task']}", headers=h)),
    "create_page": (
        "editor",
        lambda c, h, t: c.post(
            f"/projects/{t['project']}/pages", headers=h, json={"name": "P"}
        ),
    ),
    "edit_project_name": (
        "editor",
        lambda c, h, t: c.patch(
            f"/projects/{t['project']}", headers=h, json={"name": "New"}
        ),
    ),
    "edit_project_members": (
        "owner",
        lambda c, h, t: c.patch(
            f"/projects/{t['project']}", headers=h, json={"collaborators": []}
        ),
    ),
    "edit_task": (
        "editor",
        lambda c, h, t: c.patch(
            f"/tasks/{t['task']}", headers=h, json={"priority": "high"}
        ),
    ),
    "move_task": (
        "editor",
        lambda c, h, t: c.post(
            f"/tasks/{t['task']}/move",
            headers=h,
            json={"to_board_id": t["other_board"]},
        ),
    ),
    "delete_task": (
        "editor",
        lambda c, h, t: c.delete(f"/tasks/{t['task']}", headers=h),
    ),
    "delete_page": (
        "editor",
        lambda c, h, t: c.delete(f"/pages/{t['page']}", headers=h),
    ),
    "cost_report": (
        "owner",
        lambda c, h, t: c.get(f"/projects/{t['project']}/cost-report", headers=h),
    ),
    "delete_project": (
        "owner",
        lambda c, h, t: c.delete(f"/projects/{t['project']}", headers=h),
    ),
}


@pytest.fixture
def team(client, alice, bob, carol):
    project = create_project(
        client,
        alice,
        collaborators=[
            collaborator(BOB, permission="editor"),
            collaborator(CAROL, permission="viewer"),
        ],
    )
    page = create_page(client, alice, project["_id"])
    board = create_board(client, alice, page["_id"])
    other_board = create_board(client, alice, page["_id"], name="Done")
    task = create_task(client, alice, board["_id"])
    return {
        "project": project["_id"],
        "page": page["_id"],
        "board": board["_id"],
        "other_board": other_board["_id"],
        "task": task["_id"],
        "headers": {"owner": alice, "editor": bob, "viewer": carol},
    }


@pytest.mark.parametrize("operation", OPERATIONS)
@pytest.mark.parametrize("role", ["viewer", "editor", "owner"])
def test_permission_matrix(client, team, operation, role):
    minimum, call = OPERATIONS[operation]

    resp = call(client, team["headers"][role], team)

    allowed = RANK[role] >= RANK[minimum]
    if allowed:
        assert resp.status_code in (200, 201), f"{role} -> {operation}: {resp.text}"
    else:
        assert resp.status_code == 403, f"{role} -> {operation}: {resp.text}"


def test_my_role_is_reported_per_user(client, team):
    for role, headers in team["headers"].items():
        resp = client.get(f"/projects/{team['project']}", headers=headers)
        assert resp.json()["my_role"] == role

    mine = client.get("/projects", headers=team["headers"]["viewer"])
    assert [p["my_role"] for p in mine.json()] == ["viewer"]
