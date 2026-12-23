from contextlib import contextmanager


class ErrorCollector:
    def __init__(self, *exc_types):
        self.exc_types = exc_types or (Exception,)
        self.errors = []

    @contextmanager
    def catch(self, item):
        try:
            yield

        except self.exc_types as e:
            e.add_note(f'при обработке {item!r}')
            self.errors.append((item, e))

    def __bool__(self):
        return bool(self.errors)

    def raise_if_any(self, message='Ошибки пакетной обработки'):
        if self.errors:
            raise ExceptionGroup(
                message,
                [error for _, error in self.errors]
            )


def read_sales(path, collector=None):
    if collector is None:
        collector = ErrorCollector(ValueError)

    with open(path, encoding='utf-8') as f:
        header_skipped = False

        for line_number, line in enumerate(f, start=1):
            line = line.strip()

            if not line or line.startswith('#'):
                continue

            if not header_skipped:
                header_skipped = True
                continue

            with collector.catch((line_number, line)):
                fields = line.split(',')

                if len(fields) != 5:
                    raise ValueError(
                        'Строка должна содержать 5 полей'
                    )

                date, category, product, qty, price = fields

                row = {
                    'date': date,
                    'category': category,
                    'product': product,
                    'qty': int(qty),
                    'price': float(price)
                }

            if (
                collector.errors
                and collector.errors[-1][0] == (line_number, line)
            ):
                continue

            yield row


# В предыдущей реализации read_sales ошибки сохранялись
# в обычный список errors в виде номера и содержимого строки.
#
# ErrorCollector позволяет дополнительно сохранять сами
# исключения, их типы, сообщения и диагностические заметки.
# Логика перехвата ошибок вынесена в отдельный класс,
# который можно повторно использовать в других функциях.
#
# ExceptionGroup позволяет после завершения обработки
# сообщить сразу обо всех накопленных ошибках.


if __name__ == '__main__':

    def process(x):
        if x < 0:
            raise ValueError(f'отрицательное число {x}')

        if x == 0:
            raise ZeroDivisionError('деление на ноль')

        return 10 / x

    collector = ErrorCollector(ValueError, ZeroDivisionError)
    results = []

    for x in [5, -1, 2, 0, -7]:
        with collector.catch(x):
            results.append(process(x))

    assert results == [2.0, 5.0]
    assert bool(collector)

    assert [item for item, _ in collector.errors] == [
        -1, 0, -7
    ]

    assert collector.errors[0][1].__notes__ == [
        'при обработке -1'
    ]
    try:
        with ErrorCollector(ValueError).catch('x'):
            raise TypeError('не наш тип')

        assert False

    except TypeError:
        pass

    got = {}

    try:
        collector.raise_if_any()

    except* ValueError as eg:
        got['value'] = len(eg.exceptions)

    except* ZeroDivisionError as eg:
        got['zero'] = len(eg.exceptions)

    assert got == {
        'value': 2,
        'zero': 1
    }

    ErrorCollector().raise_if_any()

    # Дополнительные собственные проверки

    # 5. Проверка bool()
    empty = ErrorCollector()

    assert not bool(empty)

    with empty.catch('test'):
        raise ValueError('ошибка')

    assert bool(empty)

    # 6. Перехват Exception по умолчанию
    default_collector = ErrorCollector()

    with default_collector.catch(1):
        raise RuntimeError('ошибка выполнения')

    assert len(default_collector.errors) == 1
    assert isinstance(
        default_collector.errors[0][1],
        RuntimeError
    )

    # 7. KeyboardInterrupt не должен перехватываться
    interrupt_collector = ErrorCollector()

    try:
        with interrupt_collector.catch('interrupt'):
            raise KeyboardInterrupt

        assert False

    except KeyboardInterrupt:
        pass

    assert not interrupt_collector

    # 8. Проверка пользовательского сообщения ExceptionGroup
    try:
        collector.raise_if_any('Пользовательское сообщение')

    except ExceptionGroup as e:
        assert e.message == 'Пользовательское сообщение'
        assert len(e.exceptions) == 3

    # 9. Проверка переработанной функции read_sales
    from tempfile import TemporaryDirectory
    from pathlib import Path

    with TemporaryDirectory() as directory:
        path = Path(directory) / 'sales.csv'

        path.write_text(
            '# Выгрузка продаж\n'
            'date,category,product,qty,price\n'
            '2026-10-01,food,tea,3,120.5\n'
            '2026-10-01,food,coffee,abc,250\n'
            '\n'
            '2026-10-02,food,bread,2,50\n'
            'битая строка\n'
            '2026-10-03,food,milk,4,wrong\n'
            '2026-10-03,food,cheese,1,300\n',
            encoding='utf-8'
        )

        sales_collector = ErrorCollector(ValueError)

        sales = list(read_sales(path, sales_collector))

        assert len(sales) == 3

        assert sales[0] == {
            'date': '2026-10-01',
            'category': 'food',
            'product': 'tea',
            'qty': 3,
            'price': 120.5
        }

        assert [row['product'] for row in sales] == [
            'tea', 'bread', 'cheese'
        ]

        assert len(sales_collector.errors) == 3

        assert [
            item[0] for item, _ in sales_collector.errors
        ] == [4, 7, 8]

        caught = 0

        try:
            sales_collector.raise_if_any(
                'Ошибки чтения продаж'
            )

        except* ValueError as eg:
            caught = len(eg.exceptions)

        assert caught == 3

    print('Все проверки успешно пройдены!')