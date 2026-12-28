import downloader


def test_success(monkeypatch):
    monkeypatch.setattr(downloader, "fetch", lambda url: 1200)
    url = "https://example.com"
    assert downloader.download_all([url], 1) == {url: 1200}


def test_error(monkeypatch):
    def fake_fetch(url):
        if url == "bad":
            raise ConnectionError(f"не удалось загрузить {url}")
        return 500

    monkeypatch.setattr(downloader, "fetch", fake_fetch)
    results = downloader.download_all(["bad", "good"], 2)

    assert results == {"bad": "error: не удалось загрузить bad", "good": 500}


def test_all_urls(monkeypatch):
    monkeypatch.setattr(downloader, "fetch", lambda url: len(url) * 100)
    urls = [f"https://example.com/page/{i}" for i in range(50)]
    results = downloader.download_all(urls, 5)

    assert results == {url: len(url) * 100 for url in urls}
