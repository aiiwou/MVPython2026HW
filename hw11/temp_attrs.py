from contextlib import contextmanager


@contextmanager
def temporary_attrs(obj, **changes):
    saved = []

    try:
        for name, value in changes.items():

            try:
                attributes = vars(obj)
            except TypeError:
                attributes = None

            if attributes is not None and name in attributes:
                existed = True
                old_value = attributes[name]

            else:
                existed = False
                old_value = None

                for cls in type(obj).__mro__:
                    slots = cls.__dict__.get('__slots__', ())

                    if isinstance(slots, str):
                        slots = (slots,)

                    if name in slots:
                        try:
                            old_value = getattr(obj, name)
                            existed = True
                        except AttributeError:
                            pass

                        break

            setattr(obj, name, value)

            saved.append((name, existed, old_value))

        yield obj

    finally:
        for name, existed, old_value in reversed(saved):
            if existed:
                setattr(obj, name, old_value)
            else:
                delattr(obj, name)

if __name__ == '__main__':

    # 1. Атрибуты класса и экземпляра
    class Settings:
        debug = False

        def __init__(self):
            self.timeout = 10

    s = Settings()

    with temporary_attrs(
        s, timeout=1, debug=True, region='eu'
    ) as obj:
        assert obj is s
        assert (s.timeout, s.debug, s.region) == (1, True, 'eu')

    assert s.timeout == 10
    assert s.debug is False
    assert not hasattr(s, 'region')
    assert 'debug' not in vars(s)

    # 2. Восстановление при исключении
    try:
        with temporary_attrs(s, timeout=0):
            raise RuntimeError('упали')
    except RuntimeError:
        pass

    assert s.timeout == 10

    # 3. Ошибка при установке атрибута
    class Slotted:
        __slots__ = ('a',)

        def __init__(self):
            self.a = 1

    sl = Slotted()

    try:
        with temporary_attrs(sl, a=2, b=3):
            assert False, 'тело не должно выполниться'
    except AttributeError:
        pass

    assert sl.a == 1

    # 4. Работа с атрибутами модуля
    import math

    original_pi = math.pi

    with temporary_attrs(math, pi=3):
        assert math.pi == 3

    assert math.pi == original_pi

    # Дополнительные собственные проверки

    # 5. Вложенные контекстные менеджеры
    with temporary_attrs(s, timeout=5):
        assert s.timeout == 5

        with temporary_attrs(s, timeout=1):
            assert s.timeout == 1

        assert s.timeout == 5

    assert s.timeout == 10

    # 6. Успешная подмена атрибута __slots__
    with temporary_attrs(sl, a=100):
        assert sl.a == 100

    assert sl.a == 1

    # 7. Восстановление при KeyboardInterrupt
    try:
        with temporary_attrs(s, timeout=99, debug=True):
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        pass

    assert s.timeout == 10
    assert s.debug is False
    assert 'debug' not in vars(s)

    # 8. Проверка отсутствия затенения атрибута класса
    with temporary_attrs(s, debug=True):
        assert s.debug is True

    Settings.debug = True
    assert s.debug is True

    Settings.debug = False
    assert s.debug is False

    # 9. Контекстный менеджер без изменений
    with temporary_attrs(s) as obj:
        assert obj is s

    # 10. Неинициализированный атрибут __slots__
    class EmptySlot:
        __slots__ = ('value',)

    empty = EmptySlot()

    with temporary_attrs(empty, value=10):
        assert empty.value == 10

    assert not hasattr(empty, 'value')

    print('Все проверки успешно пройдены!')

# try/finally необходим, поскольку первоначальное состояние
# объекта должно восстанавливаться даже при возникновении
# исключения внутри блока with или при установке атрибутов.
# Без finally восстановление могло бы не выполниться.