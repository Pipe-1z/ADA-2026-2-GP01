"""Envoltura del oráculo del curso con la interfaz común.

Usa solo la interfaz pública de ``oraculo.py`` (CLAUDE.md, regla 12):
``Oraculo.evaluar``, ``Oraculo.validar``, ``espacio``, ``CATALOGO`` y
``TEMPERATURAS``. Las configuraciones se toman de ``espacio()``, como en el
notebook de búsqueda, para no construir nunca una configuración inválida.

**Contador de consultas.** El oráculo del curso tiene caché, pero su interfaz
no dice cuántas consultas de una evaluación fueron nuevas. Esta envoltura lleva
un **libro de consultas** propio en disco: para cada (configuración, semilla),
el conjunto de ids de instancia ya consultados. Una consulta es nueva si no está
en el libro. El libro va junto al caché del mismo hardware y debe mantenerse
sincronizado con él (los dos se guardan en la misma carpeta, en Drive si se
corre en Colab).

**Cachés por hardware** (regla 14): el caché de la T4 es ``cache_oraculo.json``;
el de cualquier otro hardware, ``cache_oraculo_<etiqueta>.json``. Lo mismo para
los libros (``libro_consultas_<etiqueta>.json``).
"""

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from .. import rutas
from ..hardware import ETIQUETA_T4, etiqueta_hardware, verificar_hardware
from ..medicion import Cronometro
from .base import OraculoBase, PresupuestoAgotado, Resultado  # noqa: F401 (PresupuestoAgotado se reexporta)
from .integridad import asegurar_cache, respaldar

SEGUNDOS_ENTRE_RESPALDOS = 20 * 60
FRACCION_MAXIMA_PERDIDA = 0.25


def contadores_memoria_gpu():
    """Contadores públicos de PyTorch que distinguen un OOM recuperado por el asignador de uno real.

    ``num_alloc_retries``: reservas que fallaron y se resolvieron liberando la memoria reservada (la
    generación sigue igual). ``num_ooms``: errores de memoria lanzados como excepción.
    """
    torch = sys.modules.get("torch")
    if torch is None or not torch.cuda.is_available():
        return {"num_alloc_retries": 0, "num_ooms": 0}
    s = torch.cuda.memory_stats()
    return {k: int(s.get(k, 0)) for k in ("num_alloc_retries", "num_ooms")}


def ruta_cache_oraculo(etiqueta, directorio=None):
    """Caché del oráculo del curso para ese hardware (regla 14)."""
    directorio = Path(directorio) if directorio else rutas.dir_cache()
    nombre = "cache_oraculo.json" if etiqueta == ETIQUETA_T4 else f"cache_oraculo_{etiqueta}.json"
    return directorio / nombre


def ruta_libro_consultas(etiqueta, directorio=None):
    directorio = Path(directorio) if directorio else rutas.dir_cache()
    return directorio / f"libro_consultas_{etiqueta}.json"


