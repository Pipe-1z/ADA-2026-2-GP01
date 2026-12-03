"""El informe se arma desde resultados/ sin claves desconocidas ni cifras escritas a mano (CLAUDE.md, regla 4)."""

import importlib.util
import sys

import pytest

from oraculo_ada import rutas

DIR = rutas.RAIZ / "scripts" / "informe"
sys.path.insert(0, str(DIR))
spec = importlib.util.spec_from_file_location("armar", DIR / "armar.py")
armar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(armar)


def test_todos_los_capitulos_se_arman_en_modo_estricto(tmp_path, monkeypatch):
    monkeypatch.setattr(armar, "GENERADO", tmp_path)
    armar.main(["--estricto"])                       # sale con error si hay una cifra suelta
    assert sorted(p.name for p in tmp_path.glob("*.md")) == sorted(p.name for p in armar.CAPITULOS.glob("*.md"))
    for p in tmp_path.glob("*.md"):
        assert "{{" not in p.read_text(encoding="utf-8")


def test_clave_desconocida_falla():
    with pytest.raises(KeyError):
        armar.llenar("{{no.existe}}", {}, {}, "x.md")


def test_numeracion_por_orden_de_aparicion():
    n = armar.numerar(["{{tabla:a}} {{ec:x}} {{tabla:b}}", "{{tabla:a}} {{tabla:c}} {{ec:y}}"])
    assert n == {"tabla:a": "1", "ec:x": "1", "tabla:b": "2", "tabla:c": "3", "ec:y": "2"}


def test_revisor_detecta_cifras_escritas_a_mano():
    sueltas = armar.cifras_sueltas("La precisión fue 17 % (Hoeffding, 1963), Sección 6.3, `fase7`.", set())
    assert [c for _, c, _ in sueltas] == ["17"]


def test_datos_del_capitulo_2_coinciden_con_el_catalogo_del_curso():
    """fase8_datos.json: 5 ranuras de 8 opciones, 32.768 configuraciones, 98.304 con 3 temperaturas."""
    from oraculo_ada.registro import cargar_resultado
    d = cargar_resultado("fase8_datos")["datos"]
    c = d["catalogo"]
    assert (c["m"], c["k_p"], c["espacio"], c["espacio_con_temperatura"]) == (5, [8] * 5, 32768, 98304)
    assert (d["busqueda"]["instancias"], d["validacion"]["instancias"], d["descartadas"]["instancias"]) == (100, 87, 263)
    assert d["total"] == 450
