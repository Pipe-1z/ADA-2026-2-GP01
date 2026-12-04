"""La demostración de la sustentación (scripts/demo.py) corre completa y sus comprobaciones pasan, sin GPU."""

import importlib.util

from oraculo_ada import rutas


def test_la_demostracion_corre_todas_sus_secciones(capsys):
    spec = importlib.util.spec_from_file_location("demo", rutas.RAIZ / "scripts" / "demo.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    demo.main([s for s in demo.SECCIONES if s != "entrega"])   # entrega ya la cubre test_entrega.py
    assert "todas las comprobaciones pasaron" in capsys.readouterr().out
