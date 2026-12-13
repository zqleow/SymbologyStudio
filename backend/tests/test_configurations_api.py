"""End-to-end API behaviour: default, save, reopen, list, share."""

from fastapi.testclient import TestClient

from tests.conftest import as_user, create_config, make_body

API = "/api/v1"


def test_health_reports_database(client: TestClient) -> None:
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    assert response.json()["database"] in {"sqlite", "postgresql"}


def test_default_configuration_is_seeded(client: TestClient) -> None:
    response = client.get(f"{API}/configurations/default")
    assert response.status_code == 200
    body = response.json()
    assert body["isDefault"] is True
    assert body["visibility"] == "public"
    assert body["ownerId"] is None
    assert body["schemaVersion"] == 1
    assert body["config"]["symbolConfig"]["size"]["field"] == "Height"
    assert "Cmn_Name" in body["config"]["tableConfig"]["columns"]


def test_default_for_unknown_dataset_is_404_problem(client: TestClient) -> None:
    response = client.get(f"{API}/configurations/default", params={"datasetId": "nope"})
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "Not Found"


def test_create_requires_a_user(client: TestClient) -> None:
    response = client.post(f"{API}/configurations", json={"name": "x", "config": make_body()})
    assert response.status_code == 401


def test_create_rejects_malformed_user_id(client: TestClient) -> None:
    response = client.post(
        f"{API}/configurations",
        json={"name": "x", "config": make_body()},
        headers=as_user("not a valid id!"),
    )
    assert response.status_code == 401


def test_create_and_reopen(client: TestClient) -> None:
    response = client.post(
        f"{API}/configurations",
        json={"name": "  Tall trees  ", "description": "Mine", "config": make_body()},
        headers=as_user("alice"),
    )
    assert response.status_code == 201
    created = response.json()
    assert response.headers["location"] == f"{API}/configurations/{created['id']}"
    assert created["name"] == "Tall trees"  # trimmed
    assert created["visibility"] == "private"
    assert created["shareSlug"] is None
    assert created["ownerId"] == "alice"

    reopened = client.get(f"{API}/configurations/{created['id']}", headers=as_user("alice"))
    assert reopened.status_code == 200
    assert reopened.json()["config"] == created["config"]


def test_private_configuration_is_hidden_from_others(client: TestClient) -> None:
    created = create_config(client, "alice")
    url = f"{API}/configurations/{created['id']}"
    assert client.get(url, headers=as_user("bob")).status_code == 404
    assert client.get(url).status_code == 404


def test_list_scopes(client: TestClient) -> None:
    mine = create_config(client, "alice", "Alice private")
    theirs = create_config(client, "bob", "Bob public")
    client.post(
        f"{API}/configurations/{theirs['id']}/publish",
        json={"visibility": "public"},
        headers=as_user("bob"),
    )

    def names(scope: str, user: str | None = "alice") -> list[str]:
        headers = as_user(user) if user else {}
        response = client.get(f"{API}/configurations", params={"scope": scope}, headers=headers)
        assert response.status_code == 200, response.text
        return [item["name"] for item in response.json()["items"]]

    assert names("mine") == [mine["name"]]
    public = names("public")
    assert public[0] == "Standard: height and carbon storage"  # default listed first
    assert "Bob public" in public and "Alice private" not in public
    assert set(names("all")) == {
        "Standard: height and carbon storage",
        "Bob public",
        "Alice private",
    }
    assert "Alice private" not in names("all", user=None)


def test_list_mine_requires_user(client: TestClient) -> None:
    assert client.get(f"{API}/configurations", params={"scope": "mine"}).status_code == 401


def test_list_pagination(client: TestClient) -> None:
    for i in range(3):
        create_config(client, "alice", f"Config {i}")
    response = client.get(
        f"{API}/configurations",
        params={"scope": "mine", "limit": 2, "offset": 0},
        headers=as_user("alice"),
    )
    page = response.json()
    assert page["total"] == 3 and page["limit"] == 2 and len(page["items"]) == 2
    assert [i["name"] for i in page["items"]] == ["Config 2", "Config 1"]  # newest first

    rest = client.get(
        f"{API}/configurations",
        params={"scope": "mine", "limit": 2, "offset": 2},
        headers=as_user("alice"),
    ).json()
    assert [i["name"] for i in rest["items"]] == ["Config 0"]


