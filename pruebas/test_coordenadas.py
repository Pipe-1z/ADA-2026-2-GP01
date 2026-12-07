"""Regla 1 de la búsqueda local por coordenadas (rama sustentacion-regla1)."""

from oraculo_ada.algoritmos import ascenso_coordenadas
def test_regla1_coordenadas_termina_sin_mejora_de_una_ranura_y_respeta_B():
    from oraculo_ada.oraculos import generar_calibrado
    o = generar_calibrado()
    base = ascenso_coordenadas(o, max_pasadas=10)
    r = ascenso_coordenadas(generar_calibrado(), max_pasadas=10, regla1=True)
    assert r.convergio
    o2 = generar_calibrado()
    for ranura in o2.ranuras:                      # al converger, ningún índice nuevo en ninguna ranura sube
        for a in o2.opciones[ranura]:
            assert o2.evaluar(dict(r.mejor_config, **{ranura: a})).precision <= r.mejor_precision
    assert all(m["precision_despues"] > m["precision_antes"] for m in r.movimientos if m["motivo"] == "regla 1")
    assert any("(regla 1)" in f["fase"] for f in r.registro)
    assert not any("(regla 1)" in f["fase"] for f in base.registro)     # apagada por defecto
    for B in (base.consultas_cobradas, r.consultas_cobradas - 1):
        o3 = generar_calibrado()
        x = ascenso_coordenadas(o3, max_pasadas=10, regla1=True, presupuesto=B)
        assert x.presupuesto_agotado and o3.consultas <= B


def test_pendiente_gpu_con_B_acumulado_retomable_y_sobre_una_copia(tmp_path, monkeypatch):
    """``fase7.py pendiente --gpu --B``: sin modelo, con un oráculo sintético que hace de T4 con caché persistente."""
    import importlib.util
    import json
    import types
    from pathlib import Path

    from oraculo_ada.oraculos import generar_calibrado

    raiz = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("fase7_g", raiz / "scripts" / "fase7.py")
    f7 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(f7)
    oficial = tmp_path / "cache"
    oficial.mkdir()
    for nombre in f7.ARCHIVOS_COPIA:
        (oficial / nombre).write_text('{"oficial": true}', encoding="utf-8")
    monkeypatch.setenv("ORACULO_DIR_CACHE", str(oficial))
    monkeypatch.setenv("ORACULO_DIR_RESULTADOS", str(tmp_path / "resultados"))
    o = generar_calibrado()
    o.total_registrado = lambda: len(o._vistas)            # el "libro" persiste entre sesiones (Drive)
    sesiones = []

    def t4_falsa(directorio):
        assert Path(directorio) == tmp_path / "cache_regla1"
        o.reiniciar_contadores()                           # contadores de la sesión; el caché se conserva
        sesiones.append(directorio)
        return o, o.instancias, None
    monkeypatch.setattr(f7, "oraculo_t4_en", t4_falsa)
    completo = ascenso_coordenadas(generar_calibrado(), hipotesis=f7.HIPOTESIS_PRIMERA_ENTREGA, regla1=True)

    def correr(B):
        f7.pendiente_regla1_gpu(types.SimpleNamespace(B=B, cache_copia=None, confirmar=True))
        return json.loads((tmp_path / "cache_regla1" / "fase7_pendiente_regla1_gpu.json").read_text(encoding="utf-8"))["datos"]

    f7.pendiente_regla1_gpu(types.SimpleNamespace(B=500, cache_copia=None, confirmar=False))
    assert not sesiones and not (tmp_path / "cache_regla1").exists()       # sin --confirmar no hace nada
    d1 = correr(500)
    assert not d1["completo"] and d1["consultas_nuevas_total"] <= 500
    d2 = correr(500)                                       # retomar con el mismo B: no gasta más
    assert d2["consultas_nuevas_sesion"] == 0 and d2["consultas_nuevas_total"] == d1["consultas_nuevas_total"]
    d3 = correr(10 ** 6)                                   # con B suficiente termina igual que sin B
    assert d3["completo"] and d3["mejor_config"] == completo.mejor_config
    assert d3["consultas_nuevas_total"] == completo.consultas_cobradas
    for nombre in f7.ARCHIVOS_COPIA:                       # los oficiales no se tocan
        assert (oficial / nombre).read_text(encoding="utf-8") == '{"oficial": true}'
    assert len(json.loads((tmp_path / "cache_regla1" / "sesiones_regla1.json").read_text(encoding="utf-8"))) == 3
