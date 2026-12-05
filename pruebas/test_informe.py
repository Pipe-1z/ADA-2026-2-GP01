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


INDICE_PRUEBA = "## 2. Formalización\n## 5. Heurísticas\n- **5.3 Coordenadas:** x\n- **D.** Errores\n"


def _revisar(textos, base=None):
    from pathlib import Path
    return armar.revisar_referencias(textos, INDICE_PRUEBA, base or Path("."))


def test_referencias_validas_y_pendientes():
    textos = {"02.md": "# 2. Formalización\n## 2.1 Uno\n**Lema 2.1 (x).** y\n\nVer Sección 2.1, el Lema 2.1, "
                       "la Sección 5.3, el Capítulo 5, el Apéndice D y la Proposición 5.2.\n"}
    errores, pendientes = _revisar(textos)
    assert errores == []
    assert [r for _, r, _ in pendientes] == ["Apéndice D", "Capítulo 5", "Proposición 5.2", "Sección 5.3"]


def test_referencia_a_seccion_o_resultado_inexistente_falla():
    textos = {"02.md": "# 2. Formalización\n## 2.1 Uno\nVer Sección 2.4, Sección 8.1, Apéndice F y Teorema 2.9.\n"}
    errores, _ = _revisar(textos)
    assert {r for _, r, _ in errores} == {"Sección 2.4", "Sección 8.1", "Apéndice F", "Teorema 2.9"}


def test_tabla_figura_o_ecuacion_sin_definicion_o_duplicada_falla():
    textos = {"02.md": "# 2. F\n**Tabla {{tabla:a}}**\nTabla {{tabla:a}}, Tabla {{tabla:b}}, Figura {{figura:f}}, "
                       "Ecuación {{ec:x}}.\nA = B.  ({{ec:y}})\nC = D.  ({{ec:y}})\n"}
    errores, _ = _revisar(textos)
    assert {r for _, r, _ in errores} == {"tabla:b", "figura:f", "ec:x", "ec:y"}


def test_citas_y_texto_literal_no_se_revisan_y_la_letra_tras_una_seccion_no_es_apendice(tmp_path):
    textos = {"02.md": "# 2. F\n## 2.1 U\nFeige (1998, Teorema 5.3) y (Feige, 1998, Proposición 5.1); "
                       "«sección 4. En el mismo»; `Sección 9.9`; por la Sección 2.1, Q = n.\n"
                       "![x](no_existe.png)\n"}
    errores, pendientes = _revisar(textos, tmp_path)
    assert pendientes == []
    assert errores == [("02.md", "no_existe.png", "la imagen no existe")]


def test_las_tablas_generadas_tienen_las_mismas_columnas_que_su_encabezado(tmp_path, monkeypatch):
    """Una barra sin escapar dentro de una celda (por ejemplo |C|) rompe la tabla de Markdown."""
    import re
    monkeypatch.setattr(armar, "GENERADO", tmp_path)
    armar.main([])
    barra = re.compile(r"(?<!\\)\|")
    for p in tmp_path.glob("*.md"):
        bloque = []
        for i, linea in enumerate(p.read_text(encoding="utf-8").splitlines() + [""], 1):
            if linea.startswith("|"):
                bloque.append((i, len(barra.findall(linea))))
                continue
            if bloque:
                columnas = bloque[0][1]
                malas = [n for n, c in bloque if c != columnas]
                assert not malas, f"{p.name}: filas {malas} con distinto número de columnas que el encabezado"
                bloque = []


def test_citas_y_lista_de_referencias_coinciden():
    textos = ["# 1. X\nComo dice Håstad (2001) y (Feige, 1998, Teorema 5.3; Agrawal et al., 2025). "
              "(J. Manoel, comunicación personal, noviembre de 2026). `x (Nadie, 1999)`\n",
              "# Referencias\n\nHåstad, J. (2001). Algo.\n\nFeige, U. (1998). Otro.\n\nCook, S. A. (1971). Sin citar.\n"]
    sin_entrada, sin_cita = armar.revisar_citas(textos)
    assert sin_entrada == [("Agrawal", "2025")]
    assert sin_cita == [("Cook", "1971")]


def test_el_resumen_tiene_a_lo_sumo_250_palabras(tmp_path, monkeypatch):
    """APA 7: el resumen tiene 250 palabras como máximo (sin las palabras clave)."""
    monkeypatch.setattr(armar, "GENERADO", tmp_path)
    armar.main(["00_resumen"])
    texto = (tmp_path / "00_resumen.md").read_text(encoding="utf-8")
    cuerpo = texto.split("# Resumen", 1)[1].split("*Palabras clave:*")[0]
    assert len(cuerpo.split()) <= 250, len(cuerpo.split())


