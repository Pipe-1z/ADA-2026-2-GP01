"""Genera README.md desde docs/readme/README.plantilla.md con los valores de valores.py (CLAUDE.md, regla 4).

Usa el mismo reemplazo de claves y la misma revisión de cifras escritas a mano que ``armar.py``.

Uso: python scripts/informe/readme.py [--comprobar]
    --comprobar: no escribe; falla si README.md no coincide con lo que se generaría.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armar  # noqa: E402
from valores import valores  # noqa: E402

from oraculo_ada import rutas  # noqa: E402

PLANTILLA = rutas.RAIZ / "docs" / "readme" / "README.plantilla.md"
README = rutas.RAIZ / "README.md"


def generar():
    texto = PLANTILLA.read_text(encoding="utf-8")
    # los destinos de los enlaces (rutas y URL) no son cifras del texto
    sueltas = armar.cifras_sueltas(re.sub(r"\]\([^)]*\)", "] ", texto), {"0", "1", "2", "3"})
    if sueltas:
        raise SystemExit("cifras escritas a mano en la plantilla del README:\n" +
                         "\n".join(f"   línea {n}: «{c}»  ← {x}" for n, c, x in sueltas))
    return armar.llenar(texto, valores(), {}, PLANTILLA.name)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--comprobar", action="store_true")
    args = ap.parse_args(argv)
    nuevo = generar()
    if args.comprobar:
        if README.read_text(encoding="utf-8") != nuevo:
            raise SystemExit("README.md no está al día: python scripts/informe/readme.py")
        print("README.md al día")
        return
    README.write_text(nuevo, encoding="utf-8")
    print(f"escrito {README.relative_to(rutas.RAIZ)}")


if __name__ == "__main__":
    main()
