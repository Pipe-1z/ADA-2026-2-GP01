"""Corre las variantes de la Fase 7 sin modelo, solo desde cache/cache_oraculo_fase7.json (respuestas de la T4).

Usa el código de la carpeta --repo (main para la grupal, la rama sustentacion-regla1 para la individual) y el
oráculo del curso sin modelo (oraculo_curso_desde_cache), solo por su interfaz pública. El costo de cada
evaluación se mide contra el caché: con B = 0, una evaluación que no esté en el caché no se hace.
"""
import argparse, os, subprocess, sys, tempfile, types
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("variante", choices=["estrategia", "coordenadas", "regla1", "coordenadas-regla1"])
ap.add_argument("--repo", required=True)
ap.add_argument("--cache", required=True)
a = ap.parse_args()
repo, cache = Path(a.repo).resolve(), Path(a.cache).resolve()
salida = Path(tempfile.mkdtemp(prefix="solo_cache_"))
os.environ["ORACULO_DIR_CACHE"] = str(cache.parent)
os.environ["ORACULO_DIR_RESULTADOS"] = str(salida)          # nada se escribe en el repositorio
sys.path.insert(0, str(repo / "src"))

import importlib.util
spec = importlib.util.spec_from_file_location("fase7", repo / "scripts" / "fase7.py")
f7 = importlib.util.module_from_spec(spec); spec.loader.exec_module(f7)
import oraculo_ada
from oraculo_ada.oraculos.real import OraculoReal, oraculo_curso_desde_cache
from oraculo_ada.algoritmos import ascenso_coordenadas, dos_ranuras_sh

NOMBRES = {"estrategia": "GRUPAL · eliminación sucesiva (dos ranuras + filtro Successive Halving), fase7.py estrategia",
           "coordenadas": "GRUPAL · búsqueda local por coordenadas (Algoritmo 3), fase7.py pendiente",
           "regla1": "INDIVIDUAL · eliminación sucesiva con Regla 1 (mejora de una ranura al final de SH)",
           "coordenadas-regla1": "INDIVIDUAL · búsqueda local con Regla 1"}
rama = subprocess.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
print("=" * 78)
print("Juan Felipe Henao")
print("Variante:", NOMBRES[a.variante])
print(f"Código: rama {rama}, commit {commit} ({Path(oraculo_ada.__file__).parent})")
print(f"Caché: {cache} (respuestas de la T4; sin modelo, sin GPU)")
print("=" * 78, flush=True)

memo = {}
class SoloCache(OraculoReal):
    """Costo de una evaluación = respuestas que faltan en el caché (no las genera: no hay modelo)."""
    def costo_evaluacion(self, config, instancias=None, semilla=1):
        instancias = self.instancias if instancias is None else instancias
        falta = 0
        for x in instancias:
            k = (self.clave(config), x["id"], semilla)
            if k not in memo:
                try:
                    self.oraculo.evaluar(self.oficial(config), [x], semilla=semilla); memo[k] = True
                except Exception as e:
                    if "cach" not in (type(e).__name__ + str(e)).lower():
                        raise
                    memo[k] = False
            if memo[k]:
                self._libro.setdefault(self._clave_libro(config, semilla), set()).add(str(x["id"]))
            falta += not memo[k]
        return falta
    def _guardar_libro(self):
        pass
    def _evaluar(self, config, instancias, semilla):
        self.costo_evaluacion(config, instancias, semilla)
        return super()._evaluar(config, instancias, semilla)

def oraculo(busqueda, validacion):
    o = SoloCache(oraculo_curso_desde_cache(cache, busqueda, validacion), busqueda, hardware="t4",
                  ruta_libro=salida / "libro.json")
    o.limite_consultas_nuevas = 0                            # 0 consultas nuevas
    return o

def tupla(c):
    return tuple(c[r] for r in ["rol", "estrategia", "formato", "estilo", "cierre"]) + (float(c["temperatura"]),)

busqueda, validacion = f7.datos()
if a.variante == "coordenadas-regla1":
    f7.oraculo_solo_cache = oraculo                          # el mismo paso de la rama, con este oráculo
    f7.paso_pendiente(types.SimpleNamespace(confirmar=True))
    import json
    d = json.loads((salida / "fase7_pendiente_regla1.json").read_text(encoding="utf-8"))["datos"]
    config, p, nuevas = d["mejor_config"], d["mejor_precision"], d["consultas_nuevas_sesion"]
    print("resultado guardado en", salida / "fase7_pendiente_regla1.json")
elif a.variante == "regla1":
    f7.oraculo_solo_cache = oraculo                          # el mismo paso de la rama, con este oráculo
    f7.paso_estrategia(types.SimpleNamespace(confirmar=True))
    import json
    d = json.loads((salida / "fase7_estrategia_regla1.json").read_text(encoding="utf-8"))["datos"]
    config, p, nuevas = d["mejor_config"], d["mejor_precision"], d["consultas_nuevas_sesion"]
    print("resultado guardado en", salida / "fase7_estrategia_regla1.json")
else:
    o = oraculo(busqueda, validacion)
    if a.variante == "estrategia":                           # mismos argumentos que paso_estrategia de main
        r = dos_ranuras_sh(o, n0=2, rondas=2, semilla_instancias=f7.SEMILLA_SH,
                           hipotesis=f7.HIPOTESIS_PRIMERA_ENTREGA, presupuesto=0)
        for h in r["historia"]:
            print(" ", h["etapa"], tupla(h.get("config") or h["ganador"]),
                  f"{100 * (h.get('precision') if 'precision' in h else h['precision_ganador']):.0f} %",
                  "" if "adoptado" not in h else f"(adoptado: {h['adoptado']})")
        config, p = r["mejor_config"], r["mejor_precision"]
    else:                                                    # mismos argumentos que paso_pendiente de main
        r = ascenso_coordenadas(o, hipotesis=f7.HIPOTESIS_PRIMERA_ENTREGA, presupuesto=0)
        print(f"  evaluaciones: {r.evaluaciones} · pasadas: {r.pasadas} · convergió: {r.convergio}")
        config, p = r.mejor_config, r.mejor_precision
    nuevas = o.consultas
print("=" * 78)
print("Juan Felipe Henao ·", NOMBRES[a.variante])
print(f"Configuración elegida: {tupla(config)}")
print(f"Precisión sobre las {len(busqueda)} instancias de búsqueda: {100 * p:.0f} %")
print(f"Consultas nuevas al modelo: {nuevas}")
print("=" * 78)
