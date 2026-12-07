"""Verificación sin GPU del modo `instancias` de correr_con_datos.py contra el caché de la T4 (Fase 7).

1. La prueba con el modelo real del 7-dic (Colab T4, commit f4304a9, ``logs/prueba_t4_instancias_2026-12-07/``)
   evaluó ``entrega.json`` y las tres entregas por pieza sobre cuatro instancias de validación (315, 321, 324 y
   325) y todas acertaron 0 de 4. Este script lee las mismas instancias en ``cache/cache_oraculo_fase7.json``
   (respuestas de la T4 guardadas por la Fase 7, cuando la validación de la configuración entregada se midió con
   las 87 instancias) y compara instancia por instancia el veredicto y la restricción violada. El caché se lee con
   el ``Oraculo`` del curso sin modelo (``oraculo_curso_desde_cache``): solo por su interfaz pública ``evaluar``,
   y una respuesta que no esté en el caché hace fallar el script en vez de generarla (regla 12).
2. Elige el nuevo ``datos_ejemplo/instancias_ejemplo.json`` con una regla fija, escrita antes de mirar el
   resultado: en orden de id, las dos primeras instancias de validación en que ``entrega.json`` acierta según el
   caché y las dos primeras en que falla, sin repetir las de la prueba anterior. Deja escrita la precisión
   esperada de cada entrega (``resultados/verificacion_modo_instancias.json`` y ``datos_ejemplo/README.md``); las
   configuraciones que no están en el caché para esas instancias se marcan «sin dato».

La precisión esperada es la del caché, generado en lotes con las 87 instancias de validación. Con solo cuatro
instancias los lotes cambian, y en fp16 eso puede cambiar alguna respuesta (manual técnico, errores conocidos):
la esperada no es una garantía.

Uso: ``python scripts/verificar_modo_instancias.py`` (necesita cache/cache_oraculo_fase7.json, copia de Drive).
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from oraculo_ada import rutas  # noqa: E402
from oraculo_ada.registro import guardar_resultado  # noqa: E402

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]
CACHE = "cache_oraculo_fase7.json"
PRUEBA_T4 = rutas.RAIZ / "logs" / "prueba_t4_instancias_2026-12-07"
ARCHIVO_PRUEBA_T4 = rutas.RAIZ / "datos_ejemplo" / "instancias_prueba_t4_2026-12-07.json"
ARCHIVO_EJEMPLO = rutas.RAIZ / "datos_ejemplo" / "instancias_ejemplo.json"


def traza_del_log(ruta):
    """id → restricción violada, de las líneas «  315 → copy:copying_multiple» del log de la T4."""
    return {m.group(1): m.group(2) for m in re.finditer(r"^\s+(\d+) → (\S+)", ruta.read_text(encoding="utf-8"), re.M)}


def main():
    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, dividir
    from oraculo import TEMPERATURAS, espacio
    from oraculo_ada.oraculos.real import oraculo_curso_desde_cache

    busqueda, validacion = dividir(cargar_datos(str(rutas.RAIZ / "datos_visibles.json")))
    ruta_cache = rutas.dir_cache() / CACHE
    if not ruta_cache.exists():
        raise SystemExit(f"falta {ruta_cache} (copia del caché de la Fase 7 en Drive)")
    curso = oraculo_curso_desde_cache(ruta_cache, busqueda, validacion)
    indice = {tuple(c[r] for r in RANURAS) + (float(c.get("temperatura", 0.0)),): c for c in espacio(TEMPERATURAS)}

    entregas = {"entrega.json": json.loads((rutas.RAIZ / "entrega.json").read_text(encoding="utf-8"))["config"]}
    for p in sorted((rutas.RAIZ / "entregas").glob("entrega_*.json")):
        entregas[f"entregas/{p.name}"] = json.loads(p.read_text(encoding="utf-8"))["config"]

    def oficial(c):
        return indice[tuple(c[r] for r in RANURAS) + (float(c["temperatura"]),)]

    def veredictos(c, instancias):
        """id → (aprobada, violo, salida) desde el caché, o None si alguna respuesta no está."""
        try:
            r = curso.evaluar(oficial(c), instancias, semilla=1)
        except Exception as e:                               # ConsultaFueraDeCache del oráculo sin modelo
            if "cach" not in type(e).__name__.lower() and "cach" not in str(e).lower():
                raise
            return None
        # ``trazas`` trae solo los fallos (README del curso): una instancia sin traza acertó.
        fallos = {str(t["id"]): t for t in r.trazas}
        return {str(x["id"]): (str(x["id"]) not in fallos, fallos.get(str(x["id"]), {}).get("violo"),
                               fallos.get(str(x["id"]), {}).get("salida", "")) for x in instancias}

    # 1. Las cuatro instancias de la prueba en la T4
    prueba = json.loads(ARCHIVO_PRUEBA_T4.read_text(encoding="utf-8"))
    resumen_t4 = json.loads((PRUEBA_T4 / "resumen.json").read_text(encoding="utf-8"))
    assert resumen_t4["archivo"] == "datos_ejemplo/instancias_ejemplo.json" and resumen_t4["instancias"] == len(prueba)
    t4 = traza_del_log(PRUEBA_T4 / "modelo_entrega.log")
    assert set(t4) == {str(x["id"]) for x in prueba}, "el archivo conservado no es el de la prueba"
    cache = veredictos(entregas["entrega.json"], prueba)
    if cache is None:
        raise SystemExit("las instancias de la prueba no están en el caché para entrega.json")
    filas = [{"id": i, "violo_t4": t4[i], "aprobada_cache": cache[i][0], "violo_cache": cache[i][1],
              "coincide": (not cache[i][0]) and cache[i][1] == t4[i], "salida_cache_150": cache[i][2][:150]}
             for i in sorted(t4, key=int)]
    otras = {}
    for nombre, c in entregas.items():
        if nombre == "entrega.json":
            continue
        v = veredictos(c, prueba)
        otras[nombre] = None if v is None else sum(a for a, _, _ in v.values()) / len(v)
    verif = {"instancias": [int(f["id"]) for f in filas], "config": entregas["entrega.json"],
             "aciertos_t4": resumen_t4["evaluaciones"]["entrega.json"]["precision"] * len(prueba),
             "aciertos_cache": sum(f["aprobada_cache"] for f in filas),
             "coinciden_todas": all(f["coincide"] for f in filas), "filas": filas,
             "otras_entregas_precision_en_cache": otras}

    # 2. Nuevo archivo de ejemplo: dos aciertos y dos fallos de entrega.json según el caché (regla fija)
    previas = {str(x["id"]) for x in prueba}
    candidatas = sorted((x for x in validacion if str(x["id"]) not in previas), key=lambda x: int(x["id"]))
    todo = veredictos(entregas["entrega.json"], candidatas)
    if todo is None:
        raise SystemExit("la validación de entrega.json no está completa en el caché")
    aciertan = [x for x in candidatas if todo[str(x["id"])][0]][:2]
    fallan = [x for x in candidatas if not todo[str(x["id"])][0]][:2]
    nuevas = sorted(aciertan + fallan, key=lambda x: int(x["id"]))
    visibles = {x["id"]: x for x in json.loads((rutas.RAIZ / "datos_visibles.json").read_text(encoding="utf-8"))}
    nuevas = [visibles[x["id"]] for x in nuevas]               # copia literal del formato de datos_visibles.json
    ARCHIVO_EJEMPLO.write_text(json.dumps(nuevas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    esperada = {}
    for nombre, c in entregas.items():
        v = veredictos(c, nuevas)
        esperada[nombre] = None if v is None else {
            "precision": sum(a for a, _, _ in v.values()) / len(v),
            "por_instancia": {i: {"aprobada": a, "violo": viol} for i, (a, viol, _) in sorted(v.items(), key=lambda x: int(x[0]))}}
    ejemplo = {"archivo": "datos_ejemplo/instancias_ejemplo.json", "instancias": [x["id"] for x in nuevas],
               "regla": "en orden de id, las dos primeras instancias de validación en que entrega.json acierta "
                        "según el caché y las dos primeras en que falla, sin las de la prueba del 7-dic",
               "precision_esperada": esperada}

    guardar_resultado("verificacion_modo_instancias",
                      descripcion="Modo instancias: prueba en la T4 (7-dic) frente al caché de la Fase 7, y precisión "
                                  "esperada del nuevo archivo de ejemplo",
                      parametros={"cache": f"cache/{CACHE}", "prueba_t4": "logs/prueba_t4_instancias_2026-12-07/",
                                  "semilla_evaluar": 1},
                      semilla=1, datos={"prueba_t4": verif, "ejemplo": ejemplo})
    escribir_readme(verif, ejemplo)
    print(f"prueba T4: {verif['aciertos_t4']:.0f}/4 en la T4 y {verif['aciertos_cache']}/4 en el caché; "
          f"misma restricción violada en las cuatro: {verif['coinciden_todas']}")
    for f in filas:
        print(f"  {f['id']}: T4 {f['violo_t4']} | caché {f['violo_cache']}")
    print("nuevo ejemplo:", ejemplo["instancias"])
    for nombre, e in esperada.items():
        print(f"  {nombre}: " + ("sin dato en el caché" if e is None else f"precisión esperada {100 * e['precision']:.0f} %"))


def escribir_readme(verif, ejemplo):
    def pct(x):
        return "sin dato en el caché" if x is None else f"{100 * x:.0f} %".replace(".", ",")
    lineas = [
        "# Archivos de ejemplo para `scripts/correr_con_datos.py`",
        "",
        "Generado por `python scripts/verificar_modo_instancias.py`; no se edita a mano. Fuente: "
        "`resultados/verificacion_modo_instancias.json`.",
        "",
        "Los dos archivos tienen el formato de `datos_visibles.json` (copia literal de instancias de validación).",
        "",
        f"## `instancias_ejemplo.json` (ids {', '.join(str(i) for i in ejemplo['instancias'])})",
        "",
        f"Regla de elección: {ejemplo['regla']}. Precisión esperada según las respuestas de la T4 guardadas en el "
        "caché de la Fase 7 (no se ha corrido con la GPU):",
        "",
        "| Entrega | Precisión esperada |",
        "|---|---|",
    ]
    lineas += [f"| `{n}` | {pct(None if e is None else e['precision'])} |" for n, e in ejemplo["precision_esperada"].items()]
    lineas += [
        "",
        "Las respuestas del caché se generaron en lotes con las 87 instancias de validación; con cuatro instancias "
        "los lotes cambian y en fp16 alguna respuesta podría cambiar, así que es lo esperado, no una garantía.",
        "",
        f"## `instancias_prueba_t4_2026-12-07.json` (ids {', '.join(str(i) for i in verif['instancias'])})",
        "",
        "Es el archivo con que se hizo la prueba del modo `instancias` en la T4 el 7-dic (entonces se llamaba "
        "`instancias_ejemplo.json`; logs en `logs/prueba_t4_instancias_2026-12-07/`). Las cuatro entregas "
        f"acertaron {verif['aciertos_t4']:.0f} de 4. En el caché, `entrega.json` también acierta "
        f"{verif['aciertos_cache']} de 4, y la restricción violada coincide en "
        f"{sum(f['coincide'] for f in verif['filas'])} de las 4 instancias:",
        "",
        "| Id | Restricción violada en la T4 (7-dic) | En el caché de la Fase 7 |",
        "|---|---|---|",
    ]
    lineas += [f"| {f['id']} | `{f['violo_t4']}` | `{f['violo_cache']}` |" for f in verif["filas"]]
    (rutas.RAIZ / "datos_ejemplo" / "README.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
