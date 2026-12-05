"""Arma el informe final en HTML con formato APA 7 (trabajo de estudiante) y lo imprime a PDF con Chromium.

Es el mismo procedimiento de la primera entrega: HTML exportado a PDF con un navegador basado en Chromium
(Edge o Chrome, sin encabezados ni pies del navegador). Entrada: los capítulos ya generados por
``armar.py`` en ``docs/informe_final/generado/``; este script no calcula ni escribe ningún número.

Formato APA 7 de trabajo de estudiante: portada con título, autor, institución, curso, docente y fecha;
Times New Roman de 12 puntos a doble espacio; márgenes de una pulgada; número de página arriba a la
derecha; resumen en su propia página; títulos de nivel 1 centrados en negrita, de nivel 2 a la izquierda
en negrita y de nivel 3 en negrita cursiva; tablas con el número en negrita y el título en cursiva, sin
líneas verticales; referencias con sangría francesa, antes de los apéndices, y cada apéndice en una página.

El manual técnico usa el mismo formato (``--documento manual``): capítulos en ``docs/manual_tecnico/generado/``,
salida en ``docs/Manual_tecnico.pdf``.

Uso: python scripts/informe/pdf.py [--documento informe|manual] [--sin-pdf]
"""

import argparse
import datetime
import re
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).resolve().parent))
from oraculo_ada import rutas  # noqa: E402

GENERADO = rutas.RAIZ / "docs" / "informe_final" / "generado"
HTML = GENERADO / "Informe_tecnico_final_APA.html"      # junto a los .md, para que las rutas de las figuras sirvan
PDF = rutas.RAIZ / "docs" / "Informe_tecnico_final_APA.pdf"

PORTADA = {
    "titulo": "Proyecto Oráculo: Algoritmos Exactos y Heurísticos para la Búsqueda de Configuraciones "
              "de Prompt bajo Presupuesto Limitado",
    "autor": "Juan Felipe Henao",
    "institucion": "Universidad de Caldas",
    "curso": "Análisis y Diseño de Algoritmos (ADAG1)",
    "docente": "Luz Enith Guerrero Mendieta",
}
TITULO_MANUAL = ("Manual Técnico del Proyecto Oráculo: Algoritmos Exactos y Heurísticos para la Búsqueda de "
                 "Configuraciones de Prompt bajo Presupuesto Limitado")
GENERADO_MANUAL = rutas.RAIZ / "docs" / "manual_tecnico" / "generado"
DOCUMENTOS = {
    "informe": {"generado": GENERADO, "html": HTML, "pdf": PDF, "titulo": PORTADA["titulo"]},
    "manual": {"generado": GENERADO_MANUAL, "html": GENERADO_MANUAL / "Manual_tecnico.html",
               "pdf": rutas.RAIZ / "docs" / "Manual_tecnico.pdf", "titulo": TITULO_MANUAL},
}
FECHA_PORTADA = "2026-12-07"     # fecha de la entrega final, fijada por el autor el 4-dic-2026
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

CSS = """
@page { size: Letter; margin: 1in;
        @top-right { content: counter(page); font-family: "Times New Roman", Times, serif; font-size: 12pt; } }
body { font-family: "Times New Roman", Times, serif; font-size: 12pt; line-height: 2; color: #000; }
p { margin: 0; text-indent: 0.5in; text-align: left; }
h1, h2, h3 { font-size: 12pt; margin: 0; line-height: 2; break-after: avoid; }
h1 { text-align: center; font-weight: bold; }
h2 { text-align: left; font-weight: bold; }
h3 { text-align: left; font-weight: bold; font-style: italic; }
.salto { break-before: page; }
ul, ol { margin: 0; padding-left: 0.5in; }
li { margin: 0; }
li p { text-indent: 0; }
sub, sup { font-size: 75%; line-height: 0; }
code { font-family: Consolas, "Courier New", monospace; font-size: 10pt; }
pre { margin: 0.1in 0 0.15in 0; line-height: 1.25; white-space: pre-wrap; break-inside: avoid; }
pre code { font-size: 8pt; }
table { border-collapse: collapse; margin: 0.15in 0 0.1in 0; font-size: 10pt; line-height: 1.3;
        break-inside: auto; width: 100%; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th, td { padding: 3pt 5pt; vertical-align: top; text-align: left; }
thead th { border-top: 1px solid #000; border-bottom: 1px solid #000; }
tbody tr:last-child td { border-bottom: 1px solid #000; }
p.rotulo { text-indent: 0; font-weight: bold; margin-top: 0.15in; break-after: avoid; }
p.titulo-tabla { text-indent: 0; break-after: avoid; }
p.nota { text-indent: 0; line-height: 1.5; margin-bottom: 0.15in; }
p.figura { text-indent: 0; text-align: center; break-inside: avoid; }
p.figura img { max-width: 100%; max-height: 6.2in; }
.bloque-figura { break-inside: avoid; }
.portada { text-align: center; padding-top: 2.2in; }
.portada p { text-indent: 0; text-align: center; }
.portada .titulo { font-weight: bold; margin-bottom: 0.33in; }
.resumen p { text-indent: 0; }
.resumen p.clave { text-indent: 0.5in; }
.referencias p { text-indent: -0.5in; padding-left: 0.5in; }
"""


