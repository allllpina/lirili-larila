"""Hourly rates belong to the owner: hide them from others, resolve them on the server."""

from app.db.models import Collaborator, Role, TaskDocument
from app.repositories import AccessRepository
from app.services.exceptions import BusinessLogicError


def hide_rates(
    collaborators: list[Collaborator], keep_for: int | None = None
) -> list[Collaborator]:
    """Copies of the collaborators without a salary (except for `keep_for`)."""
    return [
        c if c.usr_id == keep_for else c.model_copy(update={"salary": None})
        for c in collaborators
    ]


def without_cost(doc):
    """Costs are derived from rates (cost / hours = rate), so they are as private as the rates."""
    doc.cost = 0.0
    return doc


def cost_for(doc, role: Role | None):
    """Reads: the cost is visible to the owner only."""
    return doc if role == "owner" else without_cost(doc)


def without_rates(task: TaskDocument) -> TaskDocument:
    """A task as clients and WebSocket events see it: no rates, no cost."""
    task.collaborators = hide_rates(task.collaborators)
    return without_cost(task)


async def resolve_task_collaborators(
    access_repo: AccessRepository, project_id: str, requested: list[Collaborator]
) -> list[Collaborator]:
    """Assignees get their rate from the project, never from the client."""
    rates = await access_repo.get_rates(project_id)
    resolved = []
    for assignee in requested:
        if assignee.usr_id not in rates:
            raise BusinessLogicError(
                f"User {assignee.usr_id} is not a member of the project"
            )
        resolved.append(assignee.model_copy(update={"salary": rates[assignee.usr_id]}))
    return resolved
