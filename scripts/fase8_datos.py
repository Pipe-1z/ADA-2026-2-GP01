"""Datos del benchmark y del catálogo para el informe final (capítulo 2). Sin GPU.

Solo usa la interfaz pública del curso (regla 12): ``ayudas.cargar_datos`` y ``ayudas.dividir`` para las
instancias, y ``CATALOGO``, ``TEMPERATURAS`` y ``espacio`` de ``oraculo.py`` para el catálogo.

Uso: python scripts/fase8_datos.py   →  resultados/fase8_datos.json
"""

from collections import Counter

from oraculo_ada import rutas
from oraculo_ada.registro import guardar_resultado


def familia(id_restriccion):
    return str(id_restriccion).split(":")[0]


def resumen(instancias):
    por_instancia = [len(x["ids"]) for x in instancias]
    ids = Counter(i for x in instancias for i in x["ids"])
    return {"instancias": len(instancias),
            "restricciones_promedio": sum(por_instancia) / len(instancias),
            "restricciones_min": min(por_instancia), "restricciones_max": max(por_instancia),
            "instancias_por_numero_de_restricciones": dict(sorted(Counter(por_instancia).items())),
            "tipos_de_restriccion": len(ids), "familias": len({familia(i) for i in ids}),
            "ids": sorted(ids)}


def calcular():
    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, dividir
    from oraculo import CATALOGO, TEMPERATURAS, espacio

    todas = cargar_datos(str(rutas.RAIZ / "datos_visibles.json"))
    busqueda, validacion = dividir(todas)
    ids_usados = {x["id"] for x in busqueda} | {x["id"] for x in validacion}
    descartadas = [x for x in todas if x["id"] not in ids_usados]
    juntas = busqueda + validacion
    ranuras = list(CATALOGO)
    k_p = [len(CATALOGO[r]) for r in ranuras]
    C = len(list(espacio()))
    C_temp = len(list(espacio(tuple(TEMPERATURAS))))
    producto = 1
    for k in k_p:
        producto *= k
    assert C == producto and C_temp == producto * len(TEMPERATURAS)
    return {"total": len(todas), "busqueda": resumen(busqueda), "validacion": resumen(validacion),
            "busqueda_y_validacion": resumen(juntas), "descartadas": resumen(descartadas),
            "tipos_solo_en_validacion": sorted(set(resumen(validacion)["ids"]) - set(resumen(busqueda)["ids"])),
            "catalogo": {"ranuras": ranuras, "m": len(ranuras), "k_p": k_p, "suma_k_p": sum(k_p),
                         "temperaturas": list(TEMPERATURAS), "num_temperaturas": len(TEMPERATURAS),
                         "espacio": C, "espacio_con_temperatura": C_temp,
                         "log2_espacio": C.bit_length() - 1 if C & (C - 1) == 0 else None}}


def main():
    datos = calcular()
    guardar_resultado("fase8_datos", descripcion="Informe, capítulo 2: tamaño del benchmark visible por partición "
                      "y del catálogo, con la interfaz pública de ayudas.py y oraculo.py",
                      parametros={"fuente": "datos_visibles.json vía ayudas.cargar_datos/dividir; CATALOGO, "
                                            "TEMPERATURAS y espacio de oraculo.py"},
                      semilla=None, datos=datos)
    for clave in ("busqueda", "validacion", "busqueda_y_validacion", "descartadas"):
        r = datos[clave]
        print(f"{clave:22s} {r['instancias']:4d} inst  {r['restricciones_promedio']:.2f} restr/inst  "
              f"{r['tipos_de_restriccion']} tipos  {r['familias']} familias")
    print("solo en validación:", datos["tipos_solo_en_validacion"])
    print({k: v for k, v in datos["catalogo"].items()})


if __name__ == "__main__":
    main()
