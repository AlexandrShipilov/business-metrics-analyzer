"""Очистка таблиц перед повторным наполнением (Задание 6, п. 5).

Запуск из корня проекта:
    python scripts/reset_db.py        # спросит подтверждение
    python scripts/reset_db.py --yes  # без вопросов

Схема и таблица alembic_version НЕ затрагиваются — удаляются только данные.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:  # src/database.py сам .env не читает — подгружаем здесь
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from sqlalchemy import text  # noqa: E402

from src.database import Base, engine  # noqa: E402
import src.models  # noqa: E402,F401  (регистрирует модели в Base.metadata)

engine.echo = False


def reset() -> None:
    tables = Base.metadata.sorted_tables  # родители раньше детей
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            names = ", ".join(f'"{t.name}"' for t in tables)
            # RESTART IDENTITY — чтобы id снова начинались с 1 (иначе данные не будут идентичны)
            conn.execute(text(f"TRUNCATE TABLE {names} RESTART IDENTITY CASCADE"))
        else:
            for table in reversed(tables):  # сначала дочерние таблицы
                conn.execute(table.delete())
            has_seq = conn.execute(text(
                "SELECT 1 FROM sqlite_master WHERE name = 'sqlite_sequence'"
            )).first()
            if has_seq:
                conn.execute(text("DELETE FROM sqlite_sequence"))
    print("Очищены таблицы:", ", ".join(t.name for t in reversed(tables)))


if __name__ == "__main__":
    if "--yes" not in sys.argv:
        if input(f"Удалить ВСЕ данные из {engine.url}? [y/N] ").strip().lower() != "y":
            sys.exit("Отменено.")
    reset()
