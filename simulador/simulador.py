# Librería de generador de números aleatorios
from random import Random

# Estructuras utilizadas (importación absoluta desde la raíz)
from estructuras.pila import Pila
from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.cola_circular import ColaCircular
from estructuras.arbol_balanceado import ArbolAVL
from estructuras.monticulo import Monticulo
from estructuras.arbol_segmentos import ArbolSegmentos
from estructuras.recorridos import INFINITO

# Entidades del dominio
from simulador.bus import Bus
from simulador.parada import Parada
from simulador.pasajero import Pasajero, PRIORIDAD_ALTA, PRIORIDAD_NORMAL
from simulador.ruta import segundos_inicio
from simulador.red import Red, crear_red


#Acciones del operador
ACCION_AGREGAR_BUS = "agregar_bus"
ACCION_PAUSAR = "pausar"
ACCION_REANUDAR = "reanudar"
ACCION_DESPACHAR_BUS = "despachar_bus"

# Tope para los límites del rango del AVL: infinito es mayor que cualquier
# espera o id, así (TOPE, TOPE) queda después de toda clave (espera, id).
TOPE = float("inf")

# Reloj de la ruta real (decidido por el equipo el 28-nov, supuesto S3): un tick
# son 10 segundos simulados. El tramo más corto dura 70 s (7 ticks) y la ventana
# de 3 horas de cada escenario son 1.080 ticks.
SEGUNDOS_POR_TICK_RUTA = 10
# Sorteos de llegada por andén y tick en la ruta real. Con 10 s por tick, a
# Portal Américas le llegan en promedio 4,7 personas por tick en la mañana: con
# 20 sorteos, cada uno tiene probabilidad 0,23 y el resultado se parece mucho a
# un proceso de Poisson (llegadas al azar), sin programar uno.
INTENTOS_POR_TICK_RUTA = 20

# Cola de alertas (montículo de máximos, contexto_fase2.md §3.5.4).
# Un andén está SATURADO si esperando / capacidad_bus >= UMBRAL_SATURACION (S5).
# Con 1.0: hay más gente esperando de la que cabe en un bus vacío (250 personas con
# el biarticulado). Decisión del equipo (28-nov): se deja así porque se justifica
# solo y no se ajusta para forzar alertas. Que la tarde no alerte también es un
# resultado: ahí la oferta alcanza para la demanda. Debe ser > 0 (S5, árbol de segmentos).
UMBRAL_SATURACION = 1.0
# Cambio relativo de severidad, subiendo o bajando, para publicar una alerta nueva
# del mismo andén: |severidad - ultima_publicada| / ultima_publicada >= 20 % (S6).
CAMBIO_MINIMO = 0.20
# Tolerancia para comparar números con decimales. La computadora no guarda 1,2
# exacto: (1.2 - 1.0) / 1.0 da 0.19999999999999996, que es MENOR que 0.20, y un
# cambio de justo el 20 % no se publicaría. Restar una tolerancia diminuta al
# comparar ("20 % o más, salvo errores de redondeo") lo arregla sin cambiar la regla.
TOLERANCIA = 1e-9
# Árbol de segmentos: panorama de alertas por SECTOR (rango de andenes que elige el
# operador; contexto_fase2.md §3.6). Cada hoja es (severidad_publicada, indice, pendiente).
# El NEUTRO nunca gana al combinar: peor severidad, índice más grande y 0 pendientes.
NEUTRO_SECTOR = (float("-inf"), float("inf"), 0)


def combinar_sector(a: tuple, b: tuple) -> tuple:
    """
    Une el resumen de dos pedazos contiguos del corredor. O(1).

    a y b son (severidad, indice, pendientes): gana la severidad mayor; si
    empatan, el índice MENOR (el andén que está antes en la ruta); y los
    pendientes se SUMAN. Es asociativa (da igual el orden en que se agrupen los
    pedazos), por eso el árbol puede responder cualquier sector en O(log n).
    Vive en el Simulador: el árbol de segmentos sigue siendo genérico.
    """
    sev_a, idx_a, pend_a = a
    sev_b, idx_b, pend_b = b
    pendientes = pend_a + pend_b

    if sev_a > sev_b or (sev_a == sev_b and idx_a <= idx_b):
        return (sev_a, idx_a, pendientes)
    return (sev_b, idx_b, pendientes)


def hoja_sector(i: int, severidad_publicada: float | None) -> tuple:
    """
    Hoja del andén i en el árbol de segmentos. O(1).
    Sin alerta vigente (None): (0.0, i, 0). Con alerta: (severidad publicada, i, 1),
    donde el 1 cuenta al andén como PENDIENTE (saturado y sin bus en camino).
    """
    if severidad_publicada is None:
        return (0.0, i, 0)
    return (severidad_publicada, i, 1)