def registrar_primera_entrega(oraculo_real, ruta_registro, busqueda, config_validada=None, n_validacion=None):
    """Marca en el libro las consultas de la primera entrega, que ya están en el caché de la T4.

    Cada fila del registro (``resultados/registro_busqueda.csv``) se evaluó sobre todas las
    instancias de búsqueda con semilla 1; la configuración final se validó con
    ``validar(n=None)`` (``n_validacion`` instancias). Es idempotente.
    """
    import csv

    ids = [x["id"] for x in busqueda]
    with open(ruta_registro, encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            config = oraculo_real.config([int(fila[r]) for r in oraculo_real.ranuras],
                                         temperatura=float(fila["temperatura"]))
            oraculo_real.registrar_consultas(config, ids, semilla=1)
    if config_validada is not None and n_validacion:
        clave = oraculo_real._clave_libro(config_validada, 1, prefijo="validar")
        oraculo_real._libro[clave] = {str(i) for i in range(n_validacion)}
        oraculo_real._guardar_libro()


class OraculoReal(OraculoBase):
    """Oráculo del curso con contador de consultas, cronómetro y libro de consultas.

    Parámetros
    ----------
    oraculo_curso : instancia de ``oraculo.Oraculo`` (o un objeto con la misma interfaz).
    instancias : conjunto por defecto de ``evaluar`` (la partición de búsqueda).
    hardware : etiqueta del hardware (``t4``, ``rtx-5050-laptop``, ...); se guarda en el libro.
    ruta_libro : archivo JSON del libro de consultas.
    catalogo, temperaturas, espacio_fn : por defecto, ``CATALOGO``, ``TEMPERATURAS`` y
        ``espacio`` de ``oraculo.py``; se pueden inyectar para las pruebas.
    """

    def __init__(self, oraculo_curso, instancias, *, hardware, ruta_libro, catalogo=None,
                 temperaturas=None, espacio_fn=None, limite_consultas_nuevas=None, ruta_cache=None):
        if catalogo is None or temperaturas is None or espacio_fn is None:
            rutas.preparar_modulos_del_curso()
            import oraculo as curso  # interfaz pública del oráculo del curso

            catalogo = curso.CATALOGO if catalogo is None else catalogo
            temperaturas = curso.TEMPERATURAS if temperaturas is None else temperaturas
            espacio_fn = curso.espacio if espacio_fn is None else espacio_fn
        ranuras = list(catalogo)
        super().__init__(ranuras, {r: range(len(catalogo[r])) for r in ranuras}, instancias, temperaturas)
        self.oraculo = oraculo_curso
        self.hardware = hardware
        self._oficiales = {self.clave(c): c for c in espacio_fn(tuple(self.temperaturas))}
        self.ruta_libro = Path(ruta_libro)
        self._libro = self._cargar_libro()
        self.ruta_cache = Path(ruta_cache) if ruta_cache else None   # para respaldarlo durante la sesión
        self._ultimo_respaldo = time.monotonic()
        self.eventos_gpu = []                  # OOM recuperados o reales, por evaluación
        self.al_avanzar = None                 # función opcional que se llama tras cada evaluación
        # Tope permanente de consultas nuevas para esta instancia del oráculo (None = sin tope):
        # usa el mismo control de presupuesto de OraculoBase (PresupuestoAgotado antes de consultar).
        self.limite_consultas_nuevas = limite_consultas_nuevas

    @property
    def limite_consultas_nuevas(self):
        return next((lim for i, lim in self._topes if i == 0), None)

    @limite_consultas_nuevas.setter
    def limite_consultas_nuevas(self, valor):
        self.fijar_tope_absoluto(valor)

    # ---- libro de consultas ----------------------------------------------

    def _cargar_libro(self):
        self.perdidas = 0                      # generadas en otra sesión y ausentes del caché
        if not self.ruta_libro.exists():
            return {}
        datos = json.loads(self.ruta_libro.read_text(encoding="utf-8"))
        if datos.get("hardware") != self.hardware:
            raise RuntimeError(
                f"el libro {self.ruta_libro} es de '{datos.get('hardware')}', no de '{self.hardware}' (regla 14)"
            )
        self.perdidas = datos.get("perdidas", 0)
        return {k: set(v) for k, v in datos["consultas"].items()}

    def _guardar_libro(self):
        self.ruta_libro.parent.mkdir(parents=True, exist_ok=True)
        datos = {"hardware": self.hardware, "perdidas": self.perdidas,
                 "consultas": {k: sorted(v) for k, v in sorted(self._libro.items())}}
        temporal = self.ruta_libro.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos), encoding="utf-8")
        temporal.replace(self.ruta_libro)

    def _clave_libro(self, config, semilla, prefijo="evaluar"):
        return f"{prefijo}|{','.join(map(str, self.clave(config)))}|{semilla}"

    def registrar_consultas(self, config, ids, semilla=1):
        """Marca consultas como ya hechas (por ejemplo, las del registro de la primera entrega)."""
        self.validar_config(config)
        self._libro.setdefault(self._clave_libro(config, semilla), set()).update(str(i) for i in ids)
        self._guardar_libro()

    def consultas_hechas(self, config, semilla=1):
        return set(self._libro.get(self._clave_libro(config, semilla), set()))

    def total_registrado(self):
        """Total de consultas generadas según el libro, incluidas las que se perdieron del caché.

        Sirve para contar el presupuesto entre sesiones: una respuesta perdida también costó GPU.
        """
        return sum(len(v) for v in self._libro.values()) + self.perdidas

    # ---- consulta -----------------------------------------------------

    def costo_evaluacion(self, config, instancias=None, semilla=1):
        """Consultas nuevas que cobraría la evaluación, según el libro de consultas."""
        instancias = self.instancias if instancias is None else instancias
        vistas = self._libro.get(self._clave_libro(config, semilla), set())
        return sum(1 for x in instancias if str(x["id"]) not in vistas)

    def oficial(self, config):
        """La configuración tal como la arma ``espacio()`` del curso."""
        self.validar_config(config)
        return self._oficiales[self.clave(config)]

    def _evaluar(self, config, instancias, semilla):
        ids = [str(x["id"]) for x in instancias]
        clave = self._clave_libro(config, semilla)
        vistas = self._libro.get(clave, set())
        nuevas = sum(1 for i in ids if i not in vistas)
        memoria = contadores_memoria_gpu()
        try:
            r = self.oraculo.evaluar(self.oficial(config), instancias, semilla=semilla)
        finally:
            self._anotar_memoria(memoria, config, len(instancias))
        if r.n != len(instancias):
            raise RuntimeError(f"el oráculo respondió {r.n} instancias y se pidieron {len(instancias)}")
        # Solo aquí, con la evaluación completa, se anota en el libro: si la generación falla (OOM,
        # corte, interrupción) la excepción sale antes y ni el libro ni los contadores cambian.
        if nuevas:                             # sin nada nuevo no se reescribe el libro (en Drive es lento)
            self._libro[clave] = vistas | set(ids)
            self._guardar_libro()
        self._respaldar_si_toca()
        if self.al_avanzar:
            self.al_avanzar(self)
        trazas = [{"id": t["id"], "violo": t["violo"], "salida": t.get("salida")} for t in r.trazas]
        return r.n - len(trazas), trazas, nuevas

    def _anotar_memoria(self, antes, config, instancias):
        despues = contadores_memoria_gpu()
        delta = {k: despues[k] - antes[k] for k in antes}
        if not any(delta.values()):
            return
        evento = {"fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "config": dict(config), "instancias": instancias, **delta}
        self.eventos_gpu.append(evento)
        with open(self.ruta_libro.with_name(f"eventos_gpu_{self.hardware}.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(evento) + "\n")

    def _respaldar_si_toca(self):
        if self.ruta_cache and time.monotonic() - self._ultimo_respaldo >= SEGUNDOS_ENTRE_RESPALDOS:
            respaldar(self.ruta_cache)
            self._ultimo_respaldo = time.monotonic()

    def reconciliar_con_cache(self, ruta_cache, instancias):
        """Quita del libro las consultas cuya respuesta no está en el caché (p. ej. si Drive guardó el
        libro y no el caché, o se restauró un respaldo). Devuelve cuántas quitó.

        Sin esto, esas consultas se volverían a generar sin contarse contra el presupuesto. Las que
        quita pasan a ``perdidas`` (siguen contando como gastadas). Trabaja sobre una copia temporal:
        nunca escribe el caché. Si faltara más de la cuarta parte del libro no cambia nada y falla,
        porque eso no es un corte sino un caché equivocado.
        """
        with tempfile.TemporaryDirectory() as carpeta:
            copia = Path(carpeta) / "cache.json"
            shutil.copyfile(ruta_cache, copia)
            nuevo, quitadas = self._libro_presente(copia, instancias)
        anotadas = sum(len(v) for v in self._libro.values())
        if quitadas > FRACCION_MAXIMA_PERDIDA * anotadas:
            raise RuntimeError(f"{quitadas} de {anotadas} consultas del libro no están en {ruta_cache}: "
                               "¿es el caché correcto? No se cambió nada")
        if quitadas:
            self._libro, self.perdidas = nuevo, self.perdidas + quitadas
            self._guardar_libro()
        return quitadas

    def _libro_presente(self, ruta_cache, instancias):
        """(libro sin las consultas ausentes de ``ruta_cache``, cuántas faltan)."""
        solo_cache = oraculo_curso_desde_cache(ruta_cache, self.instancias)
        nuevo = {k: set(v) for k, v in self._libro.items()}
        por_id, quitadas = {str(x["id"]): x for x in instancias}, 0

        def esta(config, xs, semilla):
            try:
                solo_cache.evaluar(config, xs, semilla=semilla)
                return True
            except ConsultaFueraDeCache:
                return False

        for clave, ids in nuevo.items():
            tipo, valores, semilla = clave.split("|")
            if tipo != "evaluar" or not ids:
                continue                              # validar guarda posiciones, no ids
            *idx, temperatura = valores.split(",")
            config = self.oficial(self.config([int(i) for i in idx], temperatura=float(temperatura)))
            if esta(config, [por_id[i] for i in ids], int(semilla)):
                continue
            faltan = {i for i in ids if not esta(config, [por_id[i]], int(semilla))}
            ids -= faltan
            quitadas += len(faltan)
        return nuevo, quitadas

    def validar(self, config, n=None, semilla=1):
        """``Oraculo.validar`` con conteo: la validación usa siempre las mismas n primeras instancias."""
        clave = self._clave_libro(config, semilla, prefijo="validar")
        previas = len(self._libro.get(clave, set()))
        with Cronometro() as reloj:
            r = self.oraculo.validar(self.oficial(config), n=n, semilla=semilla)
        nuevas = max(0, r.n - previas)
        self._libro[clave] = {str(i) for i in range(max(previas, r.n))}   # posiciones de la muestra fija
        self._guardar_libro()
        self.consultas += nuevas
        self.consultas_solicitadas += r.n
        self.evaluaciones += 1
        self.segundos += reloj.segundos
        self.historial.append({"config": dict(config), "semilla": semilla, "instancias": r.n, "validacion": True,
                               "aciertos": r.n - len(r.trazas), "consultas_nuevas": nuevas,
                               "segundos": reloj.segundos})
        trazas = [{"id": t["id"], "violo": t["violo"], "salida": t.get("salida")} for t in r.trazas]
        return Resultado(aciertos=r.n - len(trazas), n=r.n, trazas=trazas, consultas_nuevas=nuevas,
                         segundos=reloj.segundos)

    def costo_por_consulta(self):
        """Segundos por consulta nueva, contando solo evaluaciones sin consultas repetidas."""
        puras = [h for h in self.historial if h["consultas_nuevas"] == h["instancias"]]
        consultas = sum(h["consultas_nuevas"] for h in puras)
        return {"evaluaciones": len(puras), "consultas": consultas,
                "segundos": sum(h["segundos"] for h in puras),
                "segundos_por_consulta": (sum(h["segundos"] for h in puras) / consultas) if consultas else None}


class ConsultaFueraDeCache(RuntimeError):
    """El oráculo del curso necesitó generar una respuesta que no está en el caché."""


class _TokenizadorSinModelo:
    """Tokenizador de relleno para reproducir desde el caché, sin modelo ni GPU.

    Solo trae los atributos de configuración que se le asignan al construir el oráculo.
    Cualquier otro uso (es decir, cualquier intento de generar una respuesta nueva)
    detiene la reproducción con ``ConsultaFueraDeCache``.
    """

    pad_token = "<pad>"
    eos_token = "<eos>"
    chat_template = ""
    padding_side = "left"

    def __getattr__(self, nombre):            # solo se llama para atributos que no existen arriba
        raise ConsultaFueraDeCache("la consulta no está en el caché y se está reproduciendo sin modelo")

    def __call__(self, *args, **kwargs):
        raise ConsultaFueraDeCache("la consulta no está en el caché y se está reproduciendo sin modelo")


def oraculo_curso_desde_cache(ruta_cache, busqueda, validacion=None, nombre_modelo="Qwen/Qwen3-1.7B"):
    """``oraculo.Oraculo`` sin modelo que solo responde lo que ya está en ``ruta_cache``.

    ``nombre_modelo`` debe ser el nombre con que se generó el caché (entra en su
    clave). Una consulta ausente lanza ``ConsultaFueraDeCache``.
    """
    rutas.preparar_modulos_del_curso()
    from oraculo import Oraculo

    sin_modelo = SimpleNamespace(red=None, tok=_TokenizadorSinModelo(), nombre=nombre_modelo)
    return Oraculo(sin_modelo, busqueda, validacion, cache=str(ruta_cache))


def crear_oraculo_real(hardware=None, *, modelo="qwen17b", directorio_cache=None, lote=16,
                       presupuesto=32_000_000, ruta_datos=None, limite_consultas_nuevas=None, modelo_cargado=None):
    """Carga el modelo y arma el oráculo del curso con el caché del hardware correcto.

    Devuelve ``(oraculo_real, busqueda, validacion)``. ``hardware`` por defecto es
    la etiqueta del hardware detectado; si se pide otra, falla (regla 14). Usa los
    mismos ``lote`` y ``presupuesto`` del notebook de búsqueda.

    Antes de usar el caché comprueba que se lee bien y lo respalda (``integridad.asegurar_cache``), y
    quita del libro lo que no esté en él. No se ofrece reducir ``lote``: cambiaría con qué otras
    peticiones (y con cuánto relleno) se genera cada respuesta, y en fp16 eso puede cambiar el texto.
    """
    rutas.preparar_modulos_del_curso()
    from ayudas import cargar_datos, cargar_modelo, dividir
    from oraculo import Oraculo

    etiqueta = hardware or etiqueta_hardware()
    verificar_hardware(etiqueta)
    ruta_cache = ruta_cache_oraculo(etiqueta, directorio_cache)
    asegurar_cache(ruta_cache)
    busqueda, validacion = dividir(cargar_datos(str(ruta_datos or rutas.RAIZ / "datos_visibles.json")))
    curso = Oraculo(modelo_cargado or cargar_modelo(modelo), busqueda, validacion, cache=str(ruta_cache),
                    lote=lote, presupuesto=presupuesto)
    real = OraculoReal(curso, busqueda, hardware=etiqueta,
                       ruta_libro=ruta_libro_consultas(etiqueta, directorio_cache),
                       limite_consultas_nuevas=limite_consultas_nuevas, ruta_cache=ruta_cache)
    if ruta_cache.exists():
        quitadas = real.reconciliar_con_cache(ruta_cache, busqueda + validacion)
        if quitadas:
            print(f"AVISO: {quitadas} consultas del libro no están en el caché; se volverán a contar al generarlas")
    return real, busqueda, validacion
