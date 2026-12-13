# 0005: Sharing model

## Context
Users must be able to "publish their saved custom configurations so that other
users can use them". The mechanism is ours to choose.

## Decision
Three visibility levels, widening only:

| Visibility | Who can open it | Listed for others |
|---|---|---|
| `private` (on save) | Owner | No |
| `unlisted` | Anyone with the share link | No |
| `public` | Everyone | Yes |

- `POST /configurations/{id}/publish {visibility}` widens visibility (owner
  only). Repeating it is a no-op; narrowing returns `409`.
- The first share creates a random, unguessable `share_slug` (72 bits). Links
  are `?share=<slug>` and keep working when an unlisted configuration becomes
  public.
- **Saved configurations are immutable.** A shared link is therefore a stable
  snapshot. To change something, users save a new configuration; `source_id`
  records which one it was based on ("save a copy").
- Unauthorised reads return `404`, not `403`, so private configurations'
  existence is not revealed. `403` is used only when the caller can see the
  configuration but may not change it.

## Alternatives
- **A single `published` flag.** Simpler, but no way to share with one colleague
  without listing it for everyone.
- **Sharing with named users or groups (ACL table).** More precise, but needs
  real identity and a user directory (see ADR 0004).
- **Mutable configurations with live sharing.** Recipients would see the owner's
  later changes without warning. It also needs update endpoints, which the
  brief excludes.

## Consequences
- Withdrawing a share is not supported. Doing it would break others' links, so
  it needs a product decision first (e.g. tombstones that show "no longer
  shared").
- Versioned edits can be added later by keeping configurations immutable and
  adding a "revision" concept: a share link would point to a lineage, with the
  latest revision as the default view.
