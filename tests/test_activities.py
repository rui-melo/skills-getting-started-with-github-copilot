import pytest
from fastapi.testclient import TestClient


def test_root_redirects_to_static_app(client: TestClient) -> None:
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_all_activity_details(
    client: TestClient, activities: dict
) -> None:
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activities


def test_signup_adds_student_to_activity(
    client: TestClient, activities: dict
) -> None:
    activity_name = "Chess Club"
    email = "new.student@mergington.edu"

    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for {activity_name}"
    }
    assert activities[activity_name]["participants"][-1] == email


def test_signup_rejects_duplicate_student(
    client: TestClient, activities: dict
) -> None:
    activity_name = "Chess Club"
    email = activities[activity_name]["participants"][0]

    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Student already signed up for this activity"
    }
    assert activities[activity_name]["participants"].count(email) == 1


def test_signup_rejects_unknown_activity(client: TestClient) -> None:
    response = client.post(
        "/activities/Unknown/signup",
        params={"email": "new.student@mergington.edu"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}


def test_unregister_removes_matching_entries_only_from_selected_activity(
    client: TestClient, activities: dict
) -> None:
    email = "student@example.com"
    activities["Chess Club"]["participants"] = [
        email,
        "other@example.com",
        email,
    ]
    activities["Art Club"]["participants"] = [email]

    response = client.delete(
        "/activities/Chess Club/signup", params={"email": email}
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {email} from Chess Club"
    }
    assert activities["Chess Club"]["participants"] == ["other@example.com"]
    assert activities["Art Club"]["participants"] == [email]


@pytest.mark.parametrize(
    ("activity_name", "email", "expected_detail"),
    [
        ("Unknown", "student@example.com", "Activity not found"),
        (
            "Chess Club",
            "absent@example.com",
            "Student is not signed up for this activity",
        ),
    ],
)
def test_unregister_returns_not_found_for_missing_registration(
    client: TestClient,
    activity_name: str,
    email: str,
    expected_detail: str,
) -> None:
    response = client.delete(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": expected_detail}
