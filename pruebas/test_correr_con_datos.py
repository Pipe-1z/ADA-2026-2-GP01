"""Pruebas de scripts/correr_con_datos.py con los archivos de ejemplo (sin GPU).

El modo ``instancias`` usa el modelo real; aquí se prueba con un oráculo falso que tiene la misma interfaz pública
(``evaluar(config, instancias, semilla)`` con ``precision`` y ``trazas``), para comprobar la carga del archivo, que
se evalúan ``entrega.json`` y las tres entregas por pieza y que se escriben los logs y el resumen.
"""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("correr_con_datos", RAIZ / "scripts" / "correr_con_datos.py")
ccd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ccd)

EJEMPLO = RAIZ / "datos_ejemplo" / "instancias_ejemplo.json"
TABLA = RAIZ / "resultados" / "fase7_tabla_subespacio.json"


def _resumen(carpeta):
    return json.loads((carpeta / "resumen.json").read_text(encoding="utf-8"))


def test_modo_tabla(tmp_path):
    carpeta = ccd.main(["tabla", str(TABLA), "--B", "700", "--salida", str(tmp_path)])
    r = _resumen(carpeta)
    assert set(r["piezas"]) == {"sh_temperatura", "coordenadas", "recocido", "uniforme", "ucb1"}
    optimo = r["referencia_exacta"]["precision"]
    for p in r["piezas"].values():                       # ninguna heurística supera al óptimo exacto
        assert p["precision"] is None or p["precision"] <= optimo + 1e-12
    assert r["piezas"]["sh_temperatura"]["consultas_rondas"] == r["piezas"]["sh_temperatura"]["formula"]
    for nombre in ("backtracking", "sh_temperatura", "coordenadas", "recocido", "uniforme", "ucb1"):
        texto = (carpeta / f"{nombre}.log").read_text(encoding="utf-8")
        assert "# semilla: 1" in texto and "# versiones: python" in texto and "# fecha: " in texto


def test_modo_sintetico_y_carpetas_distintas(tmp_path):
    args = ["sintetico", "--modelo", "disyuntivo", "--m", "4", "--k", "3", "--n", "30", "--semilla", "2",
            "--B", "400", "--salida", str(tmp_path)]
    c1, c2 = ccd.main(args), ccd.main(args)
    assert c1 != c2                                       # dos corridas seguidas no se pisan
    r1, r2 = _resumen(c1), _resumen(c2)
    assert r1["piezas"] == {k: {**v, "segundos": r1["piezas"][k]["segundos"]} for k, v in r2["piezas"].items()}


class OraculoFalso:
    def __init__(self):
        self.llamadas = []

    def evaluar(self, config, instancias, semilla=1):
        self.llamadas.append((config, len(instancias), semilla))
        trazas = [{"id": x["id"], "violo": None if j % 2 else f"familia{j % 3}:regla"} for j, x in enumerate(instancias)]
        return SimpleNamespace(precision=sum(t["violo"] is None for t in trazas) / len(trazas), trazas=trazas)


def test_modo_instancias_con_oraculo_falso(tmp_path):
    falso = OraculoFalso()

    def fabricar():
        indice = {}
        for nombre, c in ccd.entregas_a_evaluar().items():
            clave = tuple(c[r] for r in ccd.RANURAS) + (float(c["temperatura"]),)
            indice[clave] = dict(c)
        return falso, indice

    carpeta = ccd.main(["instancias", str(EJEMPLO), "--salida", str(tmp_path)], fabricar_oraculo=fabricar)
    r = _resumen(carpeta)
    n = len(json.loads(EJEMPLO.read_text(encoding="utf-8")))
    assert r["instancias"] == n
    assert "entrega.json" in r["evaluaciones"] and len(r["evaluaciones"]) == 4
    assert all(llamada[1] == n for llamada in falso.llamadas)
    assert len(list(carpeta.glob("modelo_*.log"))) == 4


def test_ejemplo_tiene_el_formato_del_curso():
    d = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    visibles = {x["id"]: x for x in json.loads((RAIZ / "datos_visibles.json").read_text(encoding="utf-8"))}
    assert d and all(x == visibles[x["id"]] for x in d)   # copia literal de instancias públicas


def test_constante_ucb1_desde_la_linea_de_comandos(tmp_path):
    carpeta = ccd.main(["tabla", str(TABLA), "--B", "700", "--c-ucb1", "0.5", "--salida", str(tmp_path)])
    assert _resumen(carpeta)["c_ucb1"] == 0.5
    assert "# c: 0.5" in (carpeta / "ucb1.log").read_text(encoding="utf-8")


def test_controles_rechazan_otra_c_en_las_entregas():
    import pytest
    spec_c = importlib.util.spec_from_file_location("controles_g1", RAIZ / "scripts" / "controles_g1.py")
    cg = importlib.util.module_from_spec(spec_c)
    spec_c.loader.exec_module(cg)
    with pytest.raises(SystemExit, match="entregas usan el plan"):
        cg.main(["entregas", "--c-ucb1", "1"])
    assert cg.C_UCB1_PLAN == 2
