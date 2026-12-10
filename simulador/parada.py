from estructuras.cola_prioridad import ColaPrioridad
from estructuras.arreglo_dinamico import ArregloDinamico
from simulador.pasajero import Pasajero, NIVELES_PRIORIDAD
from simulador.bus import Bus

# Sentidos de la ruta FB28 (contexto_fase2.md §3.3.1): "B" va hacia Portal Norte (B28)
# y "F" hacia Portal Américas (F28). La letra del bus se deduce del sentido del andén.
SENTIDOS = ("B", "F")


class Parada:
    """
    Parada de la línea: guarda la fila de pasajeros que esperan y organiza
    quién sube cuando llega un bus.

    La fila es una ColaPrioridad: cada pasajero queda organizado por prioridad
    en el momento en que LLEGA a la parada. Así, al abordar, los prioritarios
    suben primero y, entre iguales, se respeta el orden de llegada (FIFO).

    La Parada no importa Bus: solo usa bus.cupos_libres() y bus.subir().
    La Parada tampoco crea pasajeros; eso lo hace el Simulador.

    Atributos:
        id: identificador de la parada (su posición en la ruta).
        nombre: nombre para mostrar.
        sentido: "B" o "F" si la parada es un andén de la ruta real (estación + sentido);
            None en el modo genérico de la Fase 1 (paradas sin sentido).
        lat, lon: coordenadas de la estación (grados decimales), para el mapa; None
            en el modo genérico.
        tipo: "salida_portal", "intermedio" o "llegada_portal" en la ruta real; None
            en el modo genérico.
        servicio: código del servicio que sale de este andén ("B28", "C17", "2"...), tal
            como viene en el JSON de la ruta; None en el modo genérico. Con él, un bus de
            cualquier ruta muestra su código real (ver Bus.servicio()).
        tasa_llegada: probabilidad (entre 0 y 1) de que llegue un pasajero cada minuto.
        fila: ColaPrioridad con los pasajeros que esperan, ordenados por prioridad.
        total_llegados: pasajeros que han llegado a esta parada.
        total_abordados: pasajeros que han subido a un bus aquí.
        suma_espera: suma de los minutos de espera de quienes ya abordaron
        (sirve para calcular la espera promedio).
        prioritarios_esperando: cuántos de los que esperan en la fila son prioritarios
        (la interfaz lo usa para dibujar la fila sin recorrerla).
    """

    def __init__(self, id: int, nombre: str, tasa_llegada: float, sentido: str | None = None,
                 lat: float | None = None, lon: float | None = None, tipo: str | None = None,
                 servicio: str | None = None)->None:
        """
        Crea una parada sin pasajeros. O(1).

        sentido, lat, lon, tipo y servicio son opcionales y van al final para no cambiar
        las llamadas que ya existen: solo los usa la ruta real.

        Lanza ValueError si la tasa de llegada no está entre 0 y 1 o si el
        sentido no es "B", "F" ni None.
        """
        if not 0 <= tasa_llegada <= 1:
            raise ValueError("La tasa de llegada debe estar entre 0 y 1")
        if sentido is not None and sentido not in SENTIDOS:
            raise ValueError("El sentido debe ser 'B', 'F' o None")

        self.id = id
        self.nombre = nombre
        self.sentido = sentido
        self.lat = lat
        self.lon = lon
        self.tipo = tipo
        self.servicio = servicio
        self.tasa_llegada = tasa_llegada
        self.fila = ColaPrioridad(NIVELES_PRIORIDAD)

        self.total_llegados = 0
        self.total_abordados = 0
        self.suma_espera = 0
        self.prioritarios_esperando = 0

    def recibir(self, pasajero: Pasajero)-> None:
        """Pone al pasajero en la fila según su prioridad (al final de su nivel) y suma a los contadores de llegados y prioritarios. O(1)."""
        self.fila.encolar(pasajero, pasajero.prioridad)

        if pasajero.es_prioritario():
            self.prioritarios_esperando += 1

        self.total_llegados += 1

    def esperando(self)-> int:
        """Devuelve cuántos pasajeros hay en la fila. O(1)."""
        return self.fila.tamano()

    def abordar(self, bus: Bus, minuto: int)-> ArregloDinamico:
        """
        Sube pasajeros al bus mientras tenga cupo: primero los prioritarios y,
        entre iguales, los que llegaron antes. Los que no caben siguen en la fila.

        Como la fila ya está ordenada por prioridad desde que cada pasajero llegó,
        basta con desencolar mientras haya cupo (se anota su minuto de abordaje
        y su espera).

        Devuelve un ArregloDinamico con los pasajeros que subieron, en el orden
        en que subieron (el Simulador los usa para llenar el índice de esperas;
        la Parada no conoce ese índice). O(m), con m = pasajeros que suben:
        cada desencolar es O(k), k (niveles de prioridad) es fijo, y cada
        agregaralfinal es O(1) amortizado.
        """
        subieron = ArregloDinamico()
        while bus.cupos_libres() > 0 and not self.fila.esta_vacio():
            pasajero = self.fila.desencolar()
            pasajero.minuto_abordaje = minuto
            bus.subir(pasajero)
            self.suma_espera += pasajero.tiempo_espera()
            if pasajero.es_prioritario():
                self.prioritarios_esperando -= 1
            subieron.agregaralfinal(pasajero)
        self.total_abordados += subieron.tamano()
        return subieron