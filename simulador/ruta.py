"""
Carga una ruta real (el FB28 de datos/ruta_fb28.json o cualquiera de datos/rutas/) y revisa
que tenga la forma que el Simulador espera.

Es la "puerta de entrada" de los datos a la capa 1. Igual que estado() y reporte() son la puerta
de salida, aquí se aceptan diccionarios y listas de Python porque así llega un JSON desde un
archivo. El Simulador los usa solo al construirse y los convierte de inmediato en nuestras
estructuras (un ArregloDinamico de Parada). Ninguna estructura de Python queda guardada adentro.

Los JSON NO se editan a mano: el del FB28 lo genera datos/investigacion/generar_ruta_json.py y
los de datos/rutas/ (más su índice), datos/investigacion/generar_rutas_json.py.
"""

import json
import os

# Ruta por defecto: <raíz del repositorio>/datos/ruta_fb28.json
# (este archivo vive en <raíz>/simulador/ruta.py, así que la raíz es la carpeta de arriba).
RAIZ_REPOSITORIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO_RUTA_FB28 = os.path.join(RAIZ_REPOSITORIO, "datos", "ruta_fb28.json")
# Fase 3: el índice de las rutas que se pueden simular (id, servicios, colores, archivo...)
ARCHIVO_INDICE_RUTAS = os.path.join(RAIZ_REPOSITORIO, "datos", "rutas", "indice.json")
RUTA_INICIAL = "B28-F28"        # la de la Fase 2: con la que arranca la API

SENTIDOS = ("B", "F")
TIPOS_ANDEN = ("salida_portal", "intermedio", "llegada_portal")


def cargar_ruta(archivo: str = ARCHIVO_RUTA_FB28) -> dict:
    """
    Lee el JSON de la ruta, lo valida y lo devuelve como diccionario. O(A), con A = andenes.

    Lanza:
        FileNotFoundError si el archivo no existe.
        ValueError si el contenido no tiene la forma esperada (ver validar_ruta).
    """
    with open(archivo, encoding="utf-8") as f:
        ruta = json.load(f)
    validar_ruta(ruta)
    return ruta


def rutas_disponibles() -> list:
    """
    Las rutas que se pueden simular, en el orden del índice (el FB28 primero). O(R).

    Cada una es un diccionario con id, tipo ("troncal" o "facil"), desde, hasta,
    num_estaciones, servicios (código y colores de la ida y del regreso), zonas (las
    troncales donde para) y archivo (relativo a datos/).
    """
    with open(ARCHIVO_INDICE_RUTAS, encoding="utf-8") as f:
        return json.load(f)["rutas"]


def cargar_ruta_por_id(id_ruta: str) -> dict:
    """
    Busca la ruta en el índice, la carga y valida (cargar_ruta) y le anota su id, para que
    el Simulador sepa cuál es. O(R + A).

    Lanza ValueError si el id no está en el índice.
    """
    for ruta in rutas_disponibles():
        if ruta["id"] == id_ruta:
            datos = cargar_ruta(os.path.join(RAIZ_REPOSITORIO, "datos", ruta["archivo"]))
            datos["id"] = id_ruta
            return datos
    raise ValueError(f"Ruta '{id_ruta}' desconocida: pida la lista con GET /api/rutas")


def validar_ruta(ruta: dict) -> None:
    """
    Revisa lo que el Simulador necesita del anillo de andenes (contexto_fase2.md §3.3.1). O(A).

    - Que existan las claves "ruta", "num_andenes", "andenes", "global" y "escenarios".
    - Que haya un número par de andenes (al menos 4), con id 0, 1, 2… en orden, porque el id
      de cada Parada es su posición en la ruta.
    - Que la primera mitad sea del sentido "B" y la segunda del "F".
    - Que cada mitad empiece en un andén de salida de portal y termine en uno de llegada.
    - Que "global" traiga la capacidad del bus y la probabilidad de prioritarios.
    - Que cada escenario (validar_escenario) traiga sus tramos, tasas, hora y flota.

    Lanza ValueError con un mensaje que dice qué falló.
    """
    for clave in ("ruta", "num_andenes", "andenes", "global", "escenarios"):
        if clave not in ruta:
            raise ValueError(f"La ruta no tiene la clave '{clave}'")

    andenes = ruta["andenes"]
    n = ruta["num_andenes"]
    if len(andenes) != n:
        raise ValueError(f"num_andenes dice {n}, pero hay {len(andenes)} andenes")
    if n < 4 or n % 2 != 0:
        raise ValueError("Debe haber un número par de andenes (al menos 4): la mitad por sentido")

    mitad = n // 2
    for i, anden in enumerate(andenes):
        for clave in ("id", "nombre", "sentido", "tipo"):
            if clave not in anden:
                raise ValueError(f"El andén en la posición {i} no tiene '{clave}'")
        if anden["id"] != i:
            raise ValueError(f"El andén en la posición {i} tiene id {anden['id']}: deben ir en orden")
        if anden["sentido"] not in SENTIDOS:
            raise ValueError(f"Andén {i}: sentido '{anden['sentido']}' inválido (use 'B' o 'F')")
        esperado = "B" if i < mitad else "F"
        if anden["sentido"] != esperado:
            raise ValueError(f"Andén {i}: debería ser del sentido {esperado} (primera mitad B, segunda F)")
        if anden["tipo"] not in TIPOS_ANDEN:
            raise ValueError(f"Andén {i}: tipo '{anden['tipo']}' inválido")

    for inicio, fin in ((0, mitad - 1), (mitad, n - 1)):
        if andenes[inicio]["tipo"] != "salida_portal" or andenes[fin]["tipo"] != "llegada_portal":
            raise ValueError("Cada sentido debe empezar en una salida de portal y terminar en una llegada")

    for clave in ("capacidad_bus", "probabilidad_prioritario"):
        if clave not in ruta["global"]:
            raise ValueError(f"La sección 'global' no tiene '{clave}'")

    if not ruta["escenarios"]:
        raise ValueError("La ruta no tiene escenarios")
    for nombre, escenario in ruta["escenarios"].items():
        validar_escenario(nombre, escenario, n)


