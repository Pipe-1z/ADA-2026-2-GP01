"""Arma los capítulos del informe final desde sus plantillas (CLAUDE.md, regla 4).

- Plantillas: ``docs/informe_final/capitulos/NN_nombre.md``, con marcadores:
  - ``{{clave}}``: un valor de ``valores.py`` (falla si la clave no existe);
  - ``{{tabla:id}}``, ``{{figura:id}}`` y ``{{ec:id}}``: número de tabla, figura o ecuación, asignado en
    orden de primera aparición a lo largo de todos los capítulos (APA: Tabla 1, Tabla 2, …).
- Salida: ``docs/informe_final/generado/NN_nombre.md`` (no se edita a mano).
- Revisión de números escritos a mano: lista las cifras de la plantilla que quedan fuera de los marcadores
  y que no están en la lista de constantes teóricas permitidas (por ejemplo 7/8 o t = 1). Con ``--estricto``
  falla si hay alguna.
- Revisión de referencias cruzadas: cada «Sección/Capítulo/Apéndice X», cada «Teorema/Lema/… X.Y» y cada
  marcador de tabla, figura o ecuación debe apuntar a algo que existe. Una sección de un capítulo escrito
  debe tener su título; un resultado numerado de un capítulo escrito debe estar definido (en negrita); una
  tabla, figura o ecuación debe tener su definición (``**Tabla {{tabla:id}}**``, ``**Figura {{figura:id}}**``,
  ``({{ec:id}})`` al final de la línea) una sola vez; una imagen debe existir. Las referencias a capítulos
  todavía no escritos que sí están en ``docs/informe_final/indice.md`` se listan como **pendientes**. Con
  ``--estricto`` falla si hay errores; con ``--final`` falla también si queda alguna pendiente (Fase 10),
  incluidos los datos marcados «[PENDIENTE: …]» en ``valores.py``.
  Las referencias dentro de citas con año (Feige, 1998, Teorema 5.3), de texto entre «» o de código no
  se revisan, porque apuntan a otros documentos.

El mismo armado sirve para el manual técnico (``--documento manual``): plantillas en
``docs/manual_tecnico/capitulos/`` y salida en ``docs/manual_tecnico/generado/``, con las mismas claves y revisiones.

Uso: python scripts/informe/armar.py [--documento informe|manual] [--estricto] [--final] [capítulo ...]
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from valores import valores  # noqa: E402

from oraculo_ada import rutas  # noqa: E402

CAPITULOS = rutas.RAIZ / "docs" / "informe_final" / "capitulos"
GENERADO = rutas.RAIZ / "docs" / "informe_final" / "generado"
BASE_IMAGENES = GENERADO        # las rutas de las imágenes se escriben relativas a los capítulos generados
MARCADOR = re.compile(r"\{\{\s*([^{}\s]+)\s*\}\}")
NUMERADOS = ("tabla", "figura", "ec")

# Cifras que pueden aparecer escritas en la plantilla porque no son resultados: años de las citas, números
# de capítulo y sección, y constantes de las definiciones y demostraciones.
PERMITIDO = re.compile(
    r"\(\s*[^()]*?\b(19|20)\d{2}[a-z]?\b[^()]*\)"      # citas APA con año, p. ej. (Håstad, 2001)
    r"|\b(19|20)\d{2}\b"                              # años sueltos en el texto de una cita narrativa
    r"|§\s*\d+(\.\d+)*"                               # referencias a secciones
    r"|\b(Secci[oó]n(es)?|Cap[ií]tulos?|Ap[eé]ndices?)\s+\d+(\.\d+)*(\s*(y|,)\s*\d+(\.\d+)*)*"  # referencias cruzadas
    r"|\b(Teorema|Proposici[oó]n|Lema|Corolario|Definici[oó]n)\s+\d+(\.\d+)*"  # resultados numerados
    r"|\bp\.\s*\d+"                                # páginas de una cita
    r"|\b(MAX-)?E?\d+-SAT\b"                       # nombres de problemas (3-SAT, MAX-E3-SAT)
    r"|\b(Algoritmos?|Fases?)\s+\d+[a-z]?(\s*(y|,)\s*\d+[a-z]?)*"  # nombres de algoritmos y fases del proyecto
    r"|!\[[^\]]*\]\([^)]*\)"                        # rutas de imágenes
    r"|\b[17]/8\b|1 − 1/e|\(1/2\)³"                # constantes de las cotas teóricas
    r"|\b8 · Σ|π²/3"                               # constantes del Teorema 1 de Auer et al. (2002)
    r"|[A-Za-zσ]_\{?\d+\}?"                          # subíndices (x_1, i_2, S_{c_1})
    r"|^\s*\d+\.\s"                                  # numeración de listas
    r"|«[^»]*»"                                       # texto citado literalmente
    r"|`[^`]*`"                                       # código y nombres de archivo
    r"|(?s:```.*?```)"                                # bloques de código (seudocódigo, comandos)
    r"|\b[A-Za-zÁÉÍÓÚáéíóúñ]+\d+\b"                   # subíndices pegados (k1, i2, O5)
    r"|^#+ .*$"                                       # títulos
    , re.MULTILINE)


INDICE = rutas.RAIZ / "docs" / "informe_final" / "indice.md"
MANUAL = rutas.RAIZ / "docs" / "manual_tecnico"
CITA_CON_ANO = re.compile(r"\(\s*[^()]*?\b(19|20)\d{2}[a-z]?\b[^()]*\)")
LITERAL = re.compile(r"«[^»]*»|`[^`]*`")
_NUM = r"(?:\d+(?:\.\d+)*|[A-Z]\b)"
REF_SECCION = re.compile(rf"\b(Secci[oó]n(?:es)?|Cap[ií]tulos?|Ap[eé]ndices?)\s+({_NUM}(?:\s*(?:,|y)\s*{_NUM})*)")
_RESULTADO = r"(Teorema|Proposici[oó]n|Lema|Corolario|Definici[oó]n)\s+(\d+\.\d+)\b"
REF_RESULTADO = re.compile(r"\b" + _RESULTADO)
DEF_RESULTADO = re.compile(r"\*\*" + _RESULTADO)
DEF_TABLA_FIGURA = re.compile(r"\*\*(Tabla|Figura) \{\{(tabla|figura):([^{}\s]+)\}\}\*\*")
DEF_EC = re.compile(r"\(\{\{ec:([^{}\s]+)\}\}\)\s*$", re.MULTILINE)
IMAGEN = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")


def _resultado(nombre, numero):
    return f"{nombre.replace('ó', 'o').lower()} {numero}"


def destinos(textos, indice):
    """Secciones existentes (títulos de los capítulos) y planeadas (índice)."""
    existentes, planeadas = set(), set()
    for texto in textos:
        existentes |= set(re.findall(r"^#\s+(\d+)\.\s", texto, re.MULTILINE))
        existentes |= set(re.findall(r"^##\s+(\d+\.\d+)\s", texto, re.MULTILINE))
        existentes |= set(re.findall(r"^#\s+Ap[eé]ndice\s+([A-Z])\b", texto, re.MULTILINE))
    planeadas |= set(re.findall(r"^##\s+(\d+)\.\s", indice, re.MULTILINE))
    planeadas |= set(re.findall(r"^\s*-\s+\*\*(\d+\.\d+)\s", indice, re.MULTILINE))
    planeadas |= set(re.findall(r"^\s*-\s+\*\*([A-Z])\.\*\*", indice, re.MULTILINE))
    return existentes, planeadas


def revisar_referencias(textos, indice, base):
    """Devuelve (errores, pendientes): listas de (archivo, referencia, motivo).

    ``textos``: {nombre: plantilla}; ``indice``: texto del índice; ``base``: carpeta desde la que se
    resuelven las rutas de las imágenes (la de los capítulos generados)."""
    existentes, planeadas = destinos(textos.values(), indice)
    capitulos = {x for x in existentes if "." not in x and x.isdigit()}
    definidos, numerados = {}, {}
    for nombre, texto in textos.items():
        for m in DEF_RESULTADO.finditer(texto):
            definidos.setdefault(_resultado(*m.groups()), []).append(nombre)
        for tipo_largo, tipo, clave in DEF_TABLA_FIGURA.findall(texto):
            numerados.setdefault(f"{tipo}:{clave}", []).append(nombre)
        for clave in DEF_EC.findall(texto):
            numerados.setdefault(f"ec:{clave}", []).append(nombre)
    errores, pendientes = [], []
    for clave, donde in sorted(list(definidos.items()) + list(numerados.items())):
        if len(donde) > 1:
            errores.append((", ".join(donde), clave, "definido más de una vez"))
    for nombre, texto in textos.items():
        limpio = LITERAL.sub(" ", CITA_CON_ANO.sub(" ", texto))
        for m in REF_SECCION.finditer(limpio):
            if limpio[m.end():].startswith(" del informe"):
                continue                       # el manual remite al informe: no es una sección propia
            for x in re.findall(_NUM, m.group(2)):
                if x.isalpha() and not m.group(1).startswith("Ap"):
                    break                      # «Sección 4.1, Q = …»: la letra ya no es parte de la referencia
                capitulo = x.split(".")[0]
                ref = f"{m.group(1)} {x}"
                if x in existentes:
                    continue
                if capitulo in capitulos and not capitulo.isalpha():
                    errores.append((nombre, ref, "el capítulo está escrito y no tiene esa sección"))
                elif x in planeadas:
                    pendientes.append((nombre, ref, "planeada en el índice, todavía sin escribir"))
                else:
                    errores.append((nombre, ref, "no existe ni en los capítulos ni en el índice"))
        for m in REF_RESULTADO.finditer(limpio):
            if limpio[m.end():].startswith(" del informe"):
                continue
            clave = _resultado(*m.groups())
            if clave in definidos:
                continue
            if m.group(2).split(".")[0] in capitulos:
                errores.append((nombre, f"{m.group(1)} {m.group(2)}", "no está definido en su capítulo"))
            else:
                pendientes.append((nombre, f"{m.group(1)} {m.group(2)}", "su capítulo todavía no está escrito"))
        for clave in MARCADOR.findall(texto):
            if clave.split(":")[0] in NUMERADOS and clave not in numerados:
                errores.append((nombre, clave, "se usa pero no tiene definición"))
        for ruta in IMAGEN.findall(texto):
            if not (base / ruta).exists():
                errores.append((nombre, ruta, "la imagen no existe"))
    return sorted(set(errores)), sorted(set(pendientes))


ANO = r"(?:19|20)\d{2}[a-z]?"
CITA_PARENTETICA = re.compile(r"\(([^()]*?\b" + ANO + r"\b[^()]*)\)")
CITA_NARRATIVA = re.compile(r"([A-ZÅ][\w\-]+)(?: et al\.| y [A-Z][\w\-]+| Team| Institute for AI)? \((" + ANO + r")\b")
ENTRADA = re.compile(r"^([A-ZÅ][\w\-]+)[^\n]*?\((" + ANO + r")\)\.", re.MULTILINE)


def revisar_citas(textos):
    """Cada cita (autor, año) del texto tiene entrada en la lista de referencias, y cada entrada se cita.

    Devuelve (citas_sin_entrada, entradas_sin_cita). Las comunicaciones personales no van en la lista (APA 7)."""
    citas, lista = set(), set()
    for texto in textos:
        m = REFERENCIAS.search(texto)
        cuerpo, refs = (texto[:m.start()], texto[m.end():]) if m else (texto, "")
        lista |= {(a, y) for a, y in ENTRADA.findall(refs)}
        cuerpo = re.sub(r"`[^`]*`", " ", cuerpo)
        for grupo in CITA_PARENTETICA.findall(cuerpo):
            for parte in grupo.split(";"):
                if "comunicación personal" in parte:
                    continue
                m2 = re.match(r"\s*([A-ZÅ][\w\-]+)[^;]*?,\s*(" + ANO + r")\b", parte)
                if m2:
                    citas.add(m2.groups())
        citas |= set(CITA_NARRATIVA.findall(cuerpo))
    return sorted(citas - lista), sorted(lista - citas)


def numerar(plantillas):
    contador = {t: 0 for t in NUMERADOS}
    numeros = {}
    for texto in plantillas:
        for clave in MARCADOR.findall(texto):
            tipo = clave.split(":")[0]
            if tipo in NUMERADOS and clave not in numeros:
                contador[tipo] += 1
                numeros[clave] = str(contador[tipo])
    return numeros


def llenar(texto, tabla, numeros, archivo):
    def reemplazo(m):
        clave = m.group(1)
        if clave in numeros:
            return numeros[clave]
        if clave not in tabla:
            raise KeyError(f"{archivo}: clave desconocida {{{{{clave}}}}}")
        return tabla[clave]
    return MARCADOR.sub(reemplazo, texto)


REFERENCIAS = re.compile(r"^#\s+Referencias\s*$", re.MULTILINE)


def cifras_sueltas(texto, permitidas):
    m = REFERENCIAS.search(texto)
    if m:                      # años, volúmenes y páginas de la lista de referencias no son resultados
        texto = texto[:m.start()]
    sin = MARCADOR.sub(" ", texto)
    sin = PERMITIDO.sub(" ", sin)
    hallazgos = []
    for i, linea in enumerate(sin.splitlines(), 1):
        for m in re.finditer(r"\d+(?:[.,]\d+)*", linea):
            if m.group(0) not in permitidas:
                hallazgos.append((i, m.group(0), linea.strip()[:100]))
    return hallazgos


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("capitulos", nargs="*")
    p.add_argument("--estricto", action="store_true")
    p.add_argument("--final", action="store_true", help="también falla si quedan referencias pendientes")
    p.add_argument("--documento", choices=["informe", "manual"], default="informe")
    args = p.parse_args(argv)
    if args.documento == "manual":
        capitulos, generado_dir, indice_ruta = MANUAL / "capitulos", MANUAL / "generado", MANUAL / "indice.md"
        base_imagenes = MANUAL / "generado"
    else:
        capitulos, generado_dir, indice_ruta = CAPITULOS, GENERADO, INDICE
        base_imagenes = BASE_IMAGENES
    archivos = sorted(capitulos.glob("*.md"))
    textos = {a: a.read_text(encoding="utf-8") for a in archivos}
    numeros = numerar(textos.values())
    tabla = valores()
    # Constantes de la teoría que pueden escribirse (definiciones, demostraciones, notación).
    ruta = capitulos / "constantes_permitidas.txt"
    lineas = ruta.read_text(encoding="utf-8").splitlines() if ruta.exists() else []
    permitidas = {x for linea in lineas for x in linea.split("#")[0].split()}
    generado_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    datos_pendientes = []
    for a in archivos:
        if args.capitulos and not any(c in a.name for c in args.capitulos):
            continue
        generado = llenar(textos[a], tabla, numeros, a.name)
        (generado_dir / a.name).write_text(generado, encoding="utf-8")
        datos_pendientes += [(a.name, m.group(0), "dato pendiente en valores.py")
                             for m in re.finditer(r"\[PENDIENTE:[^\]]*\]", generado)]
        sueltas = cifras_sueltas(textos[a], permitidas)
        total += len(sueltas)
        print(f"{a.name}: generado; cifras fuera de marcadores no permitidas: {len(sueltas)}")
        for linea, cifra, contexto in sueltas:
            print(f"   línea {linea}: «{cifra}»  ← {contexto}")
    indice = indice_ruta.read_text(encoding="utf-8") if indice_ruta.exists() else ""
    errores, pendientes = revisar_referencias({a.name: textos[a] for a in archivos}, indice, base_imagenes)
    pendientes = sorted(set(pendientes) | set(datos_pendientes))
    sin_entrada, sin_cita = revisar_citas(textos.values())
    if any(REFERENCIAS.search(x) for x in textos.values()):
        errores += [("citas", f"{a} ({y})", "citado sin entrada en las referencias") for a, y in sin_entrada]
        errores += [("referencias", f"{a} ({y})", "en las referencias pero no se cita") for a, y in sin_cita]
    print(f"referencias cruzadas: {len(errores)} errores, {len(pendientes)} pendientes")
    for archivo, ref, motivo in errores:
        print(f"   ERROR {archivo}: «{ref}» ← {motivo}")
    for archivo, ref, motivo in pendientes:
        print(f"   pendiente {archivo}: «{ref}» ← {motivo}")
    if (args.estricto or args.final) and (total or errores):
        sys.exit(1)
    if args.final and pendientes:
        sys.exit(1)


if __name__ == "__main__":
    main()