def test_el_html_apa_da_formato_a_todos_los_rotulos_de_tablas_y_figuras():
    """Cada «**Tabla N**» o «**Figura N**» de los capítulos generados queda como rótulo APA en el HTML."""
    import re
    pytest.importorskip("markdown")
    spec_pdf = importlib.util.spec_from_file_location("pdf_informe", DIR / "pdf.py")
    pdf = importlib.util.module_from_spec(spec_pdf)
    spec_pdf.loader.exec_module(pdf)
    import datetime
    html = pdf.armar_html(datetime.date(2026, 12, 4))
    esperados = sum(len(re.findall(r"^\*\*(?:Tabla|Figura) \d+\*\*", p.read_text(encoding="utf-8"), re.M))
                    for p in pdf.capitulos())
    assert esperados > 0 and html.count('class="rotulo"') == esperados
    assert "<strong>Tabla" not in html and "<strong>Figura" not in html


def test_el_manual_tecnico_se_arma_sin_cifras_sueltas_ni_referencias_rotas():
    """El manual usa el mismo armado que el informe (Fase 9): sale con error si algo falla."""
    armar.main(["--documento", "manual", "--final"])
    generado = armar.MANUAL / "generado"
    for p in (armar.MANUAL / "capitulos").glob("*.md"):
        assert "{{" not in (generado / p.name).read_text(encoding="utf-8")


def test_el_arbol_del_manual_describe_todos_los_archivos_rastreados():
    from valores import _arbol, _rastreados
    _arbol(_rastreados())                            # falla si un archivo rastreado no tiene descripción
    with pytest.raises(AssertionError):
        _arbol(_rastreados() + ["carpeta_nueva/x.py"])


def test_el_readme_esta_generado_desde_su_plantilla_y_al_dia():
    """README.md sale de docs/readme/README.plantilla.md (sin números escritos a mano) y no se desactualiza."""
    spec_r = importlib.util.spec_from_file_location("readme_gen", DIR / "readme.py")
    readme = importlib.util.module_from_spec(spec_r)
    spec_r.loader.exec_module(readme)
    readme.main(["--comprobar"])


def _html_sin_codigo(documento):
    """HTML del documento sin estilos, código ni etiquetas (salvo <sub> y <sup>)."""
    import datetime
    import re
    pytest.importorskip("markdown")
    spec_pdf = importlib.util.spec_from_file_location("pdf_informe", DIR / "pdf.py")
    pdf = importlib.util.module_from_spec(spec_pdf)
    spec_pdf.loader.exec_module(pdf)
    html = pdf.armar_html(datetime.date(2026, 12, 7), documento)
    html = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
    html = re.sub(r"<(code|pre)>.*?</\1>", " ", html, flags=re.S)
    return re.sub(r"<(?!/?su[bp]>)[^>]+>", " ", html)


def notacion_mal_renderizada(texto):
    """Problemas de notación en el texto de un HTML (sin código): lista de fragmentos con su contexto.

    - Llaves literales de índices: «Σ{d=0}», «_{», «^{» que no se convirtieron.
    - Notación cruda: «x_j», «P_σ» o «{0, 1}^v» que quedaron sin subíndice o superíndice.
    - Nombres de archivo o identificadores partidos: un subíndice o superíndice cuya base es una palabra de dos o
      más letras o dígitos (fase8<sub>costo</sub>, datos<sub>visibles</sub>), salvo max y min (max_c, max_j)."""
    import re
    plano = re.sub(r"</?su[bp]>", "", texto)
    malos = [m.group(0) for m in re.finditer(r".{0,15}(?:Σ\{|[_^]\{).{0,15}", texto)]
    malos += [m.group(0) for m in re.finditer(r"\S{0,15}[^\s\\]_\S{0,15}|\S{0,15}[\w)}\]]\^\S{0,15}", plano)]
    for m in re.finditer(r"([A-Za-z0-9]+)<(su[bp])>([^<]*)</\2>", texto):
        if len(m.group(1)) >= 2 and m.group(1) not in {"max", "min"}:
            malos.append(m.group(0))
    return malos


def test_deteccion_de_notacion_mal_renderizada():
    assert notacion_mal_renderizada("Σ{d=0} y K′_peor y fase8<sub>costo</sub> y {0, 1}^v")
    assert len(notacion_mal_renderizada("Σ{d=0}")) == 1
    assert notacion_mal_renderizada("x<sub>j</sub>, max<sub>c</sub>, Q<sub>sin</sub>, 2<sup>R</sup>") == []


@pytest.mark.parametrize("documento", ["informe", "manual"])
def test_formulas_y_nombres_de_archivo_bien_renderizados_en_el_html(documento):
    """Ninguna fórmula con llaves literales o índices crudos, ningún nombre de archivo como subíndice."""
    malos = notacion_mal_renderizada(_html_sin_codigo(documento))
    assert not malos, malos
