class ConfigError(Exception):
    """Базовое исключение конфигурации."""
    pass


class ConfigNotFoundError(ConfigError, FileNotFoundError):
    def __init__(self, path):
        self.path = path
        super().__init__(f'Файл конфигурации {path!r} не найден')


class ConfigSyntaxError(ConfigError):
    def __init__(self, lineno, line):
        self.lineno = lineno
        self.line = line

        super().__init__(
            f'Ошибка синтаксиса в строке {lineno}: {line!r}'
        )


class MissingKeyError(ConfigError):
    def __init__(self, key):
        self.key = key

        super().__init__(
            f'Отсутствует обязательный ключ {key!r}'
        )


class InvalidValueError(ConfigError, ValueError):
    def __init__(self, key, value, expected):
        self.key = key
        self.value = value
        self.expected = expected

        super().__init__(
            f'Некорректное значение {value!r} для ключа {key!r}. '
            f'Ожидаемый тип: {expected.__name__}'
        )


def _convert_value(key, value, expected):
    try:
        if expected is bool:
            normalized = value.lower()

            if normalized in ('true', 'yes', '1'):
                return True

            if normalized in ('false', 'no', '0'):
                return False

            raise ValueError(
                f'Недопустимое логическое значение: {value!r}'
            )

        return expected(value)

    except (ValueError, TypeError) as e:
        raise InvalidValueError(key, value, expected) from e


def load_config(path, schema, strict=True):
    raw_config = {}
    result = {}
    errors = []

    try:
        file = open(path, 'r', encoding='utf-8')
    except FileNotFoundError as e:
        raise ConfigNotFoundError(path) from e

    with file:
        for lineno, line in enumerate(file, start=1):
            line = line.strip()

            if not line or line.startswith('#'):
                continue

            if '=' not in line:
                error = ConfigSyntaxError(lineno, line)

                if strict:
                    raise error

                errors.append(error)
                continue

            key, value = line.split('=', 1)

            key = key.strip()
            value = value.strip()

            if not key:
                error = ConfigSyntaxError(lineno, line)

                if strict:
                    raise error

                errors.append(error)
                continue

            if key in schema:
                raw_config[key] = value

    for key, expected in schema.items():
        if key not in raw_config:
            error = MissingKeyError(key)

            if strict:
                raise error

            errors.append(error)
            continue

        try:
            result[key] = _convert_value(
                key, raw_config[key], expected
            )
        except InvalidValueError as e:
            if strict:
                raise

            errors.append(e)

    # Дополнительное задание 2*
    if errors:
        raise ExceptionGroup(
            'Ошибки загрузки конфигурации',
            errors
        )

    return result