def fecha_es(d):
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def capitulos(generado=None):
    """Orden APA: resumen, cuerpo, referencias y, al final, los apéndices."""
    todos = sorted((generado or GENERADO).glob("[0-9][0-9]_*.md"))
    refs = [p for p in todos if "referencias" in p.name]
    apend = [p for p in todos if "apendices" in p.name]
    cuerpo = [p for p in todos if p not in refs + apend]
    return cuerpo + refs + apend


# Base: una letra (también con tilde o barra combinadas, como x̄ o Â), un dígito, un paréntesis, una llave
# ({0, 1}^v) o una prima.
# Índice: letras latinas o griegas, dígitos, primas y asteriscos (x_1, P_σ, k_p, x̄_j, 2^R).
SIMPLE = re.compile(r"(?<=[\w)\]}|′*∗̂̄])([_^])(\([^()]*\)|[A-Za-z0-9α-ωΑ-Ω′∗*]+)")
LLAVES = re.compile(r"([_^])\{([^{}]*)\}")
# Lo que Markdown no debe tocar al escapar los guiones bajos: bloques e incrustaciones de código, destinos de
# enlaces e imágenes y comentarios.
PROTEGIDO = re.compile(r"(```.*?```|`[^`\n]*`|\]\([^)]*\)|<!--.*?-->)", re.S)


def escapar_guiones(texto):
    """Escapa los «_» de la notación (Q′_peor, Σ_{d=0}) para que Markdown no los tome como cursiva.

    Las plantillas no usan «_» para la cursiva (usan «*»), así que todo «_» fuera del código es notación."""
    partes = PROTEGIDO.split(texto)
    return "".join(x if i % 2 else x.replace("_", "\\_") for i, x in enumerate(partes))


def indices(html):
    """Notación del texto (x_1, S_{c_1}, k^m, 2^{R−r}) → subíndices y superíndices de HTML.

    Solo en el texto: no toca las etiquetas, sus atributos (rutas de imágenes) ni el código."""
    partes = re.split(r"(<code>.*?</code>|<[^>]+>)", html, flags=re.S)
    for i, x in enumerate(partes):
        if i % 2 or not x:
            continue
        x = SIMPLE.sub(lambda m: f"<{'sub' if m.group(1) == '_' else 'sup'}>{m.group(2)}</{'sub' if m.group(1) == '_' else 'sup'}>", x)
        anterior = None
        while anterior != x:
            anterior = x
            x = LLAVES.sub(lambda m: f"<{'sub' if m.group(1) == '_' else 'sup'}>{m.group(2)}</{'sub' if m.group(1) == '_' else 'sup'}>", x)
        partes[i] = x
    return "".join(partes)


