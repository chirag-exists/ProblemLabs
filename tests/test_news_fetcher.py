import feedparser

from backend import news_fetcher


class Entry(dict):
    def __getattr__(self, item):
        try:
            return self[item]
        except KeyError as exc:
            raise AttributeError(item) from exc


class Feed:
    def __init__(self, entries):
        self.entries = entries


def test_clean_html_strips_tags_and_entities():
    text = "<p>Hello&nbsp;World</p><br>More"
    assert news_fetcher._clean_html(text) == "Hello World More"


def test_fetch_articles_deduplicates_and_extracts_fields(monkeypatch):
    entries = [
        Entry(title="Title One", link="http://example.com/a", summary="<b>Summary A</b>"),
        Entry(title="Title One Duplicate", link="http://example.com/a", summary="Summary A2"),
        Entry(
            title="Title Two",
            link="http://example.com/b",
            summary="Summary B",
            content=[{"value": "<p>Full Text</p>"}],
        ),
    ]
    monkeypatch.setattr(news_fetcher, "RSS_SOURCES", [{"url": "http://rss", "name": "Test"}])
    monkeypatch.setattr(feedparser, "parse", lambda url: Feed(entries))

    articles = news_fetcher.fetch_articles()

    assert len(articles) == 2
    assert articles[0]["summary"] == "Summary A"
    assert articles[1]["full_text"] == "Full Text"