class Simulador:
    """
    Director del reloj y de todas las acciones de una simulación.

    No dibuja ni imprime nada: la interfaz lo usa llamando a avanzar_tick(),
    a las acciones del operador y a estado() / reporte(), de modo que toda su
    lógica se puede probar sin ventana.

    Tiene tres modos, según lo que reciba el constructor:
        - genérico (Fase 1): paradas "Parada 1"…, cada tramo dura 1 tick;
        - ruta real sin escenario: los 26 andenes del FB28 con una tasa pareja y
          tramos de 1 tick (sirve para probar la ruta paso a paso);
        - ruta real con escenario ("manana" o "tarde"): tiempos de tramo reales en
          ticks, una tasa de llegada propia por andén, hora del día y tope de flota.

    Atributos:
        minuto: reloj de la simulación, en TICKS (en el modo genérico 1 tick =
            1 minuto; con la ruta real, 10 s). Conserva el nombre de la Fase 1
            porque lo usan legacy/ y la API.
        paradas: ArregloDinamico de Parada (el id de cada una es su posición).
        buses: ArregloDinamico de Bus.
        tramos: ArregloDinamico de enteros alineado con paradas: la posición i es
            la duración, en ticks, del tramo que sale del andén i hacia el i + 1
            (el último vuelve al 0). En el modo genérico todos valen 1.
        historial: Pila de acciones del operador, para deshacer.
        serie_esperando: ArregloDinamico, un valor por tick: pasajeros esperando en total.
        serie_ocupacion: ArregloDinamico, un valor por tick: ocupación promedio de la flota (0 a 1).
        eventos: ArregloDinamico con lo ocurrido en el último tick: un diccionario
            por cada bus que estuvo EN ESTACIÓN (los que van en tránsito no suben
            ni bajan a nadie), para que la interfaz pueda animar el abordaje.
        en_pausa: True si la simulación está detenida.
        capacidad_bus: capacidad de cada bus (también la de los que se agreguen).
        probabilidad_prioritario: probabilidad (0 a 1) de que un pasajero nuevo sea prioritario.
        intentos_llegada: cuántas veces por tick se sortea, en cada parada, si llega
            un pasajero (cada sorteo con probabilidad tasa_llegada de la parada).
            Con K, llegan entre 0 y K pasajeros por parada y tick.
        segundos_por_tick: cuántos segundos simulados dura un tick (60 en el modo
            genérico; SEGUNDOS_POR_TICK_RUTA = 10 con la ruta real).
        esperas: ArbolAVL, índice de los pasajeros que ya abordaron. Clave
            (tiempo_espera en ticks, id_pasajero) -> referencia al Pasajero.
        numero_ruta: número de la ruta real ("28"), o None en el modo genérico de la Fase 1.
        escenario: "manana", "tarde" o None.
        hora_inicio: segundos desde la medianoche en que empieza el escenario
            (05:30 = 19800), o None si no hay escenario.
        alertas: Monticulo("maximos") con las alertas de saturación publicadas. Cada
            elemento es (severidad, -tick_deteccion, -secuencia, (id_anden, version)):
            sale primero la más severa; si empatan, la saturación más antigua; y la
            secuencia (única) desempata siempre, así Python nunca compara el último
            componente. Las alertas viejas no se borran: se descartan al extraerlas
            (invalidación perezosa, explicacion_estructuras.md §2.2).
        _secuencia: contador que solo crece, uno por alerta publicada.
        _version_alerta: ArregloDinamico, por andén, la versión de su alerta vigente
            (empieza en 0). Una alerta del montículo vale solo si su versión es esta.
        _ultima_publicada: ArregloDinamico, por andén, la severidad de su última
            alerta publicada (None si no tiene alerta vigente).
        _tick_deteccion: ArregloDinamico, por andén, el tick en que empezó su
            saturación actual (None si no está saturado). Se conserva al republicar.
        sector: ArbolSegmentos con una hoja por andén (hoja_sector). Es una copia
            DERIVADA del montículo: solo se actualiza en el punto único (publicar una
            alerta, restablecer la referencia de un andén y despachar), nunca en cada
            tick. consultar_todo() da los andenes pendientes de toda la ruta en O(1).
        tope_flota: máximo de buses que puede tener la flota en el escenario
            (flota base + reserva, S4), o None si no hay escenario.
        _aleatorio: generador Random (con semilla, para poder repetir una simulación).
        _proximo_id: id que recibirá el próximo pasajero.
        _red: la red troncal completa (simulador.red.Red, Fase 3) del mismo escenario,
            o None hasta la primera consulta de red (camino, alcance, buscar_estaciones).
            Se arma una sola vez por simulación; al reiniciar se crea otro Simulador, así
            que los árboles de Dijkstra guardados (D4) se vacían solos.
    """

    # ------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------

    def __init__(
      self,
      numero_paradas: int,
      numero_buses: int,
      capacidad_bus: int,
      tasa_llegada: float | None,
      probabilidad_prioritario: float,
      semilla = None,
      intentos_llegada: int = 1,
      segundos_por_tick: int = 60,
      ruta: dict | None = None,
      escenario: str | None = None
    ):
        """
        Crea una simulación lista para arrancar en el tick 0. O(P + B*P),
        con P paradas y B buses (cada bus arma su propia ruta de P paradas).

        intentos_llegada es opcional y va al final para no cambiar las llamadas
        que ya existen; con el valor por defecto (1) la simulación es igual que antes.
        Lo mismo con segundos_por_tick (por defecto 60, es decir, 1 tick = 1 minuto).

        ruta y escenario son opcionales y definen el MODO (ver el docstring de la clase):
            - ruta None: modo genérico. Con los mismos parámetros y semilla, la
              simulación es idéntica a la de la Fase 1.
            - ruta = diccionario de simulador.ruta.cargar_ruta(): cada parada es un andén
              del FB28. numero_paradas debe coincidir con ruta["num_andenes"].
            - escenario = "manana" o "tarde" (requiere ruta): tramos reales en ticks y, si
              tasa_llegada es None, la tasa propia de cada andén. Si se da tasa_llegada,
              se usa la misma en todos los andenes (útil para pruebas).
        Lo más cómodo con la ruta real es Simulador.desde_ruta(...).

        Lanza ValueError si algún parámetro no tiene sentido.
        """
        # Validaciones
        if numero_buses < 1:
            raise ValueError("La simulación requiere de mínimo un bus")
        if numero_paradas < 2:
            raise ValueError("La simulación requiere de mínimo 2 paradas")
        if capacidad_bus < 1:
            raise ValueError("La capacidad del bus debe ser mayor a cero")
        if tasa_llegada is None:
            if escenario is None:
                raise ValueError("Sin escenario hay que dar una tasa de llegada")
        elif not(0 <= tasa_llegada <= 1):
            raise ValueError("La tasa de llegada debe ser un valor entre 0 y 1")
        if not(0 <= probabilidad_prioritario <=1):
            raise ValueError("La probabilidad de prioritario debe ser un valor entre 0 y 1")
        if not isinstance(intentos_llegada, int) or intentos_llegada < 1:
            raise ValueError("Los intentos de llegada deben ser un entero mayor o igual a 1")
        if not isinstance(segundos_por_tick, int) or not(segundos_por_tick > 0):
            raise ValueError("Los segundos por tick deben ser un entero mayor que 0")
        if ruta is not None and numero_paradas != ruta["num_andenes"]:
            raise ValueError("numero_paradas debe ser igual a la cantidad de andenes de la ruta")
        if escenario is not None:
            if ruta is None:
                raise ValueError("Un escenario necesita la ruta real")
            if escenario not in ruta["escenarios"]:
                raise ValueError(f"Escenario '{escenario}' desconocido: use uno de {list(ruta['escenarios'])}")

        #Asignacion de valores iniciales de los atributos
        self.minuto = 0
        self.paradas = ArregloDinamico()
        self.buses = ArregloDinamico()
        self.tramos = ArregloDinamico()
        self.historial = Pila()
        self.serie_esperando = ArregloDinamico()
        self.serie_ocupacion = ArregloDinamico()
        self.eventos = ArregloDinamico()
        self.en_pausa = False
        self.capacidad_bus = capacidad_bus
        self.probabilidad_prioritario = probabilidad_prioritario
        self.intentos_llegada = intentos_llegada
        self._aleatorio = Random(semilla)
        self._proximo_id = 0
        self.segundos_por_tick = segundos_por_tick
        self.esperas = ArbolAVL()
        # Número de la ruta ("28" en el FB28); None en el modo genérico.
        # Con él y el sentido del andén se arma el servicio del bus (B28/F28).
        self.numero_ruta = ruta["ruta"] if ruta is not None else None
        # Fase 3: qué ruta es ("B28-F28", "C17-H17"...; lo pone cargar_ruta_por_id) y su
        # nombre para mostrar. None si no vienen (modo genérico o un JSON cargado a mano).
        self.id_ruta = ruta.get("id") if ruta is not None else None
        self.nombre_ruta = ruta.get("nombre") if ruta is not None else None

        # Datos del escenario (el diccionario solo se LEE aquí; no se guarda)
        datos_escenario = ruta["escenarios"][escenario] if escenario is not None else None
        self.escenario = escenario
        self.porcentaje_flota = 100        # desde_ruta lo cambia en un simulacro de colapso
        self.hora_inicio = segundos_inicio(datos_escenario["hora_inicio"]) if datos_escenario else None
        self.tope_flota = datos_escenario["tope_flota"] if datos_escenario else None

        #Se crean las paradas (genéricas o los andenes de la ruta real) y sus tramos
        self._crear_paradas(numero_paradas, tasa_llegada, ruta, datos_escenario)
        self._crear_tramos(numero_paradas, datos_escenario)

        #Se crean los buses (repartidos por posición, o por sentido y tiempo con escenario)
        self._crear_flota(numero_buses, datos_escenario)

        # Cola de alertas de saturación (bloque D). Cada elemento será la tupla
        # (severidad, -tick_deteccion, -secuencia, (id_anden, version)).
        self.alertas = Monticulo("maximos")
        self._secuencia = 0
        # "Ficha" de cada andén, en arreglos indexados por su id (que es su
        # posición): consultarla o cambiarla es O(1), sin diccionarios.
        self._version_alerta = ArregloDinamico()
        self._ultima_publicada = ArregloDinamico()
        self._tick_deteccion = ArregloDinamico()
        for _ in range(self.paradas.tamano()):
            self._version_alerta.agregaralfinal(0)
            self._ultima_publicada.agregaralfinal(None)
            self._tick_deteccion.agregaralfinal(None)

        # Árbol de segmentos para consultas por sector (§3.6). Las hojas iniciales
        # se arman en un ArregloDinamico y se pasa su copia en lista (mostrar())
        # al constructor del árbol: es temporal y no se guarda.
        hojas = ArregloDinamico()
        for i in range(self.paradas.tamano()):
            hojas.agregaralfinal(hoja_sector(i, None))
        self.sector = ArbolSegmentos(hojas.mostrar(), combinar_sector, NEUTRO_SECTOR)

        # Red troncal (Fase 3): se arma la primera vez que se consulta (_red_troncal),
        # para que crear un Simulador del FB28 siga siendo igual de rápido.
        self._red = None

    @classmethod
    def desde_ruta(
      cls,
      ruta: dict,
      escenario: str | None = "manana",
      semilla = None,
      numero_buses: int | None = None,
      tasa_llegada: float | None = None,
      intentos_llegada: int = INTENTOS_POR_TICK_RUTA,
      segundos_por_tick: int = SEGUNDOS_POR_TICK_RUTA,
      porcentaje_flota: int = 100
    ) -> "Simulador":
        """
        Constructor alternativo: crea una simulación sobre la ruta real.

        Un @classmethod recibe la CLASE (cls) en vez de un objeto, y aquí solo
        arma los argumentos y llama al constructor normal: cls(...) es lo mismo
        que Simulador(...). Así no hay que repetir datos que ya trae el JSON:
            - numero_paradas = ruta["num_andenes"] (26 en el FB28);
            - capacidad_bus y probabilidad_prioritario salen de ruta["global"] (D8 y S10);
            - con escenario, numero_buses es su flota base (46 en la mañana, 52 en la
              tarde) y cada andén usa su propia tasa (si no se da tasa_llegada).

        Con escenario=None (ruta paso a paso) hay que dar numero_buses y tasa_llegada.

        porcentaje_flota (1 a 100, por defecto 100) es un SIMULACRO: arranca el escenario
        con esa parte de su flota base (por ejemplo 50 = la mitad, como si faltaran buses),
        redondeando y con mínimo 1 bus. El reparto por sentido y el tope no cambian. Sirve
        para ver un colapso y cómo responden la cola de alertas y el despacho.

        Uso:
            from simulador.ruta import cargar_ruta
            sim = Simulador.desde_ruta(cargar_ruta(), "tarde", semilla=42)
        """
        if isinstance(porcentaje_flota, bool) or not isinstance(porcentaje_flota, int) or not (1 <= porcentaje_flota <= 100):
            raise ValueError("El porcentaje de flota debe ser un entero entre 1 y 100")
        if escenario is not None:
            if escenario not in ruta["escenarios"]:
                raise ValueError(f"Escenario '{escenario}' desconocido: use uno de {list(ruta['escenarios'])}")
            if numero_buses is None:
                base = ruta["escenarios"][escenario]["flota_base"]
                # Redondeo solo con enteros (base * porcentaje / 100), con mínimo 1 bus
                numero_buses = max(1, (2 * base * porcentaje_flota + 100) // 200)
        elif numero_buses is None or tasa_llegada is None:
            raise ValueError("Sin escenario hay que dar numero_buses y tasa_llegada")

        datos = ruta["global"]
        simulador = cls(
            ruta["num_andenes"], numero_buses, datos["capacidad_bus"], tasa_llegada,
            datos["probabilidad_prioritario"], semilla, intentos_llegada, segundos_por_tick,
            ruta=ruta, escenario=escenario,
        )
        simulador.porcentaje_flota = porcentaje_flota
        return simulador

    # ------------------------------------------------------------
    # Motor de la simulación
    # ------------------------------------------------------------

    def avanzar_tick(self):
        """
        Simula un tick. Si la simulación está en pausa, no hace nada.

        Orden de cada tick:
            1. llegan pasajeros a las paradas;
            2. cada bus EN ESTACIÓN se procesa según su estado: si es expreso y
               aún no llega a su destino, pasa de largo e inicia tramo; si acaba
               de llegar a su destino, se completa su llegada como expreso
               (_llegada_del_despachado) y luego se atiende el andén
               (_atender_en_estacion: bajan, suben y sale hacia el siguiente);
            3. cada bus en tránsito avanza un tick de su tramo (Bus.avanzar_en_tramo);
               si lo completa, llega al andén siguiente y lo atenderá en el próximo tick;
            4. se evalúan las alertas de saturación (_evaluar_alertas), con el tick ya
               completo: después de las llegadas y de los abordajes;
            5. se guardan las estadísticas y corre el reloj.

        Invariante: cada bus tarda exactamente la duración de su tramo, en ticks.
        En el modo genérico todos los tramos duran 1 tick, así que cada bus sale y
        llega en el mismo tick: es exactamente el motor de la Fase 1.

        Deja en self.eventos lo ocurrido en cada bus que ATENDIÓ un andén (un
        expreso que pasa de largo no deja evento), para que la interfaz pueda
        animarlo. O(P*K + B + m log n).
        """
        # Los eventos son solo del tick actual: se vacían aunque esté en pausa
        self.eventos = ArregloDinamico()

        if self.en_pausa:
            return None

        self._generar_llegadas()

        for i in range(self.buses.tamano()):
            bus = self.buses.posicion(i)
            if bus.en_estacion():
                if bus.anden_destino is not None and bus.anden_destino != bus.parada_actual.id:
                    # Expreso (S8): pasa de largo por un andén intermedio, sin bajar
                    # ni subir a nadie. Su ColaCircular rota igual al llegar a cada
                    # andén, porque pasa por todos.
                    bus.iniciar_tramo(self.tramos.posicion(bus.parada_actual.id))
                else:
                    if bus.anden_destino is not None:
                        # El despachado llegó a su destino: desde ahora es un bus normal
                        self._llegada_del_despachado(bus)
                    self._atender_en_estacion(bus)
            bus.avanzar_en_tramo()

        self._evaluar_alertas()

        self._registrar_estadisticas()
        self.minuto += 1

    def avanzar_ticks(self, cantidad: int) -> None:
        """
        Avanza `cantidad` ticks seguidos (por ejemplo 90 = 15 minutos simulados), para
        saltar rápido al pico. Es exactamente lo mismo que llamar avanzar_tick() esa
        cantidad de veces. O(cantidad * costo de un tick).
        Lanza ValueError si cantidad no es un entero entre 1 y 1080 (3 horas).
        """
        if isinstance(cantidad, bool) or not isinstance(cantidad, int) or not (1 <= cantidad <= 1080):
            raise ValueError("La cantidad de ticks debe ser un entero entre 1 y 1080")
        for _ in range(cantidad):
            self.avanzar_tick()

    # ------------------------------------------------------------
    # Métodos del operador (públicos: los usa la API)
    # ------------------------------------------------------------

    def atender(self) -> Bus:
        """
        Botón "Atender" del operador: despacha un bus hacia el andén de la alerta
        válida más urgente y lo devuelve (§3.5.5).

        Saca alertas de la raíz del montículo hasta encontrar una válida
        (_alerta_valida); las viejas que salen antes se descartan para siempre.
        Eso es la invalidación perezosa: no se borran al publicarse una nueva,
        sino cuando llegan a la raíz.

        El tope se revisa ANTES de sacar nada: si se sacara la alerta válida y
        después fallara el despacho, esa alerta se perdería.

        Complejidad: O(B + P + d log n), con d = alertas descartadas. Amortizado:
        cada alerta se inserta una vez y sale como máximo una vez, así que en toda
        la simulación nunca se descartan más alertas de las que se publicaron.

        Lanza ValueError si la flota está en el tope o si no queda ninguna alerta
        válida (la API lo devolverá como un error 4xx).
        """
        if self.tope_flota is not None and self.buses.tamano() >= self.tope_flota:
            raise ValueError("Se alcanzó el tope máximo de la flota")

        en_camino = self._andenes_con_bus_en_camino()

        while not self.alertas.esta_vacio():
            alerta = self.alertas.extraer_raiz()
            if self._alerta_valida(alerta, en_camino):
                _, _, _, (id_anden, _) = alerta
                return self.despachar_bus(id_anden)

        raise ValueError("No hay alertas válidas para atender")

    def despachar_bus(self, id_anden: int) -> Bus:
        """
        Despacha un bus expreso y vacío hacia `id_anden` desde el portal de menor
        tiempo (S8) y lo devuelve. O(P).

        El bus nuevo:
            - toma el siguiente id libre y se agrega al final de la flota;
            - lleva anden_destino = id_anden: desde ya ese andén "tiene bus en
              camino" y no genera ni acepta alertas;
            - entra a la flota YA EN TRÁNSITO desde el portal (no aparece en el
              andén); si el destino es el mismo andén de salida, queda en estación.
        Se apila ACCION_DESPACHAR_BUS para poder deshacerlo (pieza D6).

        Lanza ValueError si no hay ruta real (sin portales no hay de dónde despachar),
        si id_anden no es un andén de la ruta o si la flota llegó a tope_flota.
        """
        if self.numero_ruta is None:
            raise ValueError("Solo se puede despachar con la ruta real (hace falta un portal)")
        if isinstance(id_anden, bool) or not isinstance(id_anden, int) or not (0 <= id_anden < self.paradas.tamano()):
            raise ValueError(f"El andén {id_anden} no existe")
        if self.tope_flota is not None and self.buses.tamano() >= self.tope_flota:
            raise ValueError("Se alcanzó el tope máximo de la flota")

        salida = self._portal_mas_cercano(id_anden)
        bus = self._crear_bus(self.buses.tamano(), salida)
        bus.anden_destino = id_anden
        # Transición 3 del punto único (§3.6): con bus en camino el andén deja
        # de estar pendiente en el árbol de segmentos
        self.sector.actualizar(id_anden, hoja_sector(id_anden, None))

        if salida != id_anden:
            bus.iniciar_tramo(self.tramos.posicion(salida))

        self.buses.agregaralfinal(bus)
        self.historial.apilar(ACCION_DESPACHAR_BUS)
        return bus

    def agregar_bus(self):
        """
        Agrega un bus a la flota. Arranca en la parada con más gente esperando.
        Devuelve el bus creado. O(P + B).
        """
        bus = self._crear_bus(self.buses.tamano(), self._id_parada_mas_llena())
        self.buses.agregaralfinal(bus)
        self.historial.apilar(ACCION_AGREGAR_BUS)
        return bus

    def pausar(self):
        """Detiene la simulación. Si ya estaba en pausa, no hace nada. O(1)."""
        if not self.en_pausa:
            self.en_pausa = True
            self.historial.apilar(ACCION_PAUSAR)

    def reanudar(self):
        """Reanuda la simulación. Si no estaba en pausa, no hace nada. O(1)."""
        if self.en_pausa:
            self.en_pausa = False
            self.historial.apilar(ACCION_REANUDAR)

    def deshacer(self):
        """
        Deshace la última acción del operador (la que está en el tope de la pila).

        Devuelve un texto para mostrar en pantalla, o None si no hay nada que
        deshacer. Reglas por acción:
            - ACCION_AGREGAR_BUS: quita el último bus solo si no lleva pasajeros
              a bordo; si lleva, rechaza y conserva la acción en la pila.
            - ACCION_DESPACHAR_BUS: quita el último bus despachado solo si va
              vacío; si ya llegó y subió pasajeros, rechaza y conserva la acción
              en la pila. Si aún tenía `anden_destino`, restablece la referencia
              de ese andén para que pueda volver a alertar si corresponde.
            - ACCION_PAUSAR / ACCION_REANUDAR: revierte el estado de pausa.

        O(1).
        """
        if self.historial.esta_vacio():
            return None

        accion = self.historial.ver_tope()

        if accion == ACCION_AGREGAR_BUS:
            ultimo = self.buses.posicion(self.buses.tamano() - 1)
            if ultimo.cantidad_pasajeros() > 0:
                return "No se puede deshacer: el último bus agregado lleva pasajeros a bordo"
            self.buses.borraralfinal()
            mensaje = "Se quitó el último bus agregado"
        elif accion == ACCION_PAUSAR:
            self.en_pausa = False
            mensaje = "Se reanudó la simulación"
        elif accion == ACCION_REANUDAR:
            self.en_pausa = True
            mensaje = "Se volvió a pausar la simulación"
        elif accion == ACCION_DESPACHAR_BUS:
            ultimo = self.buses.posicion(self.buses.tamano() - 1)
            if ultimo.cantidad_pasajeros() > 0:
                return "No se puede deshacer: el último bus despachado ya lleva pasajeros a bordo"
            anden_destino = ultimo.anden_destino
            self.buses.borraralfinal()
            if anden_destino is not None:
                self._restablecer_referencia(anden_destino)
            mensaje = "Se deshizo el último despacho"
        else:
            raise ValueError(f"Acción desconocida en el historial: {accion}")

        self.historial.desapilar()
        return mensaje

    # ------------------------------------------------------------
    # Consultas para la interfaz (públicas, solo lectura)
    # ------------------------------------------------------------
    def estado(self):
        """
        Foto del momento actual para dibujar en pantalla. Devuelve un diccionario con:
            minuto: ticks transcurridos (conserva el nombre de la Fase 1).
            hora: hora del día simulada, "HH:MM:SS" (None sin escenario).
            escenario: "manana", "tarde" o None.
            en_pausa: si la simulación está detenida.
            paradas: por cada una, id, nombre, esperando, prioritarios (cuántos de
                los que esperan son prioritarios), sentido ("B", "F" o None) y
                severidad (esperando / capacidad del bus).
            buses: por cada uno, id, parada (el andén donde está o del que salió),
                pasajeros, capacidad, ocupacion, servicio ("B28", "C17"... o None),
                en_transito, ticks_restantes y duracion_tramo (0 en estación) y
                siguiente_parada (id del andén hacia el que va o irá). Con esto la
                web dibuja el bus en el avance 1 - ticks_restantes / duracion_tramo
                del tramo entre parada y siguiente_parada, sin calcular nada más.
            eventos: lo ocurrido en el último tick en cada bus que estuvo en estación.
            andenes_pendientes: andenes saturados SIN bus en camino en toda la ruta,
                con consultar_todo() del árbol de segmentos en O(1).
            historial y ultima_accion: la Pila de operaciones, con tamano() y
                ver_tope() (O(1); None si está vacía), sin sacar nada de ella.
        Usa listas y diccionarios de Python solo para entregar datos a la
        interfaz; el estado real vive en nuestras estructuras. O(P + B).
        """
        paradas = []
        for i in range(self.paradas.tamano()):
            parada = self.paradas.posicion(i)
            paradas.append({
                "id": parada.id,
                "nombre": parada.nombre,
                "esperando": parada.esperando(),
                "prioritarios": parada.prioritarios_esperando,
                "sentido": parada.sentido,
                # Para colorear el andén en el mapa sin que el JS calcule nada
                "severidad": self._severidad(parada),
            })

        buses = []
        for i in range(self.buses.tamano()):
            bus = self.buses.posicion(i)
            buses.append({
                "id": bus.id,
                "parada": bus.parada_actual.id,
                "pasajeros": bus.cantidad_pasajeros(),
                "capacidad": bus.capacidad_maxima,
                "ocupacion": bus.ocupacion(),
                "servicio": bus.servicio(),
                "en_transito": not bus.en_estacion(),
                "ticks_restantes": bus.ticks_restantes,
                "duracion_tramo": bus.duracion_tramo,
                # Andén hacia el que va (o irá al salir). Se entrega el ID, no el
                # objeto Parada: la interfaz solo necesita números y textos.
                "siguiente_parada": (bus.parada_actual.id + 1) % self.paradas.tamano(),
                "expreso": bus.anden_destino is not None,
                "anden_destino": bus.anden_destino,
            })

        return {
            "minuto": self.minuto,
            "hora": self.hora_simulada(),
            "escenario": self.escenario,
            "en_pausa": self.en_pausa,
            "paradas": paradas,
            "buses": buses,
            "eventos": self.eventos.mostrar(),
            "andenes_pendientes": self.sector.consultar_todo()[2],
            "historial": self.historial.tamano(),
            "ultima_accion": self.historial.ver_tope(),
        }

    def reporte(self):
        """
        Resumen de lo ocurrido hasta ahora. Si nadie ha abordado o no ha pasado
        ningún tick, los promedios valen 0.0 (así no se divide entre cero). O(P + T),
        con T los ticks simulados.

        Devuelve un diccionario con: minuto (ticks transcurridos), pasajeros_generados,
        pasajeros_abordados, pasajeros_esperando, espera_promedio (en MINUTOS),
        ocupacion_promedio (0 a 1, promedio de todos los ticks) y buses.

        Las esperas se miden en ticks (Pasajero.tiempo_espera), así que se pasan a
        minutos con _ticks_a_minutos. Se convierte PRIMERO la suma (un entero) y
        después se divide: en el modo genérico (60 s por tick) entero * 60 / 60 da
        exactamente el mismo número, y el promedio queda idéntico al de la Fase 1.
        Al revés (dividir y luego convertir) podría cambiar la última cifra decimal,
        porque los números de punto flotante no son exactos.
        """
        generados = 0
        abordados = 0
        suma_espera = 0
        for i in range(self.paradas.tamano()):
            parada = self.paradas.posicion(i)
            generados += parada.total_llegados
            abordados += parada.total_abordados
            suma_espera += parada.suma_espera

        suma_espera_minutos = self._ticks_a_minutos(suma_espera)
        if abordados > 0:
            espera_promedio = suma_espera_minutos / abordados
        else:
            espera_promedio = 0.0

        if self.serie_ocupacion.tamano() > 0:
            suma = 0
            for i in range(self.serie_ocupacion.tamano()):
                suma += self.serie_ocupacion.posicion(i)
            ocupacion_promedio = suma / self.serie_ocupacion.tamano()
        else:
            ocupacion_promedio = 0.0

        return {
            "minuto": self.minuto,
            "pasajeros_generados": generados,
            "pasajeros_abordados": abordados,
            "pasajeros_esperando": self._total_esperando(),
            "espera_promedio": espera_promedio,
            "ocupacion_promedio": ocupacion_promedio,
            "buses": self.buses.tamano(),
        }

    def ruta(self) -> dict:
        """
        Geometría de la ruta, para que la web dibuje el mapa UNA vez al cargar. O(P).

        Devuelve un diccionario con:
            id ("B28-F28", "C17-H17"... o None), nombre, numero_ruta ("28" o None), escenario,
                segundos_por_tick, umbral_saturacion, porcentaje_flota;
            andenes: por cada uno id, nombre, sentido, servicio (su código, por ejemplo
                "C17"; None si el JSON no lo trae), lat, lon, tipo y es_portal;
            tramos: por cada uno desde, hasta, ticks y segundos (ticks * segundos_por_tick,
                es decir, lo que de verdad tarda en la simulación tras redondear a ticks).
        En el modo genérico lat, lon, tipo y sentido valen None.
        """
        P = self.paradas.tamano()
        andenes = []
        tramos = []
        for i in range(P):
            parada = self.paradas.posicion(i)
            andenes.append({
                "id": parada.id,
                "nombre": parada.nombre,
                "sentido": parada.sentido,
                "servicio": parada.servicio,
                "lat": parada.lat,
                "lon": parada.lon,
                "tipo": parada.tipo,
                "es_portal": parada.tipo in ("salida_portal", "llegada_portal"),
            })
            ticks = self.tramos.posicion(i)
            tramos.append({"desde": i, "hasta": (i + 1) % P, "ticks": ticks,
                           "segundos": ticks * self.segundos_por_tick})
        return {"id": self.id_ruta, "nombre": self.nombre_ruta,
                "numero_ruta": self.numero_ruta, "escenario": self.escenario,
                "segundos_por_tick": self.segundos_por_tick, "umbral_saturacion": UMBRAL_SATURACION,
                "porcentaje_flota": self.porcentaje_flota,
                "andenes": andenes, "tramos": tramos}

    def consultar_esperas(self, minimo: int, limite: int)-> dict:
        """
        ¿Quiénes esperaron `minimo` minutos o más, y dónde? Consulta el índice
        de esperas (AVL) de los pasajeros que ya abordaron.

        Parámetros:
            minimo: umbral en MINUTOS (entero >= 0). Se pasa a ticks por dentro.
            limite: cuántos registros individuales devolver como máximo (entero >= 0);
                evita mandar miles de registros a la web. El resumen sí cuenta a todos.

        Devuelve un diccionario con:
            minimo_minutos: el umbral pedido.
            total: cuántos pasajeros cumplen el umbral.
            resumen: una fila por parada, con cuántos prioritarios y normales
                cumplen el umbral y la peor espera allí (en minutos, o None).
            registros: hasta `limite` pasajeros, las PEORES esperas primero.

        Lanza ValueError si minimo o limite no son enteros >= 0 (True/False no cuentan).

        Complejidad: O(log n + k + P), con n = pasajeros en el árbol,
        k = los que cumplen el umbral (el resumen los recorre a todos) y P = paradas.
        """

        # Validación de datos (bool es un subtipo de int en Python: se excluye aparte)
        if isinstance(minimo, bool) or not isinstance(minimo, int) or minimo < 0:
            raise ValueError("El mínimo debe ser un entero mayor o igual que cero")
        if isinstance(limite, bool) or not isinstance(limite, int) or limite < 0:
            raise ValueError("El límite debe ser un entero mayor o igual que cero")

        # 1) El AVL entrega, en orden ASCENDENTE, todos los (clave, pasajero)
        #    con espera >= el umbral en ticks. O(log n + k).
        desde, hasta = self._limites_espera(self._minutos_a_ticks(minimo))
        candidatos = self.esperas.rango(desde, hasta)

        # 2) Acumuladores del resumen, indexados por id de parada
        #    (el id de cada parada es su posición, así que se llega en O(1)). O(P).
        prioritarios = ArregloDinamico()
        normales = ArregloDinamico()
        peor_espera = ArregloDinamico()
        for _ in range(self.paradas.tamano()):
            prioritarios.agregaralfinal(0)
            normales.agregaralfinal(0)
            peor_espera.agregaralfinal(None)

        # 3) Se recorre de atrás hacia adelante: así salen primero las PEORES
        #    esperas. Los primeros `limite` van a registros; todos van al resumen. O(k).
        registros = ArregloDinamico()
        for i in range(candidatos.tamano() - 1, -1, -1):
            clave, pasajero = candidatos.posicion(i)
            espera_ticks = clave[0]
            origen = pasajero.origen

            if pasajero.es_prioritario():
                prioritarios.cambiarposicion(origen, prioritarios.posicion(origen) + 1)
            else:
                normales.cambiarposicion(origen, normales.posicion(origen) + 1)

            # Como vamos de mayor a menor espera, el primero que aparece en
            # cada parada es su peor espera
            if peor_espera.posicion(origen) is None:
                peor_espera.cambiarposicion(origen, self._ticks_a_minutos(espera_ticks))

            if registros.tamano() < limite:
                registros.agregaralfinal({
                    "id": pasajero.id,
                    "origen": origen,
                    "destino": pasajero.destino,
                    "prioritario": pasajero.es_prioritario(),
                    "espera_minutos": self._ticks_a_minutos(espera_ticks),
                })

        # 4) Se arma el resumen. Las listas y diccionarios de Python solo se
        #    usan aquí, para entregar los datos a la interfaz (como en estado()).
        resumen = []
        for id_parada in range(self.paradas.tamano()):
            p = prioritarios.posicion(id_parada)
            n = normales.posicion(id_parada)
            resumen.append({
                "parada": id_parada,
                "nombre": self.paradas.posicion(id_parada).nombre,
                "prioritarios": p,
                "normales": n,
                "total": p + n,
                "peor_espera_minutos": peor_espera.posicion(id_parada),
            })

        return {
            "minimo_minutos": minimo,
            "total": candidatos.tamano(),
            "resumen": resumen,
            "registros": registros.mostrar(),
        }

    def hora_simulada(self) -> str | None:
        """
        Hora del día simulada, "HH:MM:SS": la hora de inicio del escenario más
        los ticks transcurridos por los segundos de cada tick. O(1).
        Ejemplo: mañana (05:30) con 10 s por tick, tras 6 ticks son las 05:31:00.
        Devuelve None si no hay escenario (los modos sin hora del día).
        """
        if self.hora_inicio is None:
            return None
        total = (self.hora_inicio + self.minuto * self.segundos_por_tick) % (24 * 3600)
        return f"{total // 3600:02d}:{total % 3600 // 60:02d}:{total % 60:02d}"
    
    def consultar_sector(self, id_desde: int, id_hasta: int) -> dict:
        """
        Panorama de un SECTOR del corredor (los andenes de id_desde a id_hasta, ambos
        incluidos y del mismo sentido): cuántos andenes están pendientes (saturados y
        sin bus en camino) y cuál es el más crítico. Consulta el árbol de segmentos
        en O(log P).

        La web ordena los dos ids antes de llamar (solo compara dos números).

        Devuelve un diccionario con desde, hasta, sentido, andenes_pendientes y
        mas_critico: None si no hay pendientes; si no, anden, nombre, sentido y
        severidad (la publicada).

        Lanza ValueError si un id no es un andén de la ruta, si los dos andenes son
        de sentidos distintos o si el rango está invertido (id_desde > id_hasta).
        """
        for valor in (id_desde, id_hasta):
            if isinstance(valor, bool) or not isinstance(valor, int) or not (0 <= valor < self.paradas.tamano()):
                raise ValueError(f"El andén {valor} no existe")
        desde, hasta = self.paradas.posicion(id_desde), self.paradas.posicion(id_hasta)
        if desde.sentido != hasta.sentido:
            raise ValueError("Los dos andenes del sector deben ser del mismo sentido")
        if id_desde > id_hasta:
            raise ValueError("Rango invertido: id_desde debe ser menor o igual que id_hasta")

        severidad, indice, pendientes = self.sector.consultar(id_desde, id_hasta)
        mas_critico = None
        if pendientes > 0:
            parada = self.paradas.posicion(indice)
            mas_critico = {"anden": indice, "nombre": parada.nombre,
                           "sentido": parada.sentido, "severidad": severidad}
        return {"desde": id_desde, "hasta": id_hasta, "sentido": desde.sentido,
                "andenes_pendientes": pendientes, "mas_critico": mas_critico}

    def alertas_urgentes(self, limite: int) -> list:
        """
        Devuelve las `limite` alertas válidas más urgentes sin atenderlas
        (lectura lógicamente pura, contexto_fase2.md §3.5.4).

        Un montículo solo deja ver la raíz, así que para conocer las k primeras
        hay que extraerlas una por una (descartando las viejas que salgan en el
        camino) y luego reinsertarlas. Se reinsertan exactamente las mismas
        tuplas, sin modificarlas, para que conserven su versión, su secuencia y
        su lugar original en el orden de desempate.

        Parámetros:
            limite: cantidad máxima de alertas a devolver (entero >= 0; bool no cuenta).

        Devuelve una lista de diccionarios en orden de urgencia, cada uno con:
            anden, nombre, sentido, severidad (la publicada, que es la que ordena
            el montículo), esperando (cantidad actual) y minutos_saturado.

        Lanza ValueError si `limite` no es un entero >= 0.

        Complejidad: O(B + P + (k + d) log n), con B = buses, P = paradas,
        k = alertas válidas devueltas (<= limite), d = alertas viejas descartadas
        y n = tamaño del montículo.
        """
        if isinstance(limite, bool) or not isinstance(limite, int) or limite < 0:
            raise ValueError("El límite debe ser un entero mayor o igual que cero")

        en_camino = self._andenes_con_bus_en_camino()
        validas = ArregloDinamico()

        while not self.alertas.esta_vacio() and validas.tamano() < limite:
            alerta = self.alertas.extraer_raiz()
            if self._alerta_valida(alerta, en_camino):
                validas.agregaralfinal(alerta)

        # Se reinsertan las mismas tuplas para dejar el montículo equivalente
        for i in range(validas.tamano()):
            self.alertas.insertar(validas.posicion(i))

        resultado = []
        for i in range(validas.tamano()):
            severidad, neg_tick_deteccion, _, (id_anden, _) = validas.posicion(i)
            parada = self.paradas.posicion(id_anden)
            tick_deteccion = -neg_tick_deteccion
            resultado.append({
                "anden": id_anden,
                "nombre": parada.nombre,
                "sentido": parada.sentido,
                "severidad": severidad,
                "esperando": parada.esperando(),
                "minutos_saturado": self._ticks_a_minutos(self.minuto - tick_deteccion),
            })

        return resultado

    # ------------------------------------------------------------
    # Red troncal (Fase 3): consultas sobre los grafos, listas para la API
    # ------------------------------------------------------------
    # Igual que ruta() o consultar_sector(), estos métodos son la "puerta de salida":
    # convierten lo que devuelve la Red (estructuras propias, segundos, INFINITO) en
    # diccionarios y listas con nombres y minutos. INFINITO se cambia por None porque la
    # JSONResponse de la API no acepta inf (E2.5, punto 8). Los ids son los de estación
    # de datos/red_troncal.json (0 a 139), no los andenes del FB28.

    def red(self) -> dict:
        """
        Geometría de la red troncal, para que la web dibuje el mapa UNA vez al cargar (como
        ruta() con el FB28). O(V + E) del grafo físico. Devuelve un diccionario con:
            escenario y num_estaciones;
            estaciones: por cada una id, nombre, lat, lon, zona, color (el de su zona) y es_portal;
            servicios: los ACTIVOS en el escenario, con id, codigo, nombre, color, color_texto y
                paradas (ids de estación en orden);
            tramos: las aristas del grafo físico (desde, hasta, segundos), leídas con vecinos().
        """
        red = self._red_troncal()
        estaciones = []
        for e in range(red.num_estaciones):
            lat, lon, zona, color, es_portal = red.dibujo_estacion(e)
            estaciones.append({"id": e, "nombre": red.nombre(e), "lat": lat, "lon": lon,
                               "zona": zona, "color": color, "es_portal": es_portal})
        servicios = []
        for i in range(red.activos.tamano()):
            s = red.activos.posicion(i)
            nombre, color, color_texto = red.dibujo_servicio(s)
            servicios.append({"id": s, "codigo": red.codigo(s), "nombre": nombre, "color": color,
                              "color_texto": color_texto, "paradas": red.paradas(s).mostrar()})
        tramos = []
        for u in range(red.num_estaciones):
            vecinos = red.grafo_fisico.vecinos(u)
            for j in range(vecinos.tamano()):
                v, segundos = vecinos.posicion(j)
                tramos.append({"desde": u, "hasta": v, "segundos": segundos})
        return {"escenario": red.escenario, "num_estaciones": red.num_estaciones,
                "estaciones": estaciones, "servicios": servicios, "tramos": tramos}

    def camino(self, origen: int, destino: int, criterio: str = "tiempo") -> dict:
        """
        Itinerario de una estación a otra de la red. criterio:
            "tiempo"       -> menor tiempo (Dijkstra en el grafo de servicios, Red.itinerario);
            "transbordos"  -> menos buses (BFS en el grafo de transbordos, Red.menos_buses).
        Devuelve un diccionario con origen y destino ({id, nombre}), criterio, minutos (None si
        no hay camino), buses, transbordos (buses - 1) y tramos: por cada bus, servicio (código),
        desde y hasta ({id, nombre}). O(largo del camino) si el origen ya tiene su árbol (D4).

        Lanza ValueError si una estación no existe o el criterio no es válido.
        """
        red = self._red_troncal()
        self._validar_estacion(red, origen)
        self._validar_estacion(red, destino)
        if criterio == "tiempo":
            segundos, tramos = red.itinerario(origen, destino)
        elif criterio == "transbordos":
            segundos, tramos = red.menos_buses(origen, destino)
        else:
            raise ValueError("criterio debe ser 'tiempo' o 'transbordos'")

        lista = []
        desde = origen
        while not tramos.esta_vacio():                 # Cola: los tramos salen en orden
            servicio, hasta = tramos.borrar()
            lista.append({"servicio": red.codigo(servicio),
                          "desde": self._estacion_red(red, desde),
                          "hasta": self._estacion_red(red, hasta)})
            desde = hasta                              # el siguiente bus sale donde bajó
        return {"origen": self._estacion_red(red, origen),
                "destino": self._estacion_red(red, destino),
                "criterio": criterio,
                "minutos": None if segundos == INFINITO else round(segundos / 60, 1),
                "buses": len(lista),
                "transbordos": max(len(lista) - 1, 0),
                "tramos": lista}

    def alcance(self, origen: int, paradas: int) -> dict:
        """
        Estaciones a 'paradas' tramos o menos de 'origen' (BFS con límite en el grafo
        físico, Red.alcance). Devuelve {origen, paradas, estaciones: [{id, nombre, tramos}]}.
        Cuenta tramos, no minutos. O(V + E).

        Lanza ValueError si la estación no existe o paradas no es un entero >= 0.
        """
        red = self._red_troncal()
        self._validar_estacion(red, origen)
        if isinstance(paradas, bool) or not isinstance(paradas, int) or paradas < 0:
            raise ValueError("paradas debe ser un entero mayor o igual a 0")
        alcanzadas = red.alcance(origen, paradas)
        estaciones = []
        for i in range(alcanzadas.tamano()):
            estacion, tramos = alcanzadas.posicion(i)
            estaciones.append({"id": estacion, "nombre": red.nombre(estacion), "tramos": tramos})
        return {"origen": self._estacion_red(red, origen), "paradas": paradas,
                "estaciones": estaciones}

    def buscar_estaciones(self, texto: str, limite: int = 10) -> list:
        """
        Estaciones cuyo nombre empieza por 'texto' (sin importar tildes ni mayúsculas),
        en orden alfabético y como máximo 'limite'. Usa el AVL de nombres (D6, Red.buscar).
        Devuelve [{id, nombre}]. O(log V + k).
        """
        red = self._red_troncal()
        ids = red.buscar(texto)
        return [self._estacion_red(red, ids.posicion(i)) for i in range(min(limite, ids.tamano()))]

    def _red_troncal(self) -> Red:
        """
        La red troncal del mismo escenario de la simulación ("manana" si no tiene uno).
        Se arma y se valida con DFS la PRIMERA vez (crear_red); después se reutiliza. O(1)
        desde la segunda llamada.
        """
        if self._red is None:
            self._red = crear_red(self.escenario if self.escenario is not None else "manana")
        return self._red

    def _validar_estacion(self, red: Red, estacion: int) -> None:
        """Lanza ValueError si 'estacion' no es un id de estación de la red. O(1)."""
        if isinstance(estacion, bool) or not isinstance(estacion, int) \
                or not (0 <= estacion < red.num_estaciones):
            raise ValueError(f"La estación {estacion} no existe en la red")

    def _estacion_red(self, red: Red, estacion: int) -> dict:
        """{id, nombre} de una estación de la red, para la API. O(1)."""
        return {"id": estacion, "nombre": red.nombre(estacion)}

    # ------------------------------------------------------------
    # Privados: construcción de la ruta y la flota
    # ------------------------------------------------------------
    def _crear_paradas(self, numero_paradas: int, tasa_llegada: float | None,
                       ruta: dict | None, datos_escenario: dict | None) -> None:
        """
        Llena self.paradas. O(P).

        - Modo genérico (ruta None): "Parada 1"…"Parada P", todas con la misma tasa y sin sentido.
        - Modo ruta real: un andén por posición del anillo, con el nombre de la estación y su
          sentido ("B" o "F"). Los andenes de LLEGADA de cada portal tienen tasa 0 (supuesto S12):
          ahí solo se baja la gente, porque nadie tiene un destino más adelante en ese sentido.
          Si hay escenario y tasa_llegada es None, cada andén recibe la probabilidad por sorteo
          que corresponde a sus pasajeros por hora (_probabilidad_por_intento).

        El diccionario de la ruta solo se LEE aquí; lo que queda guardado son objetos Parada
        dentro de nuestro ArregloDinamico.
        """
        if ruta is None:
            for i in range(numero_paradas):
                self.paradas.agregaralfinal(Parada(i, f"Parada {i+1}", tasa_llegada))
            return

        for anden in ruta["andenes"]:
            if anden["tipo"] == "llegada_portal":
                tasa = 0.0
            elif tasa_llegada is not None:
                tasa = tasa_llegada
            else:
                pasajeros_hora = datos_escenario["tasas_llegada"][anden["id"]]["pasajeros_por_hora"]
                tasa = self._probabilidad_por_intento(pasajeros_hora)
            # .get(): "servicio" es opcional en el JSON (si falta, el bus arma su código
            # con el sentido y el número de la ruta)
            self.paradas.agregaralfinal(Parada(anden["id"], anden["nombre"], tasa, anden["sentido"],
                                               anden["lat"], anden["lon"], anden["tipo"],
                                               anden.get("servicio")))

    def _probabilidad_por_intento(self, pasajeros_por_hora: float) -> float:
        """
        Pasa una tasa en pasajeros por hora a la probabilidad de cada sorteo. O(1).

        Pasajeros esperados por tick: pasajeros_por_hora * segundos_por_tick / 3600.
        Como cada tick hay intentos_llegada sorteos, cada uno tiene probabilidad
        (esperados por tick) / intentos_llegada, y el promedio de llegadas queda igual.
        Ejemplo: Portal Américas en la mañana, 1.682,8 pasajeros/h, con 10 s y 20
        sorteos: 4,67 por tick y 0,234 por sorteo.

        Lanza ValueError si da más de 1 (hay que subir intentos_llegada).
        """
        por_tick = pasajeros_por_hora * self.segundos_por_tick / 3600
        probabilidad = por_tick / self.intentos_llegada
        if probabilidad > 1:
            raise ValueError(f"Con {self.intentos_llegada} sorteos por tick no alcanza para "
                             f"{pasajeros_por_hora} pasajeros/h: aumente intentos_llegada")
        return probabilidad

    def _crear_tramos(self, numero_paradas: int, datos_escenario: dict | None) -> None:
        """
        Llena self.tramos con la duración en ticks de cada tramo. O(P).
        Sin escenario, todos duran 1 tick (el motor de la Fase 1). Con escenario, se
        pasan a ticks los segundos del JSON (_segundos_a_ticks).
        """
        for i in range(numero_paradas):
            if datos_escenario is None:
                self.tramos.agregaralfinal(1)
            else:
                self.tramos.agregaralfinal(self._segundos_a_ticks(datos_escenario["tramos"][i]["segundos"]))

    def _segundos_a_ticks(self, segundos: int) -> int:
        """
        Duración de un tramo en ticks: redondeo al entero más cercano (los ,5 hacia
        arriba), con mínimo 1 tick para que todo tramo tome tiempo. Solo con enteros:
        (2*segundos + spt) // (2*spt) es lo mismo que redondear segundos / spt. O(1).
        Ejemplos con 10 s: 70 s -> 7, 72 s -> 7, 75 s -> 8, 4 s -> 1.
        """
        spt = self.segundos_por_tick
        return max(1, (2 * segundos + spt) // (2 * spt))

    def _crear_flota(self, numero_buses: int, datos_escenario: dict | None) -> None:
        """
        Crea la flota inicial en self.buses. O(B * P).

        Sin escenario (modo genérico y ruta paso a paso): los buses se reparten a
        distancias parejas en POSICIONES del anillo, como en la Fase 1.

        Con escenario (pieza C4): se reparten como en la realidad.
            1. Por SENTIDO, en la misma proporción que flota_base_por_sentido (F7): con
               la flota base de la mañana son 34 en B y 12 en F. Con otra cantidad de
               buses se conserva la proporción, redondeando (útil para pruebas).
            2. Dentro de cada sentido, espaciados en el TIEMPO a lo largo del recorrido
               (de la salida del portal hasta el andén anterior a la llegada): si el
               recorrido dura T ticks y hay n buses, el bus k va k*T//n ticks adelante
               de la salida. Así quedan a intervalos parejos, como los programa
               TransMilenio, y no amontonados en los andenes con tramos cortos.
        Los buses del sentido B tienen los primeros ids y luego los del F.
        """
        P = self.paradas.tamano()
        if datos_escenario is None:
            for k in range(numero_buses):
                rotaciones = (k * P) // numero_buses
                self.buses.agregaralfinal(self._crear_bus(k, rotaciones))
            return

        por_sentido = datos_escenario["flota_base_por_sentido"]
        base = por_sentido["B"] + por_sentido["F"]
        # Proporción redondeada solo con enteros: numero_buses * B / base
        en_b = (2 * numero_buses * por_sentido["B"] + base) // (2 * base)
        en_f = numero_buses - en_b

        mitad = P // 2
        id_bus = 0
        for inicio, cantidad in ((0, en_b), (mitad, en_f)):
            # Duración del recorrido del sentido: sus tramos desde la salida del
            # portal (inicio) hasta llegar al portal del otro extremo (mitad - 1 tramos)
            recorrido = 0
            for j in range(inicio, inicio + mitad - 1):
                recorrido += self.tramos.posicion(j)
            for k in range(cantidad):
                desfase = (k * recorrido) // cantidad
                self.buses.agregaralfinal(self._crear_bus_en_recorrido(id_bus, inicio, desfase))
                id_bus += 1

    def _crear_bus_en_recorrido(self, id: int, inicio: int, desfase: int) -> Bus:
        """
        Crea un bus que va `desfase` ticks adelante del andén `inicio`. O(P).

        Se recorren los tramos desde `inicio` restando su duración hasta encontrar
        el tramo donde cae el desfase. Si cae justo en un andén, el bus arranca en
        estación ahí; si cae a mitad de un tramo, arranca EN TRÁNSITO, con los ticks
        que le faltan para llegar al andén siguiente.
        Ejemplo: tramos de 42, 33 y 30 ticks y desfase 50: pasa el primero (quedan 8)
        y arranca a 8 ticks de haber salido del segundo andén, con 33 - 8 = 25 restantes.
        """
        anden = inicio
        while desfase >= self.tramos.posicion(anden):
            desfase -= self.tramos.posicion(anden)
            anden += 1

        bus = self._crear_bus(id, anden)
        if desfase > 0:
            duracion = self.tramos.posicion(anden)
            bus.iniciar_tramo(duracion, duracion - desfase)
        return bus

    def _crear_bus(self, id: int, rotaciones: int) -> Bus:
        """
        Crea un bus con SU PROPIA ruta (una ColaCircular nueva con todas las
        paradas en orden), rotada para que arranque en la parada indicada.
        La rotación se hace antes de crear el bus porque este toma su parada
        inicial del frente de la ruta. O(P).
        """
        
        ruta_bus = ColaCircular()
        for i in range(self.paradas.tamano()):
            ruta_bus.encolar(self.paradas.posicion(i))
        
        for _ in range(rotaciones):
            ruta_bus.siguiente()
        
        return Bus(id, ruta_bus, self.capacidad_bus, self.numero_ruta)

    # ------------------------------------------------------------
    # Privados: motor (llegadas, destinos y abordaje)
    # ------------------------------------------------------------

    def _generar_llegadas(self)-> None:
        """
        En cada parada se hacen intentos_llegada sorteos; en cada uno, con
        probabilidad tasa_llegada, llega un pasajero nuevo. Así llegan entre 0 y K
        pasajeros por parada (K = intentos_llegada). O(P * K).

        El destino lo elige _elegir_destino(parada), según el modo:
            - genérico (Fase 1): cualquier OTRA parada, todas igual de probables;
            - ruta real (supuesto S13): solo un andén que quede ADELANTE en el mismo
              sentido, hasta el portal de llegada. Nadie "da la vuelta" dentro del bus.

        En el modo genérico los llamados al generador aleatorio son exactamente los
        mismos y en el mismo orden que antes (y, con K = 1, que antes de agregar
        intentos_llegada), así una simulación con semilla no cambia.

        Los andenes de llegada de los portales tienen tasa 0 (S12): el sorteo nunca
        acierta y no hace falta elegir un destino que no existe.
        """
        for i in range(self.paradas.tamano()):
            parada = self.paradas.posicion(i)
            for _ in range(self.intentos_llegada):
                if self._aleatorio.random() < parada.tasa_llegada:
                    destino = self._elegir_destino(parada)

                    if self._aleatorio.random() < self.probabilidad_prioritario:
                        prioridad = PRIORIDAD_ALTA
                    else:
                        prioridad = PRIORIDAD_NORMAL

                    pasajero = Pasajero(self._proximo_id, parada.id, destino, prioridad, self.minuto)

                    self._proximo_id += 1
                    parada.recibir(pasajero)

    def _elegir_destino(self, parada: Parada) -> int:
        """
        Elige al azar el destino de un pasajero que llega a `parada`. O(1).

        Modo genérico (parada sin sentido): cualquier otra parada, todas igual de
        probables. Se sortea entre 0 y n-2 y se salta el lugar del origen.

        Modo ruta real: los destinos válidos son las posiciones parada.id + 1 hasta
        el fin de su sentido (12 en B y 25 en F con el FB28). Hay
        fin - parada.id opciones; se sortea entre 0 y esa cantidad - 1 y se suma
        parada.id + 1. Ejemplo: Banderas en B es la posición 2; fin = 12, hay 10
        opciones y el destino queda entre 3 y 12.

        Lanza ValueError si se pide un destino desde un andén de llegada (no hay
        ninguno adelante); con S12 no ocurre, porque ahí la tasa es 0.
        """
        if parada.sentido is None:
            destino = self._aleatorio.randrange(self.paradas.tamano() - 1)
            if destino >= parada.id:
                destino += 1
            return destino

        opciones = self._fin_de_sentido(parada) - parada.id
        if opciones < 1:
            raise ValueError(f"El andén {parada.id} es el último de su sentido: no hay destino adelante")
        return parada.id + 1 + self._aleatorio.randrange(opciones)

    def _fin_de_sentido(self, parada: Parada)->int:
        """
        Posición del último andén del sentido de `parada` (el portal de llegada). O(1).

        La ruta tiene 2N andenes: 0..N-1 son del sentido B y N..2N-1 del F
        (contexto_fase2.md §3.3.1). Con el FB28 (N = 13): 12 para B y 25 para F.
        Solo se usa en el modo ruta real.
        """
        mitad = self.paradas.tamano() // 2
        
        if parada.id < mitad:
            return mitad - 1
        
        return self.paradas.tamano()- 1

    def _atender_en_estacion(self, bus: Bus) -> None:
        """
        Un bus detenido en su andén: bajan los que llegaron a su destino (así se
        libera cupo), suben los que caben, se registran en el índice de esperas
        y el bus sale hacia el andén siguiente. Deja un evento para la interfaz.
        O(a + m log n), con a = pasajeros a bordo y m = los que suben.
        """
        parada = bus.parada_actual

        bajaron = bus.bajar_en(parada.id)

        # Se toman las medidas justo antes de abordar, para poder animar
        # cómo se llena el bus
        esperando_antes = parada.esperando()
        prioritarios_antes = parada.prioritarios_esperando
        cupos_antes = bus.cupos_libres()

        abordaron = parada.abordar(bus, self.minuto)

        # Índice de esperas (AVL): cada pasajero que acaba de subir entra
        # con su clave (espera, id). Se guarda la referencia al Pasajero,
        # no una copia. O(m log n): m = los que subieron, n = los del árbol.
        for j in range(abordaron.tamano()):
            pasajero = abordaron.posicion(j)
            self.esperas.insertar(self._clave_espera(pasajero), pasajero)

        # El bus sale hacia el andén siguiente del anillo. Como el id de cada
        # parada es su posición, el siguiente es (id + 1) % P, el mismo al que
        # llegará cuando su ColaCircular rote.
        siguiente = self.paradas.posicion((parada.id + 1) % self.paradas.tamano())
        bus.iniciar_tramo(self.tramos.posicion(parada.id))

        # Cambio de servicio (B28 <-> F28): el andén hacia el que sale es de otro
        # sentido. En el modo genérico ambos sentidos son None, así que da False.
        cambio_servicio = siguiente.sentido != parada.sentido

        self.eventos.agregaralfinal({
            "bus": bus.id,
            "parada": parada.id,
            "bajaron": bajaron,
            "esperando_antes": esperando_antes,
            "prioritarios_antes": prioritarios_antes,
            "cupos_antes": cupos_antes,
            "subieron": abordaron.tamano(),
            "prioritarios_subieron": prioritarios_antes - parada.prioritarios_esperando,
            "esperando_despues": parada.esperando(),
            "a_bordo": bus.cantidad_pasajeros(),
            "siguiente_parada": siguiente.id,
            "cambio_servicio": cambio_servicio,
        })

    # ------------------------------------------------------------
    # Privados: cola de alertas (montículo de máximos) y despacho
    # ------------------------------------------------------------

    def _severidad(self, parada: Parada)->float:
        """
        Qué tan saturado está un andén: personas esperando / capacidad del bus (S7). O(1).
        1.0 = justo lo que cabe en un bus vacío; 1.9 = casi dos buses de gente.
        """
        return parada.esperando() / self.capacidad_bus

    def _andenes_con_bus_en_camino(self)->ArregloDinamico:
        """
        ArregloDinamico de True/False, uno por andén: True si algún bus despachado
        va hacia él (bus.anden_destino). O(B + P).

        No hay una bandera aparte por andén: la única fuente de verdad es
        bus.anden_destino, y este método la resume recorriendo la flota UNA vez.
        En la evaluación de alertas se calcula una sola vez por tick y se reutiliza
        para todos los andenes (O(B + P) por tick, no O(B * P)).

        Si un anden_destino no existiera, cambiarposicion lanza IndexError: es mejor
        que falle a que se ignore en silencio un error de programación.
        """
        andenes = ArregloDinamico()
        for _ in range(self.paradas.tamano()):
            andenes.agregaralfinal(False)

        for i in range(self.buses.tamano()):
            bus = self.buses.posicion(i)
            if bus.anden_destino is not None:
                andenes.cambiarposicion(bus.anden_destino, True)

        return andenes

    def _evaluar_alertas(self) -> None:
        """
        Evalúa cada andén al final del tick y publica o republica su alerta
        cuando corresponde (contexto_fase2.md §3.5.4):
            - con bus en camino: no se hace nada (ya está siendo atendido);
            - no saturado (severidad < UMBRAL_SATURACION): se restablece la
              referencia (sin última publicada ni tick de detección), así una
              saturación posterior empieza de cero;
            - saturado: si es la primera vez se anota el tick de detección; se
              publica la primera alerta al cruzar el umbral, y después una nueva
              cada vez que la severidad cambie CAMBIO_MINIMO (20 %) o más respecto
              a la última publicada, subiendo O bajando (regla simétrica).
        La división nunca es entre 0: una última publicada siempre es >= umbral > 0.
        La comparación usa TOLERANCIA para que un cambio de justo el 20 % sí publique.

        O(B + P + a log n): B + P al calcular una sola vez los andenes con bus en
        camino, P andenes evaluados y a = alertas publicadas en este tick.
        """
        en_camino = self._andenes_con_bus_en_camino()
      
        for i in range(en_camino.tamano()):
            if en_camino.posicion(i):
                continue
            
            parada = self.paradas.posicion(i)
            sev = self._severidad(parada)
            
            if sev < UMBRAL_SATURACION:
                self._restablecer_referencia(i)
            else:
                if self._tick_deteccion.posicion(i) is None:
                    self._tick_deteccion.cambiarposicion(i, self.minuto)
                
                ultima = self._ultima_publicada.posicion(i)
                if ultima is None or abs(sev - ultima) / ultima >= CAMBIO_MINIMO - TOLERANCIA:
                    self._publicar_alerta(i, sev)

    def _publicar_alerta(self, id_anden: int, severidad:float)->None:
        """
        Publica una nueva versión de alerta de saturación para `id_anden` en
        `self.alertas` (montículo de máximos). O(log n), con n = alertas en el montículo.

        La versión sube en 1: desde ahora solo vale esta alerta del andén. Las
        anteriores NO se borran del montículo (no se puede borrar del medio de un
        montículo en O(log n)): quedan viejas y se descartan cuando se extraen
        (invalidación perezosa).

        Tupla: (severidad, -tick_deteccion, -secuencia, (id_anden, version)).
        Python la compara posición por posición: gana la severidad mayor; si
        empatan, la saturación más antigua (al negar el tick, la más antigua queda
        mayor); y la secuencia, que nunca se repite, decide el resto, así que nunca
        se llega a comparar (id_anden, version).
        """
        version = self._version_alerta.posicion(id_anden) + 1
        self._version_alerta.cambiarposicion(id_anden, version)
        
        self._secuencia += 1
        tick_deteccion = self._tick_deteccion.posicion(id_anden)
        
        alerta = (severidad, -tick_deteccion, -self._secuencia, (id_anden, version))
        self.alertas.insertar(alerta)
        
        self._ultima_publicada.cambiarposicion(id_anden, severidad)
        self.sector.actualizar(id_anden, hoja_sector(id_anden, severidad))

    def _alerta_valida(self, alerta: tuple, en_camino: ArregloDinamico) -> bool:
        """
        ¿Sigue valiendo una alerta que salió del montículo? (§3.5.4). O(1).

        Vale solo si se cumplen las tres condiciones:
            1. su versión es la actual del andén (si no, se publicó una más nueva);
            2. el andén tiene bus en camino: NO (ya se está atendiendo);
            3. el andén sigue saturado AHORA (pudo bajar desde que se publicó).
        en_camino es el arreglo de _andenes_con_bus_en_camino(), calculado una vez.
        """
        _, _, _, (id_anden, version) = alerta

        if version != self._version_alerta.posicion(id_anden):
            return False

        if en_camino.posicion(id_anden):
            return False

        parada = self.paradas.posicion(id_anden)
        return self._severidad(parada) >= UMBRAL_SATURACION

    def _portal_mas_cercano(self, id_anden: int) -> int:
        """
        Posición del andén de SALIDA de portal desde el que se llega más rápido a
        id_anden (§3.5.5). O(P).

        Las salidas son la posición 0 (Portal Américas) y P // 2 (Portal Norte).
        Para cada una se suman los ticks de los tramos recorriendo el anillo hasta
        id_anden, y gana la de menor tiempo (la primera si empatan). Así, a un andén
        del sentido B se llega desde Portal Américas, sin un "if" por sentido: la
        regla sirve igual con más portales en la Fase 3.
        """
        num_paradas = self.paradas.tamano()
        salidas = (0, num_paradas // 2)

        mejor_salida = salidas[0]
        menor_tiempo = None

        for salida in salidas:
            tiempo = 0
            actual = salida
            while actual != id_anden:
                tiempo += self.tramos.posicion(actual)
                actual = (actual + 1) % num_paradas

            if menor_tiempo is None or tiempo < menor_tiempo:
                menor_tiempo = tiempo
                mejor_salida = salida

        return mejor_salida

    def _llegada_del_despachado(self, bus: Bus) -> None:
        """
        Finaliza el modo expreso de `bus` al llegar a su andén de destino
        (§3.5.5). O(1).

        Limpia `bus.anden_destino` para que continúe como bus regular y
        restablece `_ultima_publicada` y `_tick_deteccion` de ese andén a
        `None`, de modo que si continúa saturado tras el abordaje se inicie
        una saturación nueva con su propio tick de detección.
        """
        anden = bus.anden_destino
        bus.anden_destino = None
        if anden is not None:
            self._restablecer_referencia(anden)

    def _restablecer_referencia(self, id_anden: int) -> None:
        """
        Restablece `_ultima_publicada` y `_tick_deteccion` de `id_anden` a
        `None` (§3.5.4–§3.5.5). O(1).

        Se usa al salir de saturación, al llegar un bus despachado a su destino
        y al deshacer un despacho aún en camino, para que si el andén sigue
        saturado o vuelve a saturarse inicie una saturación nueva con su propio
        tick de detección.
        """
        self._ultima_publicada.cambiarposicion(id_anden, None)
        self._tick_deteccion.cambiarposicion(id_anden, None)
        self.sector.actualizar(id_anden, hoja_sector(id_anden, None))

    # ------------------------------------------------------------
    # Privados: índice de esperas (AVL) y unidades
    # ------------------------------------------------------------

    def _clave_espera(self, pasajero: Pasajero)-> tuple:
        """
        Arma la clave del pasajero en el índice de esperas (AVL): (espera, id). O(1).

        La espera sola se repite mucho (muchos esperan 2 o 3 ticks) y el AVL
        reemplaza el valor cuando una clave se repite; el id, que es único,
        desempata y evita perder pasajeros. Python compara las tuplas posición
        por posición: primero la espera y, si empatan, el id.
        Solo tiene sentido para pasajeros que ya abordaron (si no, la espera es None).
        """
        return (pasajero.tiempo_espera(), pasajero.id)

    def _limites_espera(self, minimo_ticks: int)-> tuple:
        """
        Límites del rango del AVL para "esperó minimo_ticks o más". O(1).

        Desde (minimo_ticks, -inf): queda antes que cualquier (minimo_ticks, id).
        Hasta (inf, inf): queda después de cualquier clave (espera, id).
        Python compara int con float sin problema y las tuplas posición por posición.
        """
        return ((minimo_ticks, -TOPE), (TOPE, TOPE))

    def _minutos_a_ticks(self, minutos: int)->int:
        """
        Cuántos ticks hay que esperar, como mínimo, para completar `minutos`. O(1).

        Es el techo de minutos*60 / segundos_por_tick, calculado solo con
        enteros (sumar divisor - 1 antes de dividir redondea hacia arriba).
        Ejemplo: con 45 s por tick, 1 minuto = 60 s pide 2 ticks (90 s),
        porque 1 tick (45 s) se queda corto. La equivalencia es exacta.
        """
        return (minutos*60 + self.segundos_por_tick - 1) // self.segundos_por_tick

    def _ticks_a_minutos(self, ticks: int)-> float:
        """Pasa ticks a minutos para mostrar al usuario (puede tener decimales). O(1)."""
        return ticks * self.segundos_por_tick / 60

    # ------------------------------------------------------------
    # Privados: estadísticas
    # ------------------------------------------------------------

    def _registrar_estadisticas(self) -> None:
        """Guarda una muestra por tick para las gráficas. O(P + B)."""
        self.serie_esperando.agregaralfinal(self._total_esperando())
        self.serie_ocupacion.agregaralfinal(self._ocupacion_actual())

    def _total_esperando(self):
        """Pasajeros esperando en todas las paradas. O(P)."""
        total = 0
        for i in range(self.paradas.tamano()):
            total += self.paradas.posicion(i).esperando()
        return total

    def _ocupacion_actual(self)-> float:
        """Ocupación promedio de la flota en este momento (0 a 1). O(B)."""
        suma = 0
        for i in range(self.buses.tamano()):
            suma += self.buses.posicion(i).ocupacion()
        return suma / self.buses.tamano()

    def _id_parada_mas_llena(self) -> int:
        """Devuelve el id de la parada con más pasajeros esperando (la primera si hay empate). O(P)."""
        id_mas_llena = 0
        for i in range(1, self.paradas.tamano()):
            if self.paradas.posicion(i).esperando() > self.paradas.posicion(id_mas_llena).esperando():
                id_mas_llena = i

        return id_mas_llena
