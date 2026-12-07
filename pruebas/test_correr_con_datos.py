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
    """Como el del curso: ``trazas`` trae solo los fallos, con el texto generado."""

    def __init__(self):
        self.llamadas = []

    def evaluar(self, config, instancias, semilla=1):
        self.llamadas.append((config, len(instancias), semilla))
        trazas = [{"id": x["id"], "violo": f"familia{j % 3}:regla", "salida": f"texto de la instancia {x['id']}\nfin"}
                  for j, x in enumerate(instancias) if j % 2 == 0]
        return SimpleNamespace(precision=1 - len(trazas) / len(instancias), trazas=trazas)


def test_modo_instancias_con_oraculo_falso(tmp_path):
    falso = OraculoFalso()
    instancias = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    # caché con el formato del curso: modelo|configuración|id|semilla → [aprobada, violo, salida]
    cache = {f"M|h1|{x['id']}|1": [j % 2 == 1, None if j % 2 else f"familia{j % 3}:regla",
                                   f"texto de la instancia {x['id']}\nfin"] for j, x in enumerate(instancias)}
    cache.update({f"M|otra|{x['id']}|1": [True, None, "de otra configuración"] for x in instancias})
    ruta_cache = tmp_path / "cache.json"
    ruta_cache.write_text(json.dumps(cache), encoding="utf-8")

    def fabricar():
        indice = {}
        for nombre, c in ccd.entregas_a_evaluar().items():
            clave = tuple(c[r] for r in ccd.RANURAS) + (float(c["temperatura"]),)
            indice[clave] = dict(c)
        return falso, indice, ruta_cache

    carpeta = ccd.main(["instancias", str(EJEMPLO), "--salida", str(tmp_path)], fabricar_oraculo=fabricar)
    r = _resumen(carpeta)
    n = len(instancias)
    assert r["instancias"] == n
    assert "entrega.json" in r["evaluaciones"] and len(r["evaluaciones"]) == 4
    assert all(llamada[1] == n for llamada in falso.llamadas)
    assert len(list(carpeta.glob("modelo_*.log"))) == 4
    filas = r["evaluaciones"]["entrega.json"]["por_instancia"]
    assert [f["aprobada"] for f in filas] == [j % 2 == 1 for j in range(n)]
    # el texto de los fallos viene de la traza y el de los aciertos del caché, de la misma configuración
    assert all(f["texto_150"] == f"texto de la instancia {f['id']} fin" for f in filas)
    log = (carpeta / "modelo_entrega.log").read_text(encoding="utf-8")
    assert f"{instancias[1]['id']} → acierta | \"texto de la instancia" in log
    assert "de otra configuración" not in log


def test_modo_instancias_sin_cache_no_inventa_texto(tmp_path):
    def fabricar():
        indice = {tuple(c[r] for r in ccd.RANURAS) + (float(c["temperatura"]),): dict(c)
                  for c in ccd.entregas_a_evaluar().values()}
        return OraculoFalso(), indice
    carpeta = ccd.main(["instancias", str(EJEMPLO), "--salida", str(tmp_path)], fabricar_oraculo=fabricar)
    filas = _resumen(carpeta)["evaluaciones"]["entrega.json"]["por_instancia"]
    assert all((f["texto_150"] is None) == f["aprobada"] for f in filas)
    assert "(no disponible" in (carpeta / "modelo_entrega.log").read_text(encoding="utf-8")


def test_ejemplo_esperado_y_prueba_t4_conservada():
    """El archivo de la prueba en la T4 se conserva con otro nombre y el nuevo ejemplo trae su precisión esperada."""
    from oraculo_ada.registro import cargar_resultado
    v = cargar_resultado("verificacion_modo_instancias")["datos"]
    prueba = json.loads((RAIZ / "datos_ejemplo" / "instancias_prueba_t4_2026-12-07.json").read_text(encoding="utf-8"))
    assert [x["id"] for x in prueba] == v["prueba_t4"]["instancias"]
    assert v["prueba_t4"]["coinciden_todas"] and v["prueba_t4"]["aciertos_cache"] == v["prueba_t4"]["aciertos_t4"] == 0
    nuevo = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    assert [x["id"] for x in nuevo] == v["ejemplo"]["instancias"]
    assert not {x["id"] for x in nuevo} & {x["id"] for x in prueba}
    esperada = v["ejemplo"]["precision_esperada"]["entrega.json"]["precision"]
    assert 0 < esperada < 1                                # acierta en al menos una y no en todas
    assert esperada == v["ejemplo"]["precision_esperada"]["entregas/entrega_sh_temperatura.json"]["precision"]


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
