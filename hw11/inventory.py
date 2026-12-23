from contextlib import contextmanager


class InventoryError(Exception):
    """Базовое исключение для модуля склада."""
    pass


class UnknownItemError(InventoryError, LookupError):
    def __init__(self, sku):
        self.sku = sku
        super().__init__(f'Товар {sku} не найден на складе')


class InsufficientStockError(InventoryError):
    def __init__(self, sku, requested, available):
        self.sku = sku
        self.requested = requested
        self.available = available

        super().__init__(
            f'Недостаточно товара {sku}: '
            f'нужно {requested}, доступно {available}'
        )

    @property
    def shortage(self):
        return self.requested - self.available


class InvalidQuantityError(InventoryError, ValueError):
    pass

class Inventory:
    def __init__(self):
        self._items = {}

    @staticmethod
    def _validate_quantity(qty):
        if (
            not isinstance(qty, int)
            or isinstance(qty, bool)
            or qty <= 0
        ):
            raise InvalidQuantityError(
                f'Количество должно быть целым '
                f'положительным числом, получено {qty!r}'
            )

    def add(self, sku, qty):
        self._validate_quantity(qty)

        self._items[sku] = self._items.get(sku, 0) + qty

    def quantity(self, sku):
        try:
            return self._items[sku]
        except KeyError:
            raise UnknownItemError(sku) from None

    def remove(self, sku, qty):
        self._validate_quantity(qty)

        available = self.quantity(sku)

        if qty > available:
            raise InsufficientStockError(
                sku, qty, available
            )

        self._items[sku] -= qty

    @contextmanager
    def transaction(self):
        snapshot = self._items.copy()

        try:
            yield self
        except BaseException:
            self._items = snapshot
            raise


if __name__ == '__main__':
    inv = Inventory()

    inv.add('apple', 10)
    inv.add('pear', 3)
    inv.add('apple', 5)

    assert inv.quantity('apple') == 15

    for bad in (0, -1, 2.5, '3', True):
        try:
            inv.add('apple', bad)
            assert False, f'Ожидали InvalidQuantityError для {bad!r}'
        except InvalidQuantityError as e:
            assert isinstance(e, ValueError)
            assert isinstance(e, InventoryError)

    try:
        inv.remove('kiwi', 1)
        assert False
    except UnknownItemError as e:
        assert e.sku == 'kiwi'
        assert isinstance(e, LookupError)
        assert isinstance(e, InventoryError)
        assert 'kiwi' in str(e)
        assert e.__suppress_context__ or e.__context__ is None

    try:
        inv.remove('pear', 5)
        assert False
    except InsufficientStockError as e:
        assert (
            e.sku,
            e.requested,
            e.available,
            e.shortage
        ) == ('pear', 5, 3, 2)

    assert inv.quantity('pear') == 3

    with inv.transaction():
        inv.remove('apple', 5)
        inv.add('kiwi', 7)

    assert inv.quantity('apple') == 10
    assert inv.quantity('kiwi') == 7

    try:
        with inv.transaction():
            inv.remove('apple', 4)
            inv.add('plum', 2)
            inv.remove('pear', 100)

        assert False
    except InsufficientStockError:
        pass

    assert inv.quantity('apple') == 10
    assert inv.quantity('pear') == 3

    try:
        inv.quantity('plum')
        assert False
    except UnknownItemError:
        pass

    try:
        with inv.transaction():
            inv.remove('apple', 1)
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        pass

    assert inv.quantity('apple') == 10

    # Дополнительное задание:
    with inv.transaction():
        inv.remove('apple', 1)

        try:
            with inv.transaction():
                inv.remove('apple', 2)
                inv.remove('pear', 100)
        except InsufficientStockError:
            pass

        assert inv.quantity('apple') == 9

    assert inv.quantity('apple') == 9

    try:
        with inv.transaction():
            inv.remove('apple', 1)

            with inv.transaction():
                inv.remove('apple', 1)

            raise RuntimeError
    except RuntimeError:
        pass

    assert inv.quantity('apple') == 9

    # Дополнительные собственные проверки

    #  Некорректное количество при списании
    for bad in (0, -1, 1.5, '2', True, False, None):
        try:
            inv.remove('apple', bad)
            assert False
        except InvalidQuantityError:
            pass

    assert inv.quantity('apple') == 9

    #  Списание всего остатка
    inv.add('orange', 5)
    inv.remove('orange', 5)

    assert inv.quantity('orange') == 0

    # Повторное пополнение товара
    inv.add('orange', 2)

    assert inv.quantity('orange') == 2

    # Откат при SystemExit
    try:
        with inv.transaction():
            inv.add('banana', 10)
            raise SystemExit
    except SystemExit:
        pass

    try:
        inv.quantity('banana')
        assert False
    except UnknownItemError:
        pass

    # Недостаток товара не является ошибкой поиска
    assert not issubclass(
        InsufficientStockError, LookupError
    )

    print('Все проверки успешно пройдены!')

# UnknownItemError наследуется от LookupError, поскольку
# ошибка возникает при поиске отсутствующего товара.
# InsufficientStockError не является ошибкой поиска:
# товар найден, но его количества недостаточно.