import asyncio

from backend import ai_processor


def test_extract_solution_name_parses_header():
    text = "=== SOLUTION NAME ===\nBrightPath\n\n=== TAGLINE ===\nText"
    assert ai_processor._extract_solution_name(text) == "BrightPath"


def test_extract_solution_name_falls_back():
    assert ai_processor._extract_solution_name("No header here") == "OpenSolve"


def test_classify_article_returns_relevant(monkeypatch):
    async def fake_llm(prompt, max_tokens=150, json_mode=True):
        return '{"relevant": true, "category": "SaaS", "problem_title": "Data Ops Pain"}'

    monkeypatch.setattr(ai_processor, "_llm", fake_llm)
    article = {"title": "Some News", "summary": "Summary"}

    result = asyncio.run(ai_processor.classify_article(article))

    assert result["relevant"] is True
    assert result["category"] == "SaaS"
    assert result["problem_title"] == "Data Ops Pain"


def test_classify_article_returns_none_for_irrelevant(monkeypatch):
    async def fake_llm(prompt, max_tokens=150, json_mode=True):
        return '{"relevant": false, "category": "", "problem_title": ""}'

    monkeypatch.setattr(ai_processor, "_llm", fake_llm)
    article = {"title": "Sports News", "summary": "Summary"}

    result = asyncio.run(ai_processor.classify_article(article))

    assert result is None


def test_process_articles_creates_problem_and_skips_duplicate(test_db, monkeypatch):
    from backend.models import Problem

    session = test_db()

    existing = Problem(
        slug="existing",
        title="Existing",
        category="SaaS",
        source_name="Test",
        source_url="http://example.com/b",
        published_at="2024-01-02",
    )
    session.add(existing)
    session.commit()

    articles = [
        {
            "title": "First Article",
            "summary": "Summary A",
            "url": "http://example.com/a",
            "source": "Test",
            "published": "2024-01-01",
        },
        {
            "title": "Second Article",
            "summary": "Summary B",
            "url": "http://example.com/b",
            "source": "Test",
            "published": "2024-01-02",
        },
    ]

    async def fake_classify(article):
        return {
            "relevant": True,
            "category": "SaaS",
            "problem_title": f"Problem {article['title']}",
        }

    async def fake_generate_package(article, classification):
        return {
            "title": classification["problem_title"],
            "category": classification["category"],
            "solution_name": "SolveIt",
            "source_name": article["source"],
            "source_url": article["url"],
            "published_at": article["published"],
            "article_md": "Article",
            "problem_txt": "Problem",
            "solution_txt": "Solution",
            "architecture_txt": "Arch",
            "implementation_plan_txt": "Plan",
            "monetization_txt": "Money",
        }

    async def fake_generate_code_skeleton(package):
        return {
            "sample_backend_main": "main",
            "sample_backend_models": "models",
            "sample_backend_services": "services",
            "sample_backend_requirements": "reqs",
            "sample_frontend_app": "app",
            "sample_readme": "readme",
        }

    from backend import sample_code_generator

    monkeypatch.setattr(ai_processor, "classify_article", fake_classify)
    monkeypatch.setattr(ai_processor, "generate_package", fake_generate_package)
    monkeypatch.setattr(sample_code_generator, "generate_code_skeleton", fake_generate_code_skeleton)

    logs = []

    def log_fn(message, level="info"):
        logs.append((message, level))

    state = {"progress": 0, "total": 0, "completed": 0}

    asyncio.run(ai_processor.process_articles(articles, session, log_fn, state))

    problems = session.query(Problem).all()
    assert len(problems) == 2
    new_problem = next(p for p in problems if p.source_url == "http://example.com/a")
    assert new_problem.slug.startswith("problem-first-article")
    assert state["total"] == 2
    assert state["completed"] == 2
    assert state["progress"] == 100