def test_unlisted_share_link(client: TestClient) -> None:
    created = create_config(client, "alice")
    response = client.post(
        f"{API}/configurations/{created['id']}/publish",
        json={"visibility": "unlisted"},
        headers=as_user("alice"),
    )
    assert response.status_code == 200
    shared = response.json()
    assert shared["visibility"] == "unlisted"
    assert shared["shareSlug"] and shared["publishedAt"]

    # Anyone with the link can open it, even anonymously...
    via_link = client.get(f"{API}/shared/{shared['shareSlug']}")
    assert via_link.status_code == 200
    assert via_link.json()["id"] == created["id"]
    # ...but it is not listed publicly, and not readable by id.
    public = client.get(f"{API}/configurations", params={"scope": "public"}).json()
    assert created["id"] not in [i["id"] for i in public["items"]]
    assert (
        client.get(f"{API}/configurations/{created['id']}", headers=as_user("bob")).status_code
        == 404
    )


def test_publish_public_keeps_share_slug(client: TestClient) -> None:
    created = create_config(client, "alice")
    url = f"{API}/configurations/{created['id']}/publish"
    unlisted = client.post(url, json={"visibility": "unlisted"}, headers=as_user("alice")).json()
    public = client.post(url, json={"visibility": "public"}, headers=as_user("alice")).json()
    assert public["visibility"] == "public"
    assert public["shareSlug"] == unlisted["shareSlug"]  # old links keep working
    assert public["publishedAt"] == unlisted["publishedAt"]
    assert (
        client.get(f"{API}/configurations/{created['id']}", headers=as_user("bob")).status_code
        == 200
    )


def test_publish_is_idempotent(client: TestClient) -> None:
    created = create_config(client, "alice")
    url = f"{API}/configurations/{created['id']}/publish"
    first = client.post(url, json={"visibility": "public"}, headers=as_user("alice")).json()
    second = client.post(url, json={"visibility": "public"}, headers=as_user("alice"))
    assert second.status_code == 200
    assert second.json()["shareSlug"] == first["shareSlug"]


def test_visibility_cannot_narrow(client: TestClient) -> None:
    created = create_config(client, "alice")
    url = f"{API}/configurations/{created['id']}/publish"
    client.post(url, json={"visibility": "public"}, headers=as_user("alice"))
    response = client.post(url, json={"visibility": "unlisted"}, headers=as_user("alice"))
    assert response.status_code == 409


def test_cannot_publish_back_to_private(client: TestClient) -> None:
    created = create_config(client, "alice")
    response = client.post(
        f"{API}/configurations/{created['id']}/publish",
        json={"visibility": "private"},
        headers=as_user("alice"),
    )
    assert response.status_code == 422


def test_only_owner_can_publish(client: TestClient) -> None:
    created = create_config(client, "alice")
    url = f"{API}/configurations/{created['id']}/publish"
    # Private: other users cannot even see it.
    assert (
        client.post(url, json={"visibility": "public"}, headers=as_user("bob")).status_code == 404
    )
    client.post(url, json={"visibility": "public"}, headers=as_user("alice"))
    # Public: visible, but still not theirs to change.
    assert (
        client.post(url, json={"visibility": "public"}, headers=as_user("bob")).status_code == 403
    )


def test_default_cannot_be_republished_by_users(client: TestClient) -> None:
    default = client.get(f"{API}/configurations/default").json()
    response = client.post(
        f"{API}/configurations/{default['id']}/publish",
        json={"visibility": "public"},
        headers=as_user("alice"),
    )
    assert response.status_code == 403


def test_save_a_copy_records_source(client: TestClient) -> None:
    default = client.get(f"{API}/configurations/default").json()
    copy = create_config(client, "bob", "Bob's tweak", sourceId=default["id"])
    assert copy["sourceId"] == default["id"]


def test_copy_from_unlisted_link_is_allowed(client: TestClient) -> None:
    original = create_config(client, "alice")
    client.post(
        f"{API}/configurations/{original['id']}/publish",
        json={"visibility": "unlisted"},
        headers=as_user("alice"),
    )
    copy = create_config(client, "bob", "From link", sourceId=original["id"])
    assert copy["sourceId"] == original["id"]


def test_copy_from_private_source_is_rejected(client: TestClient) -> None:
    original = create_config(client, "alice")
    response = client.post(
        f"{API}/configurations",
        json={"name": "Sneaky", "config": make_body(), "sourceId": original["id"]},
        headers=as_user("bob"),
    )
    assert response.status_code == 422
    assert response.json()["errors"][0]["loc"] == "body.sourceId"


def test_unknown_share_slug_is_404(client: TestClient) -> None:
    assert client.get(f"{API}/shared/does-not-exist").status_code == 404


def test_unknown_route_uses_problem_details(client: TestClient) -> None:
    response = client.get(f"{API}/nope")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
