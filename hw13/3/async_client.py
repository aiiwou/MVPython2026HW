import asyncio
import random
import time


TIMEOUT = 1.0
MAX_RETRIES = 3
LIMIT = 5


async def fake_api(request_id):
    delay = random.uniform(0.1, 2.0)
    await asyncio.sleep(delay)
    if random.random() < 0.1:
        raise ConnectionError(f"запрос {request_id}: сервер вернул 500")
    return {"id": request_id, "delay": round(delay, 2)}


async def fetch_with_retry(request_id, semaphore=None):
    """Возвращает пару (ответ или None, число повторов)."""
    if semaphore is None:
        semaphore = asyncio.Semaphore(LIMIT)

    for attempt in range(MAX_RETRIES + 1):
        try:
            async with semaphore:
                response = await asyncio.wait_for(fake_api(request_id), TIMEOUT)
            return response, attempt
        except (ConnectionError, asyncio.TimeoutError):
            if attempt == MAX_RETRIES:
                return None, attempt
            await asyncio.sleep(0.1 * 2 ** attempt)


async def main():
    start = time.perf_counter()
    semaphore = asyncio.Semaphore(LIMIT)
    tasks = [fetch_with_retry(i, semaphore) for i in range(1, 51)]
    results = await asyncio.gather(*tasks)

    success = sum(response is not None for response, _ in results)
    failed = len(results) - success
    retries = sum(count for _, count in results)
    elapsed = time.perf_counter() - start

    print(f"Успешных запросов: {success}")
    print(f"Окончательных ошибок: {failed}")
    print(f"Всего повторов: {retries}")
    print(f"Общее время: {elapsed:.2f} с")
    return success, failed, retries


if __name__ == "__main__":
    asyncio.run(main())
