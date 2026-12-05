"""La demostración de la sustentación (scripts/demo.py) corre completa y sus comprobaciones pasan, sin GPU."""

import importlib.util

import pytest

from oraculo_ada import rutas


def cargar_demo():
    spec = importlib.util.spec_from_file_location("demo", rutas.RAIZ / "scripts" / "demo.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    return demo


@pytest.mark.parametrize("parametros", [[], ["--m", "3", "--k", "3", "--n", "20", "--B", "100"]])
def test_la_demostracion_corre_todas_sus_secciones(capsys, parametros):
    demo = cargar_demo()
    demo.main([s for s in demo.SECCIONES if s != "entrega"] + parametros)   # entrega ya la cubre test_entrega.py
    assert "todas las comprobaciones pasaron" in capsys.readouterr().out


def test_la_opcion_pytest_corre_las_pruebas_sin_secciones(monkeypatch, capsys):
    demo = cargar_demo()
    llamadas = []
    monkeypatch.setattr(demo.subprocess, "run", lambda cmd, **kw: llamadas.append(cmd) or type("R", (), {"returncode": 0})())
    demo.main(["--pytest"])
    assert len(llamadas) == 1 and llamadas[0][1:] == ["-m", "pytest", "-q"]
    assert "Pruebas del repositorio" in capsys.readouterr().out


def test_rechaza_parametros_invalidos_o_demasiado_grandes():
    demo = cargar_demo()
    for argv in (["--m", "1"], ["--k", "1"], ["--m", "9", "--k", "8"], ["seccion_que_no_existe"]):
        with pytest.raises(SystemExit):
            demo.main(argv)
