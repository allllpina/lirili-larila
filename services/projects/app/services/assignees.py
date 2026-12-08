"""Assigning members to tasks."""

from app.db.models import Collaborator
from app.repositories import AccessRepository
from app.services.exceptions import BusinessLogicError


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