def validar_escenario(nombre: str, escenario: dict, num_andenes: int) -> None:
    """
    Revisa un escenario (por ejemplo "manana"). O(A).

    - "hora_inicio" en formato "HH:MM".
    - "tramos": uno por andén; el de la posición i va del andén i al (i + 1) % A y dura
      un número entero de segundos mayor que 0.
    - "tasas_llegada": una por andén, en orden, con pasajeros_por_hora >= 0.
    - "flota_base" (entero >= 1), igual a la suma de "flota_base_por_sentido", y "tope_flota"
      mayor o igual que la flota base.

    Lanza ValueError con un mensaje que dice qué falló.
    """
    for clave in ("hora_inicio", "tramos", "tasas_llegada", "flota_base", "flota_base_por_sentido", "tope_flota"):
        if clave not in escenario:
            raise ValueError(f"El escenario '{nombre}' no tiene '{clave}'")

    segundos_inicio(escenario["hora_inicio"])  # lanza ValueError si el formato no sirve

    tramos = escenario["tramos"]
    if len(tramos) != num_andenes:
        raise ValueError(f"Escenario '{nombre}': hay {len(tramos)} tramos y deben ser {num_andenes}")
    for i, tramo in enumerate(tramos):
        if tramo.get("desde") != i or tramo.get("hasta") != (i + 1) % num_andenes:
            raise ValueError(f"Escenario '{nombre}': el tramo {i} debe ir del andén {i} al {(i + 1) % num_andenes}")
        segundos = tramo.get("segundos")
        if isinstance(segundos, bool) or not isinstance(segundos, int) or segundos < 1:
            raise ValueError(f"Escenario '{nombre}': el tramo {i} debe durar un entero de segundos >= 1")

    tasas = escenario["tasas_llegada"]
    if len(tasas) != num_andenes:
        raise ValueError(f"Escenario '{nombre}': hay {len(tasas)} tasas y deben ser {num_andenes}")
    for i, tasa in enumerate(tasas):
        if tasa.get("anden") != i:
            raise ValueError(f"Escenario '{nombre}': la tasa en la posición {i} debe ser del andén {i}")
        valor = tasa.get("pasajeros_por_hora")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor < 0:
            raise ValueError(f"Escenario '{nombre}': la tasa del andén {i} debe ser un número >= 0")

    flota = escenario["flota_base"]
    if isinstance(flota, bool) or not isinstance(flota, int) or flota < 1:
        raise ValueError(f"Escenario '{nombre}': la flota base debe ser un entero >= 1")
    if sum(escenario["flota_base_por_sentido"].values()) != flota:
        raise ValueError(f"Escenario '{nombre}': la flota por sentido no suma la flota base")
    if escenario["tope_flota"] < flota:
        raise ValueError(f"Escenario '{nombre}': el tope de flota es menor que la flota base")


def segundos_inicio(hora: str) -> int:
    """
    Convierte "HH:MM" en segundos desde la medianoche. O(1).
    Ejemplo: "05:30" -> 19800. Lanza ValueError si el formato no es válido.
    """
    partes = hora.split(":") if isinstance(hora, str) else []
    if len(partes) != 2 or not all(x.isdigit() for x in partes):
        raise ValueError(f"Hora '{hora}' inválida: use el formato HH:MM")
    horas, minutos = int(partes[0]), int(partes[1])
    if not (0 <= horas < 24 and 0 <= minutos < 60):
        raise ValueError(f"Hora '{hora}' fuera de rango")
    return horas * 3600 + minutos * 60