if __name__ == '__main__':
    SCHEMA = {
        'host': str,
        'port': int,
        'debug': bool,
        'timeout': float
    }

    # 1. Корректный конфигурационный файл
    with open('good.cfg', 'w', encoding='utf-8') as f:
        f.write(
            '# сервер\n'
            'host = localhost\n'
            'port = 8080\n'
            '\n'
            'debug = yes\n'
            'timeout = 2.5\n'
            'extra = ignored\n'
        )

    assert load_config('good.cfg', SCHEMA) == {
        'host': 'localhost',
        'port': 8080,
        'debug': True,
        'timeout': 2.5
    }

    # 2. Отсутствующий файл
    try:
        load_config('nope.cfg', SCHEMA)
        assert False
    except ConfigNotFoundError as e:
        assert isinstance(e, FileNotFoundError)
        assert isinstance(e, ConfigError)
        assert isinstance(e.__cause__, FileNotFoundError)
        assert 'nope.cfg' in str(e)

    # 3. Ошибка синтаксиса
    with open('bad.cfg', 'w', encoding='utf-8') as f:
        f.write(
            'host = localhost\n'
            'port = eighty\n'
            'это не строка конфига\n'
            'debug = maybe\n'
        )

    try:
        load_config('bad.cfg', SCHEMA)
        assert False
    except ConfigSyntaxError as e:
        assert (e.lineno, e.line) == (
            3, 'это не строка конфига'
        )

    # 4. Некорректное значение
    with open('bad2.cfg', 'w', encoding='utf-8') as f:
        f.write(
            'host = localhost\n'
            'port = eighty\n'
            'debug = no\n'
        )

    try:
        load_config('bad2.cfg', SCHEMA)
        assert False
    except InvalidValueError as e:
        assert (e.key, e.value, e.expected) == (
            'port', 'eighty', int
        )
        assert isinstance(e.__cause__, ValueError)
        assert isinstance(e, ValueError)
        assert isinstance(e, ConfigError)

    # 5. Отсутствующий обязательный ключ
    with open('bad3.cfg', 'w', encoding='utf-8') as f:
        f.write(
            'host = localhost\n'
            'port = 80\n'
            'debug = no\n'
        )

    try:
        load_config('bad3.cfg', SCHEMA)
        assert False
    except MissingKeyError as e:
        assert e.key == 'timeout'

    # 6. Дополнительное задание 2*
    caught = []

    try:
        load_config('bad.cfg', SCHEMA, strict=False)
    except* ConfigSyntaxError as eg:
        caught.append(
            ('syntax', [e.lineno for e in eg.exceptions])
        )
    except* InvalidValueError as eg:
        caught.append(
            ('value', sorted(e.key for e in eg.exceptions))
        )
    except* MissingKeyError as eg:
        caught.append(
            ('missing', [e.key for e in eg.exceptions])
        )

    assert sorted(caught) == [
        ('missing', ['timeout']),
        ('syntax', [3]),
        ('value', ['debug', 'port'])
    ]

    # Дополнительные собственные проверки

    # 7. Все допустимые логические значения
    for value in ('true', 'TRUE', 'Yes', '1'):
        assert _convert_value('debug', value, bool) is True

    for value in ('false', 'FALSE', 'No', '0'):
        assert _convert_value('debug', value, bool) is False

    # 8. Недопустимое логическое значение
    try:
        _convert_value('debug', 'maybe', bool)
        assert False
    except InvalidValueError as e:
        assert e.key == 'debug'
        assert e.value == 'maybe'
        assert e.expected is bool
        assert isinstance(e.__cause__, ValueError)

    # 9. Пустой ключ
    with open('empty_key.cfg', 'w', encoding='utf-8') as f:
        f.write('  = value  \n')

    try:
        load_config('empty_key.cfg', SCHEMA)
        assert False
    except ConfigSyntaxError as e:
        assert e.lineno == 1
        assert e.line == '= value'

    # 10. Символ "=" внутри значения
    with open('equals.cfg', 'w', encoding='utf-8') as f:
        f.write('host = server=name\n')

    assert load_config('equals.cfg', {'host': str}) == {
        'host': 'server=name'
    }

    # 11. Корректный файл в нестрогом режиме
    assert load_config('good.cfg', SCHEMA, strict=False) == {
        'host': 'localhost',
        'port': 8080,
        'debug': True,
        'timeout': 2.5
    }

    # 12. Проверка формирования сообщения OSError
    assert str(OSError(2, 'File not found')) == (
        '[Errno 2] File not found'
    )

    assert str(ConfigNotFoundError('nope.cfg')) == (
        "Файл конфигурации 'nope.cfg' не найден"
    )

    print('Все проверки успешно пройдены!')
    
# ConfigNotFoundError использует from e, поскольку исходная
# ошибка ОС содержит полезную диагностическую информацию.
# from None скрыл бы эту информацию в traceback.
#
# OSError при передаче нескольких аргументов может формировать
# сообщение вида "[Errno 2] No such file or directory".
# Чтобы получить понятное сообщение, передаем родительскому
# конструктору одну готовую строку с путем к файлу.