"""Los documentos, el README y las figuras rotulan la variante exigente del sintético como «Conjuntivo exigente».

La variante interna ``sin_limpias`` (fijada en los planes y resultados ya guardados) se muestra como «Conjuntivo
exigente» (``ROTULOS`` en ``src/oraculo_ada/experimentos/casos.py``). La prueba revisa los archivos de texto
rastreados de ``docs/`` (sin ``docs/referencia/``, que son documentos del curso) y ``README.md``, y todos los textos
de las figuras generadas, interceptando ``savefig`` para no escribir nada.
"""

import re
import runpy
import subprocess
import sys

import pytest

from oraculo_ada import rutas

PATRON = re.compile("lim" + "pia", re.I)          # partida para que este archivo no la contenga
SCRIPTS_FIGURAS = [("fase5_figuras.py", []), ("fase6_figuras.py", []),
                   ("fase7_variantes_sinteticas.py", ["--figuras"]), ("fase8_figura_tiempo.py", [])]


def _rastreados():
    salida = subprocess.run(["git", "ls-files", "docs", "README.md"], cwd=rutas.RAIZ, capture_output=True,
                            text=True, check=True).stdout.split("\n")
    return [p for p in salida if p and not p.startswith("docs/referencia/")
            and p.rsplit(".", 1)[-1] in {"md", "txt", "html", "json", "csv"}]


def test_ni_los_documentos_ni_el_readme_dicen_limpia():
    archivos = _rastreados()
    assert archivos
    encontrados = [f"{p}:{i}" for p in archivos
                   for i, linea in enumerate((rutas.RAIZ / p).read_text(encoding="utf-8").splitlines(), 1)
                   if PATRON.search(linea)]
    assert not encontrados, encontrados


def test_ninguna_figura_dice_limpia(monkeypatch, tmp_path):
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    from matplotlib.text import Text

    textos = []

    def guardar(fig, *args, **kwargs):              # no escribe la figura: solo recoge sus textos
        textos.extend(t.get_text() for t in fig.findobj(Text))

    monkeypatch.setattr(Figure, "savefig", guardar)
    monkeypatch.setenv("ORACULO_DIR_FIGURAS", str(tmp_path))
    monkeypatch.syspath_prepend(str(rutas.RAIZ / "scripts"))
    for nombre, argumentos in SCRIPTS_FIGURAS:
        monkeypatch.setattr(sys, "argv", [nombre] + argumentos)
        runpy.run_path(str(rutas.RAIZ / "scripts" / nombre), run_name="__main__")
    assert any("Conjuntivo exigente" in t for t in textos)
    malos = [t for t in textos if PATRON.search(t)]
    assert not malos, malos
