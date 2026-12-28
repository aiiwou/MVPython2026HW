from primes import count_primes, count_threads, count_processes


def test_below_100():
    assert count_primes(0, 100) == 25


def test_below_million():
    assert count_primes(0, 1_000_000) == 78_498


def test_interval_boundaries():
    assert count_primes(0, 2) == 0
    assert count_primes(2, 3) == 1
    assert count_primes(11, 17) == 2  # 11 и 13, правая граница исключена
    assert count_primes(17, 17) == 0


def test_all_methods():
    n = 10_000
    expected = count_primes(0, n)
    assert count_threads(n, workers=2, chunks=7) == expected
    assert count_processes(n, workers=2, chunks=7) == expected
