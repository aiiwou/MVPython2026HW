import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def fetch(url):
    time.sleep(random.uniform(0.1, 0.5))
    if random.random() < 0.1:
        raise ConnectionError(f"не удалось загрузить {url}")
    return len(url) * 100


def download_all(urls, max_workers):
    results = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(fetch, url): url for url in urls}

        for future in as_completed(futures):
            url = futures[future]
            try:
                results[url] = future.result()
            except Exception as exc:
                results[url] = f"error: {exc}"

    return results


if __name__ == "__main__":
    urls = [f"https://example.com/page/{i}" for i in range(50)]

    for workers in (1, 5, 20, 50):
        start = time.perf_counter()
        results = download_all(urls, workers)
        elapsed = time.perf_counter() - start
        print(f"max_workers={workers}, адресов={len(results)}, время={elapsed:.3f} с")
