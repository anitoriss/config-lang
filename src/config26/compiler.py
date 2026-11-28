"""Разбор документа, вычисление констант и сериализация результата."""

import json
from decimal import Decimal
from importlib.resources import files

from lark import Lark, Transformer_NonRecursive, UnexpectedInput, v_args
from lark.exceptions import UnexpectedToken, VisitError


class ConfigError(ValueError):
    """Ошибка входного языка с позицией в исходном тексте."""


def _at(token, message):
    """Привязать смысловую ошибку к имени в исходном файле."""
    return ConfigError(f"{token.line}:{token.column}: {message}")


@v_args(inline=True)
class _Evaluator(Transformer_NonRecursive):
    """Преобразует узлы дерева в готовые фрагменты JSON."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def number(self, token):
        """Сохранить точное десятичное значение."""
        return str(Decimal(token))

    def string(self, token):
        """Снять ограничители q( и )."""
        value = token.removeprefix("q(").removesuffix(")")
        return json.dumps(value, ensure_ascii=False)

    def pair(self, name, value):
        """Сохранить позицию ключа для проверки дубликатов."""
        return name, value

    def dictionary(self, *pairs):
        """Собрать словарь с уникальными ключами."""
        result = {}
        for name, value in pairs:
            if name in result:
                raise _at(name, f"повтор ключа {name}")
            result[str(name)] = value
        fields = (
            f"{json.dumps(key)}: {item}" for key, item in result.items()
        )
        return "{" + ", ".join(fields) + "}"

    def declaration(self, name, value):
        """Записать значение константы в таблицу документа."""
        if name in self.constants:
            raise _at(name, f"повторное объявление константы {name}")
        self.constants[name] = value

    def reference(self, name):
        """Подставить ранее объявленную константу."""
        if name not in self.constants:
            raise _at(name, f"неизвестная константа {name}")
        return self.constants[name]

    def start(self, *items):
        """Вернуть итоговое значение, следующее за объявлениями."""
        return items[-1]


_GRAMMAR = files(__package__).joinpath("grammar.lark").read_text("utf-8")
_PARSER = Lark(_GRAMMAR, parser="lalr", maybe_placeholders=False)


def _syntax_error(source, error):
    """Указать место неожиданного символа или конца файла."""
    if isinstance(error, UnexpectedToken) and error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rpartition("\n")[2]) + 1
        return ConfigError(f"{line}:{column}: неожиданный конец файла")
    character = source[error.pos_in_stream:error.pos_in_stream + 1]
    return ConfigError(
        f"{error.line}:{error.column}: неожиданный символ {character!r}"
    )


def compile_text(source: str) -> str:
    """Преобразовать один документ в JSON или вызвать ConfigError."""
    try:
        tree = _PARSER.parse(source)
        return _Evaluator().transform(tree)
    except UnexpectedInput as error:
        raise _syntax_error(source, error) from None
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from None
        raise
