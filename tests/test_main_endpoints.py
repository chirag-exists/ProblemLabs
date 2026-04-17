from backend import main
from backend.models import Problem


def _create_problem(session):
    problem = Problem(
        slug="sample-problem",
        title="Sample Problem",
        category="SaaS",
        source_name="Test Source",
        source_url="http://example.com/problem",
        published_at="2024-01-01",
        article_md="Article",
        problem_txt="Problem",
        solution_txt="Solution",
        architecture_txt="Architecture",
        implementation_plan_txt="Plan",
        monetization_txt="Monetization",
        sample_readme="Readme",
        sample_backend_main="main",
        sample_backend_models="models",
        sample_backend_services="services",
        sample_backend_requirements="requirements",
        sample_frontend_app="app",
    )
    session.add(problem)
    session.commit()
    session.refresh(problem)
    return problem


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "model" in data


def test_status_endpoint_limits_logs(client):
    main._state["is_running"] = True
    main._state["logs"] = [{"msg": f"log {i}", "level": "info", "ts": i} for i in range(40)]

    response = client.get("/api/news/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["is_running"] is True
    assert len(payload["logs"]) == 30


def test_problem_list_get_download_and_delete(client, test_db):
    session = test_db()
    problem = _create_problem(session)

    list_response = client.get("/api/problems")
    assert list_response.status_code == 200
    assert list_response.json()[0]["slug"] == "sample-problem"

    detail_response = client.get(f"/api/problems/{problem.id}")
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == problem.id

    missing_response = client.get("/api/problems/99999")
    assert missing_response.status_code == 404

    download_response = client.get(f"/api/problems/{problem.id}/download")
    assert download_response.status_code == 200
    assert "application/zip" in download_response.headers["content-type"]

    session.refresh(problem)
    assert problem.download_count == 1

    delete_response = client.delete(f"/api/problems/{problem.id}")
    assert delete_response.status_code == 200

    remaining = session.query(Problem).filter(Problem.id == problem.id).first()
    assert remaining is None


def test_trigger_fetch_rejects_when_running(client):
    main._state["is_running"] = True

    response = client.post("/api/news/fetch")

    assert response.status_code == 409
