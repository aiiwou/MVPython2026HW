from datetime import date


class DateRange:
    """Диапазон дат с заданным шагом в днях."""

    def __init__(self, start, stop, step=1):
        if step <= 0:
            raise ValueError('Шаг должен быть положительным')

        self.start = start
        self.stop = stop
        self.step = step

        self._range = range(
            start.toordinal(),
            stop.toordinal(),
            step
        )

    def __iter__(self):
        """Создаёт независимый итератор по датам."""
        for day in self._range:
            yield date.fromordinal(day)

    def __len__(self):
        """Возвращает количество дат в диапазоне."""
        return len(self._range)

    def __getitem__(self, index):
        """Поддерживает индексацию и срезы."""
        if isinstance(index, slice):
            sliced = self._range[index]

            if sliced.step <= 0:
                raise ValueError(
                    'Шаг среза должен быть положительным'
                )

            if len(sliced) == 0:
                return DateRange(
                    self.stop,
                    self.stop,
                    sliced.step
                )

            return DateRange(
                date.fromordinal(sliced.start),
                date.fromordinal(
                    min(sliced.stop, self.stop.toordinal())
                ),
                sliced.step
            )

        return date.fromordinal(self._range[index])

    def __contains__(self, item):
        """Проверяет принадлежность даты за O(1)."""
        if type(item) is not date:
            return False

        return item.toordinal() in self._range

    def __reversed__(self):
        """Создаёт итератор для обратного обхода."""
        for day in reversed(self._range):
            yield date.fromordinal(day)

    def __repr__(self):
        """Возвращает строковое представление объекта."""
        return (
            f'DateRange({self.start!r}, '
            f'{self.stop!r}, {self.step})'
        )

    def __eq__(self, other):
        """Сравнивает последовательности дат."""
        if not isinstance(other, DateRange):
            return NotImplemented

        return self._range == other._range


# Ответ на теоретический вопрос:
#
# DateRange является итерируемым контейнером, а не итератором.
# Каждый вызов __iter__ создаёт новый независимый генератор,
# который хранит собственное состояние обхода.
#
# Если бы __iter__ возвращал self, а текущая позиция хранилась
# внутри DateRange, все циклы использовали бы один итератор.
# Вложенный цикл изменял бы позицию внешнего цикла.
# Кроме того, после исчерпания итератора повторный обход
# без сброса состояния не вернул бы ни одной даты.
#
# Независимые генераторы позволяют многократно обходить
# один объект и использовать его во вложенных циклах.


if __name__ == '__main__':
    r = DateRange(date(2026, 10, 1), date(2026, 10, 11), 3)

    assert list(r) == [
        date(2026, 10, 1),
        date(2026, 10, 4),
        date(2026, 10, 7),
        date(2026, 10, 10)
    ]

    assert list(r) == list(r)
    assert sum(1 for a in r for b in r) == 16

    assert len(r) == 4

    assert len(DateRange(
        date(2026, 1, 1), date(2026, 1, 1)
    )) == 0

    assert len(DateRange(
        date(2026, 1, 5), date(2026, 1, 1)
    )) == 0

    assert r[0] == date(2026, 10, 1)
    assert r[-1] == date(2026, 10, 10)

    try:
        r[4]
        assert False, 'ожидали IndexError'
    except IndexError:
        pass

    assert date(2026, 10, 7) in r
    assert date(2026, 10, 8) not in r
    assert date(2026, 10, 13) not in r

    assert list(reversed(r))[0] == date(2026, 10, 10)

    assert repr(r) == (
        'DateRange(datetime.date(2026, 10, 1), '
        'datetime.date(2026, 10, 11), 3)'
    )

    assert DateRange(
        date(2026, 1, 1), date(2026, 1, 3)
    ) == DateRange(
        date(2026, 1, 1), date(2026, 1, 3)
    )

    big = DateRange(date(1, 1, 1), date(9999, 12, 31))

    assert date(2026, 10, 17) in big
    assert len(big) == 3652058

    # Дополнительное задание 2*: срезы
    s = r[1:3]

    assert isinstance(s, DateRange)
    assert list(s) == [
        date(2026, 10, 4),
        date(2026, 10, 7)
    ]

    assert list(r[::2]) == [
        date(2026, 10, 1),
        date(2026, 10, 7)
    ]

    # Дополнительные проверки
    for step in (0, -1):
        try:
            DateRange(date(2026, 1, 1), date(2026, 1, 10), step)
            assert False, 'ожидали ValueError'
        except ValueError:
            pass

    try:
        r[-5]
        assert False, 'ожидали IndexError'
    except IndexError:
        pass

    assert len(r[10:20]) == 0
    assert list(r[:]) == list(r)
    assert list(r[-2:]) == list(r)[-2:]

    print('Все тесты успешно пройдены!')
