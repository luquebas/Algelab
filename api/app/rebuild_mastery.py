"""Recalcula a tabela ``mastery`` a partir de ``attempts``.

Uso: ``uv run python -m app.rebuild_mastery``

``mastery`` é derivado: rode depois de mudar um parâmetro do domínio
(``app/recommendation/params.py``) para os valores gravados seguirem a fórmula nova.
"""

import asyncio
import sys

from app.db import get_engine, get_sessionmaker
from app.recommendation.mastery import rebuild_all


async def _main() -> int:
    try:
        async with get_sessionmaker()() as session:
            return await rebuild_all(session)
    finally:
        await get_engine().dispose()


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("uso: python -m app.rebuild_mastery", file=sys.stderr)
        return 2
    n = asyncio.run(_main())
    print(f"Domínio recalculado em {n} pares (usuário, conceito).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
