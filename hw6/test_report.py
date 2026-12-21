import importlib
import sys
import tempfile
import tracemalloc
import unittest

from pathlib import Path
from unittest.mock import patch


module = importlib.import_module(
    sys.argv[1] if len(sys.argv) > 1 else 'report_fixed'
)


class TestReport(unittest.TestCase):

    def setUp(self):
        """Создаёт временный файл перед каждым тестом."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.path = Path(self.temp_dir.name) / 'orders.txt'

        self.path.write_text(
            'anna,100\n'
            'bob,50\n'
            '\n'
            'anna,700\n'
            'kate,300\n'
            'bob,30\n',
            encoding='utf-8'
        )

    def test_01_read_orders(self):
        """Проверка чтения из незакрытого файла."""
        orders = list(module.read_orders(self.path))

        self.assertEqual(orders, [
            ['anna', '100'],
            ['bob', '50'],
            ['anna', '700'],
            ['kate', '300'],
            ['bob', '30']
        ])

    def test_02_totals_by_user(self):
        """Проверка сумм для несмежных заказов пользователя."""
        orders = iter([
            ['anna', '100'],
            ['bob', '50'],
            ['anna', '700'],
            ['kate', '300'],
            ['bob', '30']
        ])

        result = module.totals_by_user(orders)

        self.assertEqual(result, {
            'anna': 800.0,
            'bob': 80.0,
            'kate': 300.0
        })

    def test_03_has_large_orders(self):
        """Проверка отсутствия крупных заказов."""
        orders = iter([
            ['anna', '100'],
            ['bob', '50']
        ])

        self.assertFalse(module.has_large_orders(orders))

    def test_04_last_orders_memory(self):
        """Проверка потребления памяти на большом файле."""
        big_path = Path(self.temp_dir.name) / 'orders_big.txt'

        with open(big_path, 'w', encoding='utf-8') as f:
            for _ in range(200_000):
                f.write('anna,100\n')

        tracemalloc.start()

        try:
            result = module.last_orders(big_path, 3)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()

        self.assertEqual(result, [
            'anna,100',
            'anna,100',
            'anna,100'
        ])

        self.assertLess(
            peak,
            1024 * 1024,
            f'Пиковое потребление памяти: {peak / 1024:.2f} КБ'
        )

    def test_05_last_orders_zero(self):
        """При n=0 должен возвращаться пустой список."""
        self.assertEqual(
            module.last_orders(self.path, 0),
            []
        )

    def test_06_build_report_generator(self):
        """Проверка повторного использования генератора."""
        orders = iter([
            ['anna', '100'],
            ['bob', '50']
        ])

        # Подменяем read_orders, чтобы ошибка закрытого файла
        # не мешала проверке исчерпания генератора.
        with patch.object(
            module,
            'read_orders',
            return_value=orders
        ):
            report = module.build_report(
                self.path,
                ['anna', 'bob'],
                [500, 10]
            )

        self.assertEqual(report['orders'], 2)

        self.assertEqual(report['totals'], {
            'anna': 100.0,
            'bob': 50.0
        })

    def test_07_vip_missing_limit(self):
        """Клиент без лимита исключается из проверки."""
        totals = {
            'anna': 800.0,
            'bob': 80.0,
            'kate': 300.0
        }

        result = module.vip_over_limit(
            totals,
            ['anna', 'bob', 'kate'],
            [500, 10]
        )

        self.assertEqual(result, ['anna', 'bob'])

    def test_08_full_report(self):
        """Интеграционная проверка полного отчёта."""
        report = module.build_report(
            self.path,
            ['anna', 'bob', 'kate'],
            [500, 10]
        )

        expected = {
            'orders': 5,
            'totals': {
                'anna': 800.0,
                'bob': 80.0,
                'kate': 300.0
            },
            'has_large': False,
            'vip_over_limit': ['anna', 'bob'],
            'last': [
                'anna,700',
                'kate,300',
                'bob,30'
            ]
        }

        self.assertEqual(report, expected)


if __name__ == '__main__':
    unittest.main(
        argv=[sys.argv[0]],
        verbosity=2
    )