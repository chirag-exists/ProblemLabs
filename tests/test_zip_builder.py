from io import BytesIO
import zipfile

from backend.models import Problem
from backend.zip_builder import build_zip


def test_build_zip_includes_expected_files():
    problem = Problem(
        slug="sample-problem",
        title="Sample Problem",
        category="SaaS",
        source_name="Test Source",
        source_url="http://example.com",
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

    data = build_zip(problem)

    with zipfile.ZipFile(BytesIO(data)) as zf:
        names = set(zf.namelist())

    assert f"{problem.slug}/README.md" in names
    assert f"{problem.slug}/article.md" in names
    assert f"{problem.slug}/sample_code/backend/main.py" in names
    assert f"{problem.slug}/sample_code/frontend/src/App.jsx" in names
