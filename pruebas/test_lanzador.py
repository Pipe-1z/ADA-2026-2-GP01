"""El lanzador de la Fase 7 en un entorno de CPU, sin nvidia-smi: ejecuta de verdad la celda 2 y los
comandos sin GPU del notebook, con las rutas de Colab cambiadas por carpetas temporales."""

import json
import os
import subprocess
import sys
from types import ModuleType

import pytest

from oraculo_ada import rutas

NOTEBOOK = rutas.RAIZ / "notebooks" / "lanzador_fase7.ipynb"


def celdas():
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


@pytest.fixture
def entorno_cpu(tmp_path, monkeypatch):
    colab = ModuleType("google.colab")
    colab.drive = ModuleType("drive")
    colab.drive.mount = lambda *a, **k: None
    monkeypatch.setitem(sys.modules, "google", ModuleType("google"))
    monkeypatch.setitem(sys.modules, "google.colab", colab)       # sin userdata: HF_TOKEN no configurado
    monkeypatch.setitem(os.environ, "PATH", str(tmp_path))        # sin nvidia-smi
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "-1")
    monkeypatch.setenv("PYTHONUTF8", "1")
    for v in ("ORACULO_DIR_CACHE", "ORACULO_DIR_RESULTADOS", "ORACULO_OPEN_INSTRUCT", "PYTORCH_ALLOC_CONF",
              "PYTORCH_CUDA_ALLOC_CONF"):
        monkeypatch.setenv(v, "")
    monkeypatch.chdir(rutas.RAIZ)
    return tmp_path


def correr_celda_2(carpeta):
    fuente = next(c for c in celdas() if "drive.mount" in c)
    fuente = (fuente.replace("/content/drive/MyDrive", carpeta.as_posix())
              .replace("/content/ADA-2026-2-GP01", rutas.RAIZ.as_posix())
              .replace("/content/open-instruct", str(rutas.ruta_open_instruct() or "").replace("\\", "/")))
    ordenes = [x[1:] for x in fuente.splitlines() if x.startswith("!")]
    exec("\n".join(x for x in fuente.splitlines() if not x.startswith("!")), {})
    return ordenes


def ejecutar(orden):
    return subprocess.run([sys.executable, *orden.split()[1:]], cwd=rutas.RAIZ, capture_output=True, text=True,
                          encoding="utf-8")


def test_celda_2_en_cpu_sin_nvidia_smi(entorno_cpu, capsys):
    ordenes = correr_celda_2(entorno_cpu)
    salida = capsys.readouterr().out
    assert "AVISO: sin T4" in salida and "HF_TOKEN: no configurado" in salida
    assert ordenes == ["python scripts/fase7.py estado"]
    r = ejecutar(ordenes[0])
    assert r.returncode == 0 and "subespacio  pendiente" in r.stdout, r.stderr


def test_pasos_sin_gpu_del_lanzador_en_cpu(entorno_cpu):
    correr_celda_2(entorno_cpu)
    todas = [linea[1:] for c in celdas() for linea in c.splitlines() if linea.startswith("!python scripts/fase7.py")]
    for paso in ("verificar", "subespacio --solo-cache", "exportar"):
        assert f"python scripts/fase7.py {paso}" in todas
    sin_cache = ejecutar("python scripts/fase7.py subespacio --solo-cache")
    if "ModuleNotFoundError" in sin_cache.stderr:
        pytest.skip("faltan los verificadores o las dependencias del curso en este entorno")
    assert sin_cache.returncode != 0 and "no se generó nada" in sin_cache.stderr       # falla limpio
    confirmar = ejecutar("python scripts/fase7.py tiempo --confirmar")                 # un paso con GPU se niega
    assert confirmar.returncode != 0
    assert not (entorno_cpu / "proyecto_oraculo/fase7_a4cd966/resultados/fase7_subespacio.json").exists()
