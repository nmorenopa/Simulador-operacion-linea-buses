from estructuras.arreglo_dinamico import ArregloDinamico
from estructuras.cola_circular import ColaCircular
from simulador.pasajero import Pasajero


class Bus:
    """
    Bus que recorre una ruta circular, y sube y baja pasajeros.

    Cada bus tiene SU PROPIA ColaCircular, con las mismas paradas (las mismas
    referencias a objetos Parada) que los demás. El frente de esa cola es la
    parada donde está el bus, y avanzar es rotar la cola.

    Motor por tiempos (bloque C): en cada momento el bus está EN ESTACIÓN
    (ticks_restantes == 0: puede bajar y subir gente en parada_actual) o EN
    TRÁNSITO hacia el andén siguiente (ticks_restantes > 0). Mientras va en
    tránsito, parada_actual es el andén del que SALIÓ; la cola circular solo
    rota cuando el bus LLEGA al andén siguiente.

    Atributos:
        id: identificador del bus.
        ruta: ColaCircular de paradas propia de este bus.
        capacidad_maxima: cuántos pasajeros caben a bordo.
        pasajeros: ArregloDinamico con los pasajeros que van a bordo.
        parada_actual: la Parada donde está el bus.
        total_transportados: pasajeros que ya llegaron a su destino y bajaron.
        numero_ruta: número de la ruta real ("28" en el FB28), o None en el modo
            genérico. Junto con el sentido del andén arma el servicio (ver servicio()).
        ticks_restantes: ticks que le faltan para llegar al andén siguiente
            (0 = en estación).
        duracion_tramo: duración en ticks del tramo que está recorriendo
            (0 si está en estación). La web calcula el avance como
            1 - ticks_restantes / duracion_tramo.
        anden_destino: id del andén hacia el que va un bus DESPACHADO por el
            operador (bloque D), o None si es un bus normal o si ya llegó. Es la
            única fuente de verdad de "este andén tiene un bus en camino".
    """

    def __init__(self, id: int, ruta: ColaCircular, capacidad_maxima: int, numero_ruta: str | None = None)-> None:
        """
        Crea un bus vacío, ubicado en el frente de su ruta. O(1).

        numero_ruta es opcional y va al final para no cambiar las llamadas que ya
        existen: solo se usa con la ruta real de TransMilenio (por ejemplo, "28").

        Si se quiere separar los buses en la línea, hay que rotar la ruta
        (ruta.siguiente()) ANTES de crear el bus, porque la parada inicial
        se toma del frente en este momento.

        Lanza ValueError si la capacidad no es positiva o si la ruta está vacía.
        """
        if capacidad_maxima <= 0:
            raise ValueError("La capacidad debe ser mayor que 0")
        if ruta.esta_vacio():
            raise ValueError("La ruta no puede estar vacía")

        self.id = id
        self.ruta: ColaCircular = ruta
        self.capacidad_maxima: int = capacidad_maxima
        self.pasajeros = ArregloDinamico()
        self.parada_actual = self.ruta.frente()
        self.total_transportados: int = 0
        self.numero_ruta = numero_ruta
        # Todo bus nace EN ESTACIÓN, en el frente de su ruta
        self.ticks_restantes: int = 0
        self.duracion_tramo: int = 0
        # Ningún bus nace despachado; despachar_bus() lo fija (bloque D)
        self.anden_destino: int | None = None

    def cantidad_pasajeros(self)->int:
        """Devuelve cuántos pasajeros van a bordo. O(1)."""
        return self.pasajeros.tamano()

    def cupos_libres(self)-> int:
        """Devuelve cuántos pasajeros más caben. O(1)."""
        return self.capacidad_maxima - self.pasajeros.tamano()

    def ocupacion(self)-> float:
        """Devuelve la ocupación como fracción entre 0 y 1 (pasajeros / capacidad). O(1)."""
        return self.pasajeros.tamano() / self.capacidad_maxima

    def subir(self, pasajero: Pasajero)-> None:
        """
        Sube un pasajero al bus. Lanza ValueError si el bus está lleno
        (quien llama debe revisar cupos_libres() antes). O(1) amortizado.
        """
        if self.cupos_libres() <= 0:
            raise ValueError("El bus esta lleno")
        self.pasajeros.agregaralfinal(pasajero)

    def bajar_en(self, id_parada: int)-> int:
        """
        Baja a todos los pasajeros cuyo destino es la parada dada y suma
        cuántos bajaron a total_transportados. Devuelve cuántos bajaron.

        Se recorre de atrás hacia adelante para que borrar un elemento no
        corra los índices de los que faltan por revisar.
        O(n²) en el peor caso: cada borrado desplaza elementos.
        """
        bajaron = 0
        for i in range(self.pasajeros.tamano() - 1, -1, -1):
            if self.pasajeros.posicion(i).destino == id_parada:
                self.pasajeros.borrarposicion(i)
                bajaron += 1
        self.total_transportados += bajaron
        return bajaron

    def avanzar(self)-> None:
        """
        Mueve el bus a la siguiente parada de su ruta (rota la cola circular
        y actualiza parada_actual). O(1).
        """
        self.parada_actual = self.ruta.siguiente()

    def en_estacion(self)-> bool:
        """True si el bus está detenido en parada_actual (no va en tránsito). O(1)."""
        return self.ticks_restantes == 0

    def iniciar_tramo(self, duracion: int, restantes: int | None = None)-> None:
        """
        El bus sale de parada_actual hacia el andén siguiente; tardará
        `duracion` ticks en llegar. O(1).

        restantes es opcional: solo se usa al crear la flota, para que un bus
        arranque A MITAD de un tramo (por ejemplo, duracion 27 y restantes 10:
        ya recorrió 17 ticks). Por defecto es la duración completa.

        Lanza ValueError si la duración no es un entero >= 1, si restantes no
        está entre 1 y la duración, o si el bus ya va en tránsito (no puede salir
        de un andén en el que no está).
        """
        if isinstance(duracion, bool) or not isinstance(duracion, int) or duracion < 1:
            raise ValueError("La duración del tramo debe ser un entero mayor o igual a 1")
        if restantes is None:
            restantes = duracion
        if isinstance(restantes, bool) or not isinstance(restantes, int) or not (1 <= restantes <= duracion):
            raise ValueError("Los ticks restantes deben ser un entero entre 1 y la duración")
        if not self.en_estacion():
            raise ValueError("El bus ya va en tránsito")
        self.duracion_tramo = duracion
        self.ticks_restantes = restantes

    def avanzar_en_tramo(self)-> bool:
        """
        Pasa un tick del viaje. Si con eso completa el tramo, LLEGA al andén
        siguiente: rota su ColaCircular (avanzar()) y queda en estación.

        Devuelve True si llegó en este tick. Si ya estaba en estación, no hace
        nada y devuelve False. O(1).
        """
        if self.en_estacion():
            return False
        self.ticks_restantes -= 1
        if self.ticks_restantes == 0:
            self.duracion_tramo = 0
            self.avanzar()
            return True
        return False

    def servicio(self)-> str | None:
        """
        Servicio que presta el bus en este momento: el del andén donde está. O(1).

        Si el andén trae su código (Parada.servicio, Fase 3), es ese: así un bus de la
        C17/H17 dice "C17" o "H17". Si no, se arma con el sentido del andén y el número
        de la ruta ("B" + "28" = "B28"), como en la Fase 2.

        Mientras va en tránsito, es el servicio del andén del que salió: en el
        retorno dentro del portal, el bus pasa a F28 (o a B28) al LLEGAR al andén
        de salida del otro sentido.

        La letra NO se guarda en el bus: se deduce de parada_actual. Así hay una
        sola fuente de verdad y nunca queda desincronizada con la posición
        (por ejemplo, al girar en el portal, deshacer o reiniciar).

        Devuelve None en el modo genérico (sin número de ruta o sin sentido).
        """
        if self.parada_actual.servicio is not None:
            return self.parada_actual.servicio
        if (self.numero_ruta is None) or (self.parada_actual.sentido is None):
            return None
        
        return f"{self.parada_actual.sentido}{self.numero_ruta}"