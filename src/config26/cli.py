"""Командная строка транслятора."""

import argparse
import sys
from pathlib import Path

from .compiler import ConfigError, compile_text


def main(argv=None):
    """Прочитать файл из --input и вывести результат в UTF-8."""
    parser = argparse.ArgumentParser(
        description="Преобразует конфигурацию варианта 26 в JSON."
    )
    parser.add_argument("-i", "--input", type=Path, required=True,
                        metavar="ФАЙЛ", help="путь к файлу в UTF-8")
    args = parser.parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        result = compile_text(source)
    except (ConfigError, OSError, UnicodeError) as error:
        message = f"{args.input}: {error}\n"
        sys.stderr.buffer.write(message.encode("utf-8"))
        return 1
    sys.stdout.buffer.write((result + "\n").encode("utf-8"))
    return 0
