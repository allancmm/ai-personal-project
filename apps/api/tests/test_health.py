from flask.testing import FlaskClient


def test_health_reports_ok_when_the_database_answers(client: FlaskClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json == {"status": "ok"}
