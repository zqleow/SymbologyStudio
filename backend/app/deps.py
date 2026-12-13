"""FastAPI dependencies: database session, current user, service."""

import re
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.errors import UnauthenticatedError
from app.field_catalog import FieldCatalog
from app.repository import ConfigurationRepository
from app.service import ConfigurationService, User
from app.settings import Settings

_USER_ID = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def get_session(request: Request) -> Iterator[Session]:
    session: Session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_optional_user(
    x_user_id: Annotated[
        str | None,
        Header(
            description="Simulated identity (stand-in for real authentication). "
            "Letters, digits, '.', '_' or '-', up to 64 characters.",
            examples=["alice"],
        ),
    ] = None,
) -> User | None:
    # Stand-in for authentication. With real auth (e.g. OIDC), this function
    # would validate a bearer token and return the user from its claims; no
    # route or service code would need to change.
    if x_user_id is None or x_user_id == "":
        return None
    if not _USER_ID.match(x_user_id):
        raise UnauthenticatedError("X-User-Id is not a valid user id.")
    return User(id=x_user_id)


def require_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise UnauthenticatedError("This action requires the X-User-Id header.")
    return user


def get_service(
    request: Request, session: Annotated[Session, Depends(get_session)]
) -> ConfigurationService:
    settings: Settings = request.app.state.settings
    catalog: FieldCatalog = request.app.state.field_catalog
    return ConfigurationService(
        ConfigurationRepository(session),
        catalog,
        field_validation=settings.field_validation,
    )


SessionDep = Annotated[Session, Depends(get_session)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(require_user)]
ServiceDep = Annotated[ConfigurationService, Depends(get_service)]
