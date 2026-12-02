"""entrega.json coherente con resultados/ (ejecuta pruebas/verificar_entrega.py)."""

import subprocess
import sys

from oraculo_ada import rutas


def test_verificar_entrega_pasa():
    r = subprocess.run([sys.executable, str(rutas.RAIZ / "pruebas" / "verificar_entrega.py")], capture_output=True,
                       text=True, encoding="utf-8", env={"PYTHONUTF8": "1", "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK" in r.stdout
