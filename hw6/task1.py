import heapq
import random
import tracemalloc
from datetime import date, timedelta


def read_sales(path, errors=None):
    """Построчно читает CSV-файл и возвращает корректные записи."""
    header_skipped = False

    with open(path, encoding='utf-8') as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()

            if not line or line.startswith('#'):
                continue

            if not header_skipped:
                header_skipped = True
                continue

            try:
                sale_date, category, product, qty, price = line.split(',')

                row = {
                    'date': sale_date,
                    'category': category,
                    'product': product,
                    'qty': int(qty),
                    'price': float(price)
                }

            except ValueError:
                if errors is not None:
                    errors.append((line_number, line))
                continue

            yield row


def daily_revenue(rows):
    """Возвращает выручку за каждый день."""
    current_date = None
    revenue = 0.0

    for row in rows:
        if row['date'] != current_date:
            if current_date is not None:
                yield current_date, round(revenue, 2)

            current_date = row['date']
            revenue = 0.0

        revenue += row['qty'] * row['price']

    if current_date is not None:
        yield current_date, round(revenue, 2)


def running_revenue(daily):
    """Возвращает выручку нарастающим итогом."""
    total = 0.0

    for day, revenue in daily:
        total += revenue
        yield day, round(total, 2)


def revenue_by_category(rows):
    """Возвращает суммарную выручку по категориям."""
    result = {}

    for row in rows:
        category = row['category']
        revenue = row['qty'] * row['price']

        result[category] = result.get(category, 0.0) + revenue

    return {
        category: round(revenue, 2)
        for category, revenue in result.items()
    }


def best_days(daily, n=3):
    """Возвращает n самых прибыльных дней."""
    return heapq.nlargest(n, daily, key=lambda item: item[1])


# Тестовые данные из задания
SAMPLE = '''# выгрузка продаж
date,category,product,qty,price

2026-10-01,books,Dune,2,500
2026-10-01,food,tea,3,120.5
2026-10-02,books,Solaris,1,450
# комментарий посреди файла
2026-10-02,food,coffee,много,300
2026-10-02,toys,ball,4,250
2026-10-03,food,tea,10,120.5
2026-10-03,books,Dune
'''


def make_big(path='sales_big.csv', days=365, rows_per_day=3000):
    """Создаёт большой CSV-файл для проверки памяти."""
    random.seed(0)

    cats = {
        'books': ['Dune', 'Solaris'],
        'food': ['tea', 'coffee'],
        'toys': ['ball', 'lego']
    }

    start = date(2025, 1, 1)

    with open(path, 'w', encoding='utf-8') as f:
        f.write('date,category,product,qty,price\n')

        for d in range(days):
            day = (start + timedelta(days=d)).isoformat()

            for _ in range(rows_per_day):
                c = random.choice(list(cats))
                qty = random.randint(1, 5) if random.random() > 0.001 else 'oops'

                f.write(
                    f'{day},{c},{random.choice(cats[c])},'
                    f'{qty},{random.randint(50, 900)}\n'
                )


# Ответ на теоретический вопрос:
#
# daily_revenue рассчитывает выручку до момента смены даты.
# Если файл не упорядочен, одна дата может встретиться несколько
# раз в разных частях файла. Тогда функция вернёт несколько
# отдельных сумм для одной даты вместо одной общей суммы.
#
# Для неупорядоченного файла можно использовать словарь,
# где ключом будет дата, а значением — накопленная выручка.
# В таком случае сложность по памяти увеличится с O(1)
# до O(D), где D — количество уникальных дат.
# Если нужен хронологический порядок, даты придётся отсортировать.


if __name__ == '__main__':
    import types

    with open('sales_sample.csv', 'w', encoding='utf-8') as f:
        f.write(SAMPLE)

    errors = []
    rows = list(read_sales('sales_sample.csv', errors))

    assert len(rows) == 5

    assert rows[1] == {
        'date': '2026-10-01',
        'category': 'food',
        'product': 'tea',
        'qty': 3,
        'price': 120.5
    }

    assert [no for no, _ in errors] == [8, 11]

    daily = list(daily_revenue(read_sales('sales_sample.csv')))

    assert daily == [
        ('2026-10-01', 1361.5),
        ('2026-10-02', 1450.0),
        ('2026-10-03', 1205.0)
    ]

    assert list(running_revenue(iter(daily))) == [
        ('2026-10-01', 1361.5),
        ('2026-10-02', 2811.5),
        ('2026-10-03', 4016.5)
    ]

    assert revenue_by_category(read_sales('sales_sample.csv')) == {
        'books': 1450.0,
        'food': 1566.5,
        'toys': 1000.0
    }

    assert best_days(
        daily_revenue(read_sales('sales_sample.csv')), 2
    ) == [
        ('2026-10-02', 1450.0),
        ('2026-10-01', 1361.5)
    ]

    assert isinstance(
        read_sales('sales_sample.csv'), types.GeneratorType
    )

    assert isinstance(daily_revenue([]), types.GeneratorType)

    print('Все тесты успешно пройдены!')

    # Проверка на большом файле
    print('\nГенерация большого CSV-файла...')
    make_big()

    print('Измерение потребления памяти...')

    tracemalloc.start()

    top_days = best_days(
        daily_revenue(
            read_sales('sales_big.csv')
        )
    )

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert peak < 1024 * 1024, 'Превышен лимит памяти'

    print('Проверка потребления памяти успешно пройдена!')

    # Текущее потребление памяти: 0.61 КБ
    # Пиковое потребление памяти: 34.87 КБ