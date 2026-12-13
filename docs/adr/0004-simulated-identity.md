# 0004: Simulated identity with an `X-User-Id` header

## Context
Saving "my configurations" and sharing them requires knowing who the user is.
The brief does not ask for authentication, and building it would take time from
the feature being assessed.

## Decision
The client sends `X-User-Id` (chosen from demo users in the header bar). The API
validates the format and treats it as the caller's identity. Reads work
anonymously; writes require the header.

Identity is isolated in two places: `get_optional_user` in `backend/app/deps.py`
and the `identity` middleware in `frontend/src/api/client.ts`.

## Alternatives
- **Real auth (OIDC / ArcGIS identity / SSO).** Correct for production; out of
  scope here.
- **No users (everything global).** Would make "my configurations" and sharing
  meaningless.

## Consequences
- Anyone can claim any user id. **This is not secure** and is called out in the
  README's limitations.
- Moving to real auth means replacing those two functions with token
  validation (e.g. JWT from an identity provider). Routes, services and the
  data model (`owner_id`) stay as they are.
