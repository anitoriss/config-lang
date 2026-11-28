"""Правила учебного языка и диагностика ошибок."""

import json
import unittest
from decimal import Decimal

from config26.compiler import ConfigError, compile_text


class LanguageTests(unittest.TestCase):
    """Проверки синтаксиса, вложенности и подстановки констант."""

    def decode(self, source):
        """Прочитать результат независимым стандартным декодером."""
        return json.loads(compile_text(source), parse_float=Decimal)

    def test_signed_and_precise_decimals(self):
        for literal in ["+00012.50", "-0.0", "0.123456789012345678901"]:
            with self.subTest(literal=literal):
                self.assertEqual(self.decode(literal), Decimal(literal))

    def test_root_string_and_metacharacters(self):
        for value in ["", 'Ключ "A" /*B*/', "путь\\файл\nновая строка"]:
            with self.subTest(value=value):
                self.assertEqual(self.decode(f"q({value})"), value)

    def test_dictionary_keys(self):
        result = self.decode("{_ = q(), A_b2 = 0.5, _short = {}}")
        self.assertEqual(result, {"_": "", "A_b2": Decimal("0.5"),
                                  "_short": {}})

    def test_nested_dictionaries_and_trailing_comma(self):
        result = self.decode("{One = {Two = {Three = q(да),},},}")
        self.assertEqual(result, {"One": {"Two": {"Three": "да"}}})

    def test_comments_between_tokens_and_at_eof(self):
        source = '/*до*/ { A /*\n*/ = " пояснение\n 1.0 } " конец'
        self.assertEqual(self.decode(source), {"A": Decimal("1.0")})

    def test_each_constant_type_and_alias(self):
        source = """
            set _n = -1.25
            set Name = q(Зал)
            set Item = {N = .[_n]., Label = .[Name].}
            set Alias = .[Item].
            {First = .[Alias]., Second = .[Item].}
        """
        item = {"N": Decimal("-1.25"), "Label": "Зал"}
        self.assertEqual(self.decode(source), {"First": item, "Second": item})

    def test_reference_as_root(self):
        self.assertEqual(self.decode("set A = q(итог) .[A]."), "итог")

    def test_declarations_are_local_to_each_document(self):
        self.decode("set A = 1.0 .[A].")
        with self.assertRaisesRegex(ConfigError, "неизвестная константа A"):
            self.decode(".[A].")

    def test_reject_invalid_numbers(self):
        for literal in ["1", ".5", "2.", "1e3", "1.0e3", "--2.0", "+"]:
            with self.subTest(literal=literal), self.assertRaises(ConfigError):
                self.decode(literal)

    def test_reject_invalid_names(self):
        for name in ["name", "4X", "Имя", "A-B"]:
            with self.subTest(name=name), self.assertRaises(ConfigError):
                self.decode("{" + name + " = 0.0}")

    def test_reject_malformed_structures(self):
        sources = [
            "{A = 1.0 B = 2.0}", "{A: 1.0}", "{,}", "{A = 1.0,,}",
            "q(открыто", "/*нет конца", ".[A]", "[A].", "{A = }",
            "setA = 2.0 .[A].", "set A = 1.0", "{} {}", "", '" текст',
        ]
        for source in sources:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                self.decode(source)

    def test_reject_forward_and_self_references(self):
        for source in ["set A = .[B]. set B = 1.0 .[A].", "set A = .[A]. {}"]:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                self.decode(source)

    def test_duplicate_key_location(self):
        with self.assertRaisesRegex(ConfigError, "2:2: повтор ключа A"):
            self.decode("{A = 1.0,\n A = 2.0}")

    def test_duplicate_constant_location(self):
        with self.assertRaisesRegex(ConfigError, "2:5: повторное объявление"):
            self.decode("set A = 1.0\nset A = 2.0 {}")

    def test_unknown_reference_in_nested_value(self):
        with self.assertRaisesRegex(ConfigError, "2:10: неизвестная константа"):
            self.decode("{A = {\n  B = .[ X ].}}")

    def test_syntax_error_location(self):
        with self.assertRaisesRegex(ConfigError, "2:6: неожиданный символ"):
            self.decode("{\n A = @}")

    def test_eof_after_newline(self):
        with self.assertRaisesRegex(ConfigError, "2:1: неожиданный конец"):
            self.decode("{A = 1.0\n")
