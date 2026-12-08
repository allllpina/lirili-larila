from types import SimpleNamespace

import pytest

from app.db.models import Collaborator
from app.domain.privacy import cost_for, hide_rates
from app.domain.roles import at_least, resolve_role


def collab(user_id: int, salary: float) -> Collaborator:
    return Collaborator(usr_id=user_id, role="dev", salary=salary)


@pytest.mark.parametrize(
    "role, minimum, expected",
    [
        ("owner", "owner", True),
        ("owner", "viewer", True),
        ("editor", "editor", True),
        ("editor", "owner", False),
        ("viewer", "editor", False),
        (None, "viewer", False),
    ],
)
def test_at_least(role, minimum, expected):
    assert at_least(role, minimum) is expected


def test_resolve_role():
    collaborators = [{"usr_id": 2, "permission": "viewer"}, {"usr_id": 3}]

    assert resolve_role(1, collaborators, 1) == "owner"
    assert resolve_role(1, collaborators, 2) == "viewer"
    assert resolve_role(1, collaborators, 3) == "editor"  # legacy: no permission
    assert resolve_role(1, collaborators, 4) is None


def test_hide_rates_keeps_only_the_requested_users_rate():
    hidden = hide_rates([collab(1, 10.0), collab(2, 20.0)], keep_for=2)

    assert [c.salary for c in hidden] == [None, 20.0]


def test_hide_rates_does_not_touch_its_input():
    original = [collab(1, 10.0)]

    hide_rates(original)

    assert original[0].salary == 10.0


def test_cost_is_visible_to_the_owner_only():
    assert cost_for(SimpleNamespace(cost=5.0), "owner").cost == 5.0
    assert cost_for(SimpleNamespace(cost=5.0), "editor").cost == 0.0
    assert cost_for(SimpleNamespace(cost=5.0), None).cost == 0.0
