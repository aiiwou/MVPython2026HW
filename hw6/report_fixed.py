from collections import deque


def read_orders(path):
    """Лениво читает заказы из файла."""
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()

            if line:
                yield line.split(',')


def totals_by_user(orders):
    """Сумма заказов по каждому пользователю."""
    result = {}

    for user, amount in orders:
        result[user] = result.get(user, 0.0) + float(amount)

    return result


def has_large_orders(orders, threshold=1000):
    """Есть ли хотя бы один заказ дороже threshold."""
    return any(
        float(amount) > threshold
        for _, amount in orders
    )


def vip_over_limit(totals, vip_users, vip_limits):
    """VIP-клиенты, превысившие установленный лимит.

    Клиенты без указанного лимита не участвуют в проверке.
    """
    return [
        user
        for user, limit in zip(vip_users, vip_limits)
        if totals.get(user, 0) > limit
    ]


def last_orders(path, n=5):
    """Последние n строк файла без загрузки всего файла."""
    if n < 0:
        raise ValueError('Количество строк не может быть отрицательным')

    if n == 0:
        return []

    with open(path, encoding='utf-8') as f:
        lines = deque(f, maxlen=n)

    return [line.strip() for line in lines]


def build_report(path, vip_users, vip_limits):
    """Формирует отчёт по заказам."""
    count = 0
    totals = {}
    has_large = False

    for user, amount in read_orders(path):
        amount = float(amount)

        count += 1

        totals[user] = totals.get(user, 0.0) + amount

        if amount > 1000:
            has_large = True

    return {
        'orders': count,
        'totals': totals,
        'has_large': has_large,
        'vip_over_limit': vip_over_limit(
            totals, vip_users, vip_limits
        ),
        'last': last_orders(path, 3),
    }