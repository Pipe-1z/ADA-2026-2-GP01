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