def a_html(texto):
    html = indices(markdown.markdown(escapar_guiones(texto), extensions=["tables", "sane_lists", "fenced_code"], output_format="html5"))
    # Títulos de tablas y figuras (APA): «Tabla N» en negrita en su línea y el título en cursiva debajo,
    # sin sangría. En el Markdown pueden venir en el mismo párrafo o en dos.
    html = re.sub(r"<p><strong>((?:Tabla|Figura) \d+)</strong>\s*(?:</p>\s*<p>)?<em>((?:(?!</p>).)*)</em></p>",
                  r'<p class="rotulo">\1</p>' + "\n" + r'<p class="titulo-tabla"><em>\2</em></p>', html, flags=re.S)
    html = re.sub(r"<p><em>Nota\.</em>", '<p class="nota"><em>Nota.</em>', html)
    html = re.sub(r"<p>(<img [^>]+>)</p>", r'<p class="figura">\1</p>', html)
    # Una figura no se separa de su número y su título.
    html = re.sub(r'(<p class="rotulo">Figura \d+</p>\s*<p class="titulo-tabla">.*?</p>\s*<p class="figura">.*?</p>)',
                  r'<div class="bloque-figura">\1</div>', html, flags=re.S)
    return html


def armar_html(fecha, documento="informe"):
    doc = DOCUMENTOS[documento]
    partes = [f"""<div class="portada">
<p class="titulo">{doc['titulo']}</p>
<p>{PORTADA['autor']}</p><p>{PORTADA['institucion']}</p><p>{PORTADA['curso']}</p>
<p>{PORTADA['docente']}</p><p>{fecha_es(fecha)}</p></div>"""]
    for p in capitulos(doc["generado"]):
        html = a_html(p.read_text(encoding="utf-8"))
        if "resumen" in p.name:
            html = html.replace("<p><em>Palabras clave:</em>", '<p class="clave"><em>Palabras clave:</em>')
            partes.append(f'<section class="resumen salto">{html}</section>')
        elif "referencias" in p.name:
            partes.append(f'<section class="referencias salto">{html}</section>')
        elif "apendices" in p.name:
            # cada apéndice empieza en una página nueva
            html = re.sub(r"<h1>", '<h1 class="salto">', html)
            partes.append(f"<section>{html}</section>")
        elif p.name.startswith("01_"):
            partes.append(f'<section class="salto">{html}</section>')
        else:
            partes.append(f"<section>{html}</section>")
    return (f'<!DOCTYPE html>\n<html lang="es"><head><meta charset="utf-8"><title>{doc["titulo"]}</title>'
            f"<style>{CSS}</style></head><body>\n" + "\n".join(partes) + "\n</body></html>\n")


def navegador():
    for c in (shutil.which("msedge"), shutil.which("chrome"), shutil.which("chromium"),
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if c and Path(c).exists():
            return c
    raise SystemExit("no se encontró Edge ni Chrome para imprimir el PDF")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-pdf", action="store_true")
    ap.add_argument("--documento", choices=list(DOCUMENTOS), default="informe")
    ap.add_argument("--fecha", default=FECHA_PORTADA, help="fecha de la portada, AAAA-MM-DD")
    args = ap.parse_args(argv)
    fecha = datetime.date.fromisoformat(args.fecha)
    doc = DOCUMENTOS[args.documento]
    html_ruta, pdf_ruta = doc["html"], doc["pdf"]
    html_ruta.write_text(armar_html(fecha, args.documento), encoding="utf-8")
    print(f"HTML: {html_ruta.relative_to(rutas.RAIZ)}")
    if args.sin_pdf:
        return
    # Un perfil temporal: si el navegador ya está abierto con el perfil del usuario, no imprime nada.
    # En Windows el ejecutable devuelve el control enseguida y escribe el PDF después: se espera a que
    # el archivo exista y su tamaño deje de cambiar.
    import tempfile
    import time
    perfil = tempfile.mkdtemp(prefix="informe_pdf_")
    pdf_ruta.unlink(missing_ok=True)
    subprocess.run([navegador(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={perfil}", f"--print-to-pdf={pdf_ruta}", html_ruta.as_uri()],
                   check=True, capture_output=True, timeout=300)
    limite, tam = time.time() + 300, -1
    while time.time() < limite:
        time.sleep(2)
        if pdf_ruta.exists() and pdf_ruta.stat().st_size == tam and tam > 0:
            break
        tam = pdf_ruta.stat().st_size if pdf_ruta.exists() else -1
    else:
        raise SystemExit("el navegador no escribió el PDF")
    shutil.rmtree(perfil, ignore_errors=True)
    print(f"PDF: {pdf_ruta.relative_to(rutas.RAIZ)}")


if __name__ == "__main__":
    main()
