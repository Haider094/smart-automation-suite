"""
tests/api/test_api.py

REST API test suite targeting JSONPlaceholder (https://jsonplaceholder.typicode.com).
Covers: status codes, schema validation, CRUD operations, error handling,
response time, and pagination.
"""

import pytest
import jsonschema
import time


# ---------------------------------------------------------------------------
# JSON schemas
# ---------------------------------------------------------------------------

POST_SCHEMA = {
    "type": "object",
    "required": ["id", "title", "body", "userId"],
    "properties": {
        "id":     {"type": "integer"},
        "title":  {"type": "string"},
        "body":   {"type": "string"},
        "userId": {"type": "integer"},
    },
    "additionalProperties": False,
}

USER_SCHEMA = {
    "type": "object",
    "required": ["id", "name", "username", "email"],
    "properties": {
        "id":       {"type": "integer"},
        "name":     {"type": "string"},
        "username": {"type": "string"},
        "email":    {"type": "string"},
    },
}

COMMENT_SCHEMA = {
    "type": "object",
    "required": ["id", "postId", "name", "email", "body"],
    "properties": {
        "id":     {"type": "integer"},
        "postId": {"type": "integer"},
        "name":   {"type": "string"},
        "email":  {"type": "string"},
        "body":   {"type": "string"},
    },
}


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def validate(instance, schema):
    jsonschema.validate(instance=instance, schema=schema)


# ---------------------------------------------------------------------------
# GET tests
# ---------------------------------------------------------------------------

class TestGetPosts:
    """Tests for GET /posts"""

    def test_get_all_posts_status_200(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts")
        assert response.status_code == 200

    def test_get_all_posts_returns_list(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts")
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 100

    def test_get_single_post_schema(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts/1")
        assert response.status_code == 200
        validate(response.json(), POST_SCHEMA)

    def test_get_nonexistent_post_returns_404(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts/99999")
        assert response.status_code == 404

    def test_get_posts_response_time_under_2s(self, api_session, api_base_url):
        start = time.time()
        api_session.get(f"{api_base_url}/posts")
        elapsed = time.time() - start
        assert elapsed < 2.0, f"Response too slow: {elapsed:.2f}s"

    @pytest.mark.parametrize("post_id", [1, 10, 50, 100])
    def test_get_post_by_id(self, api_session, api_base_url, post_id):
        response = api_session.get(f"{api_base_url}/posts/{post_id}")
        assert response.status_code == 200
        assert response.json()["id"] == post_id

    def test_filter_posts_by_user(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts", params={"userId": 1})
        assert response.status_code == 200
        posts = response.json()
        assert all(p["userId"] == 1 for p in posts)

    def test_content_type_is_json(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts/1")
        assert "application/json" in response.headers.get("Content-Type", "")


# ---------------------------------------------------------------------------
# POST tests
# ---------------------------------------------------------------------------

class TestCreatePost:
    """Tests for POST /posts"""

    def test_create_post_returns_201(self, api_session, api_base_url):
        payload = {"title": "Automation Test", "body": "Created by test suite", "userId": 1}
        response = api_session.post(f"{api_base_url}/posts", json=payload)
        assert response.status_code == 201

    def test_create_post_returns_created_resource(self, api_session, api_base_url):
        payload = {"title": "Automation Test", "body": "Created by test suite", "userId": 1}
        response = api_session.post(f"{api_base_url}/posts", json=payload)
        data = response.json()
        assert data["title"] == payload["title"]
        assert data["body"] == payload["body"]
        assert "id" in data

    def test_create_post_id_is_integer(self, api_session, api_base_url):
        payload = {"title": "Test", "body": "Body", "userId": 1}
        response = api_session.post(f"{api_base_url}/posts", json=payload)
        assert isinstance(response.json()["id"], int)


# ---------------------------------------------------------------------------
# PUT / PATCH tests
# ---------------------------------------------------------------------------

class TestUpdatePost:
    """Tests for PUT and PATCH /posts/{id}"""

    def test_put_updates_post(self, api_session, api_base_url):
        payload = {"id": 1, "title": "Updated Title", "body": "Updated body", "userId": 1}
        response = api_session.put(f"{api_base_url}/posts/1", json=payload)
        assert response.status_code == 200
        assert response.json()["title"] == "Updated Title"

    def test_patch_updates_title_only(self, api_session, api_base_url):
        response = api_session.patch(f"{api_base_url}/posts/1", json={"title": "Patched Title"})
        assert response.status_code == 200
        assert response.json()["title"] == "Patched Title"


# ---------------------------------------------------------------------------
# DELETE tests
# ---------------------------------------------------------------------------

class TestDeletePost:
    """Tests for DELETE /posts/{id}"""

    def test_delete_post_returns_200(self, api_session, api_base_url):
        response = api_session.delete(f"{api_base_url}/posts/1")
        assert response.status_code == 200

    def test_delete_returns_empty_body(self, api_session, api_base_url):
        response = api_session.delete(f"{api_base_url}/posts/1")
        assert response.json() == {}


# ---------------------------------------------------------------------------
# Users & nested resources
# ---------------------------------------------------------------------------

class TestUsers:
    """Tests for /users and nested resources"""

    def test_get_all_users(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/users")
        assert response.status_code == 200
        assert len(response.json()) == 10

    def test_user_schema_valid(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/users/1")
        validate(response.json(), USER_SCHEMA)

    def test_get_comments_for_post(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts/1/comments")
        assert response.status_code == 200
        comments = response.json()
        assert len(comments) > 0
        validate(comments[0], COMMENT_SCHEMA)

    def test_all_comments_belong_to_post(self, api_session, api_base_url):
        response = api_session.get(f"{api_base_url}/posts/1/comments")
        assert all(c["postId"] == 1 for c in response.json())
