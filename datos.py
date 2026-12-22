from random import Random


# Identificador, pasajeros que salen, pasajeros en conexión y tamaño (1 a 3).
aviones = [
    ["A", 100, 0, 1],
    ["B", 200, 0, 2],
    ["C", 60, 60, 3],
]

# Identificador, distancias a salida y conexiones, tamaño máximo y disponibilidad.
puertas = [
    ["G1", 100, 300, 3, True],
    ["G2", 200, 150, 3, True],
    ["G3", 300, 50, 3, True],
]

aviones_greedy = [["A", 10, 0, 1], ["B", 10, 0, 3]]
puertas_greedy = [["G1", 10, 10, 3, True], ["G2", 20, 20, 1, True]]

escenarios = [
    ("Aeropuerto original", aviones, puertas),
    ("Tamaños diferentes", aviones, [
        ["G1", 100, 300, 1, True], ["G2", 200, 150, 2, True], puertas[2],
    ]),
    ("Más puertas que aviones", aviones, puertas + [["G4", 80, 70, 2, True]]),
    ("Puerta ocupada", aviones, [
        puertas[0], ["G0", 1, 1, 3, False], puertas[1], puertas[2],
    ]),
    ("Greedy se bloquea", aviones_greedy, puertas_greedy),
    ("Sin asignación compatible", [["A", 10, 0, 3], aviones_greedy[1]], puertas_greedy),
    ("Puertas disponibles insuficientes", aviones_greedy, [
        puertas_greedy[0], ["G2", 20, 20, 3, False],
    ]),
]


def calcular_matriz_costes(aviones, puertas):
    matriz_costes = []

    for avion in aviones:
        pasajeros_salida, pasajeros_conexion = avion[1:3]
        fila = []
        for puerta in puertas:
            distancia_salida, distancia_conexion = puerta[1:3]
            coste_salida = pasajeros_salida * distancia_salida
            coste_conexion = pasajeros_conexion * distancia_conexion
            fila.append(coste_salida + coste_conexion)
        matriz_costes.append(fila)

    return matriz_costes


def es_compatible(avion, puerta):
    return puerta[4] and avion[3] <= puerta[3]


def validar_datos(aviones, puertas):
    for registros, longitud, etiqueta, limite in [(aviones, 4, "aviones", 1000), (puertas, 5, "puertas", 10000)]:
        if not registros:
            return f"El escenario debe contener {etiqueta}."
        identificadores = set()
        for registro in registros:
            if len(registro) != longitud:
                return f"Hay una fila incompleta en la tabla de {etiqueta}."
            identificador, valor1, valor2, tamano = registro[:4]
            if not isinstance(identificador, str) or not identificador.strip() or identificador in identificadores:
                return f"Los identificadores de {etiqueta} deben ser únicos y no pueden estar vacíos."
            identificadores.add(identificador)
            for valor in (valor1, valor2):
                if type(valor) is not int or not 0 <= valor <= limite:
                    return f"En la tabla de {etiqueta} usa enteros entre 0 y {limite}."
            if type(tamano) is not int or tamano not in (1, 2, 3):
                return "Los tamaños deben ser 1, 2 o 3."
            if longitud == 5 and type(registro[4]) is not bool:
                return "La disponibilidad de cada puerta debe estar marcada o desmarcada."
    return None


def preparar_matriz(aviones, puertas):
    indices_puertas = []
    for indice, puerta in enumerate(puertas):
        if puerta[4]:
            indices_puertas.append(indice)

    disponibles = [puertas[indice] for indice in indices_puertas]
    matriz = calcular_matriz_costes(aviones, disponibles)
    n = len(disponibles)
    coste_maximo_valido = 0
    for fila, avion in enumerate(aviones):
        for columna, puerta in enumerate(disponibles):
            if es_compatible(avion, puerta):
                coste_maximo_valido = max(coste_maximo_valido, matriz[fila][columna])
            else:
                matriz[fila][columna] = None

    # Una asignación válida cuesta como máximo n * coste_maximo_valido.
    prohibitivo = n * coste_maximo_valido + 1
    for fila in matriz:
        for columna in range(n):
            if fila[columna] is None:
                fila[columna] = prohibitivo

    for _ in range(n - len(aviones)):
        matriz.append([0] * n)

    return matriz, indices_puertas, prohibitivo


DISTANCIA_AL_PASILLO = 30


def distancia_a_salida(puerta):
    """Devuelve los metros desde la puerta hasta la salida en la posición cero."""
    return DISTANCIA_AL_PASILLO + puerta[1]


def distancia_entre_puertas(puerta_origen, puerta_destino):
    """Devuelve los metros entre puertas a través del pasillo central."""
    if puerta_origen[0] == puerta_destino[0]:
        return 0
    return 2 * DISTANCIA_AL_PASILLO + abs(puerta_origen[1] - puerta_destino[1])


def _validar_y_obtener_destinos_conexion(aviones, puertas):
    """Valida los registros y devuelve un diccionario de vuelo de conexión a puerta."""
    identificadores_puertas = set()
    identificadores_vuelos = set()
    destinos = {}
    posiciones = set()

    for puerta in puertas:
        if not isinstance(puerta, (list, tuple)) or len(puerta) != 6:
            raise ValueError("Cada puerta debe tener seis campos.")
        identificador, posicion, lado, tamano, estado, vuelo = puerta
        if not isinstance(identificador, str) or not identificador.strip() or identificador in identificadores_puertas:
            raise ValueError("Los identificadores de puertas deben ser únicos y no pueden estar vacíos.")
        identificadores_puertas.add(identificador)
        if type(posicion) is not int or posicion < 0:
            raise ValueError("Las posiciones longitudinales deben ser enteros no negativos.")
        if lado not in ("norte", "sur"):
            raise ValueError("El lado de la puerta debe ser norte o sur.")
        if (posicion, lado) in posiciones:
            raise ValueError("No puede haber dos puertas superpuestas.")
        posiciones.add((posicion, lado))
        if type(tamano) is not int or tamano not in (1, 2, 3):
            raise ValueError("Los tamaños deben ser 1, 2 o 3.")
        if estado not in ("libre", "bloqueada", "conexion"):
            raise ValueError("El estado de la puerta debe ser libre, bloqueada o conexion.")
        if estado == "conexion":
            if not isinstance(vuelo, str) or not vuelo.strip() or vuelo in identificadores_vuelos:
                raise ValueError("Los identificadores de vuelos deben ser únicos y no pueden estar vacíos.")
            identificadores_vuelos.add(vuelo)
            destinos[vuelo] = puerta
        elif vuelo is not None:
            raise ValueError("Solo una puerta de conexión puede tener un vuelo fijo.")

    for avion in aviones:
        if not isinstance(avion, (list, tuple)) or len(avion) != 4:
            raise ValueError("Cada avión debe tener cuatro campos.")
        identificador, pasajeros_salida, conexiones, tamano = avion
        if not isinstance(identificador, str) or not identificador.strip() or identificador in identificadores_vuelos:
            raise ValueError("Los identificadores de vuelos deben ser únicos y no pueden estar vacíos.")
        identificadores_vuelos.add(identificador)
        if type(tamano) is not int or tamano not in (1, 2, 3):
            raise ValueError("Los tamaños deben ser 1, 2 o 3.")
        if not isinstance(conexiones, dict):
            raise ValueError("Las conexiones deben indicarse como un diccionario por vuelo.")
        for cantidad in (pasajeros_salida, *conexiones.values()):
            if type(cantidad) is not int or cantidad < 0:
                raise ValueError("Las cantidades de pasajeros deben ser enteros no negativos.")
        for vuelo in conexiones:
            if vuelo not in destinos:
                raise ValueError(f"El vuelo de conexión {vuelo!r} no tiene una puerta de conexión.")

    return destinos


def calcular_coste_conexiones(avion, puerta, destinos_conexion):
    """Calcula el coste en pasajero-metros para registros validados.

    destinos_conexion relaciona cada identificador de vuelo fijo con su puerta.
    """
    coste = avion[1] * distancia_a_salida(puerta)
    for vuelo, cantidad in avion[2].items():
        coste += cantidad * distancia_entre_puertas(puerta, destinos_conexion[vuelo])
    return coste


def preparar_matriz_conexiones(aviones, puertas):
    """Devuelve matriz, índices originales y penalización para resolver_asignacion.

    Las puertas libres y bloqueadas tienen None en el campo de vuelo fijo.
    Los datos inválidos generan ValueError. Si faltan puertas libres, la matriz
    es rectangular y resolver_asignacion informa de que son insuficientes.
    """
    destinos_conexion = _validar_y_obtener_destinos_conexion(aviones, puertas)
    indices_puertas = [i for i, puerta in enumerate(puertas) if puerta[4] == "libre"]
    n = len(indices_puertas)
    matriz = []
    coste_maximo_valido = 0

    for avion in aviones:
        fila = []
        for indice in indices_puertas:
            puerta = puertas[indice]
            if avion[3] <= puerta[3]:
                coste = calcular_coste_conexiones(avion, puerta, destinos_conexion)
                coste_maximo_valido = max(coste_maximo_valido, coste)
                fila.append(coste)
            else:
                fila.append(None)
        matriz.append(fila)

    prohibitivo = n * coste_maximo_valido + 1
    for fila in matriz:
        for columna in range(n):
            if fila[columna] is None:
                fila[columna] = prohibitivo
    for _ in range(n - len(aviones)):
        matriz.append([0] * n)

    return matriz, indices_puertas, prohibitivo


def generar_datos(numero_aviones, numero_puertas, generador, con_restricciones=False):
    aviones = []
    puertas = []
    for i in range(max(numero_aviones, numero_puertas)):
        if i < numero_aviones:
            aviones.append([f"A{i + 1}", generador.randint(30, 250), generador.randint(0, 120), 1])
        if i < numero_puertas:
            puertas.append([f"G{i + 1}", generador.randint(50, 500), generador.randint(50, 500), 3, True])

    if con_restricciones:
        for avion in aviones:
            avion[3] = generador.randint(1, 3)
        for puerta in puertas:
            puerta[3] = generador.randint(1, 3)
            puerta[4] = generador.random() >= 0.15

    return aviones, puertas


def escenarios_web():
    # Casos reproducibles para la demostración en la web.
    return {
        "Hora punta": generar_datos(16, 20, Random(2042), True),
        "Comparación completa": generar_datos(7, 8, Random(2036), True),
    }


def validar_manual(aviones, puertas, elecciones):
    # Solo cuentan las parejas compatibles sin conflicto, incluso durante el reto.
    validas = [None] * len(aviones)
    errores = []
    if len(elecciones) != len(aviones):
        return validas, 0, ["Se necesita una elección por avión."]
    costes = calcular_matriz_costes(aviones, puertas)
    puertas_elegidas = [eleccion for eleccion in elecciones if type(eleccion) is int]
    acumulado = 0
    for i, j in enumerate(elecciones):
        avion = aviones[i]
        if j is None:
            errores.append(f"{avion[0]} sigue sin puerta.")
        elif type(j) is not int or not 0 <= j < len(puertas):
            errores.append(f"{avion[0]} tiene una puerta desconocida.")
        else:
            puerta = puertas[j]
            pareja = f"{avion[0]} → {puerta[0]}"
            repetida = puertas_elegidas.count(j) > 1
            if repetida:
                errores.append(f"{pareja} · puerta repetida.")
            if not es_compatible(avion, puerta):
                motivo = "ocupada" if not puerta[4] else "tamaño incompatible"
                errores.append(f"{pareja} · {motivo}.")
            elif not repetida:
                validas[i] = j
                acumulado += costes[i][j]
    return validas, acumulado, errores


def total_conexiones(avion):
    return sum(avion[2].values())


def total_pasajeros(avion):
    return avion[1] + total_conexiones(avion)


def destinos_conexion(aviones, puertas):
    return _validar_y_obtener_destinos_conexion(aviones, puertas)


def es_compatible_conexiones(avion, puerta):
    return puerta[4] == "libre" and avion[3] <= puerta[3]


def matriz_rectangular_conexiones(aviones, puertas):
    destinos = destinos_conexion(aviones, puertas)
    disponibles = [p for p in puertas if p[4] == "libre"]
    return [[calcular_coste_conexiones(a, p, destinos) if es_compatible_conexiones(a, p) else None
             for p in disponibles] for a in aviones]


def validar_manual_conexiones(aviones, puertas, elecciones):
    destinos = destinos_conexion(aviones, puertas)
    validas = [None] * len(aviones)
    errores = []
    coste = 0
    if len(elecciones) != len(aviones):
        return validas, coste, ["Se necesita una elección por avión."]
    for i, j in enumerate(elecciones):
        avion = aviones[i]
        if type(j) is not int or not 0 <= j < len(puertas):
            errores.append(f"{avion[0]}: falta una puerta válida.")
        elif elecciones.count(j) > 1:
            errores.append(f"{avion[0]}: puerta repetida.")
        elif not es_compatible_conexiones(avion, puertas[j]):
            errores.append(f"{avion[0]}: puerta no disponible o de tamaño incompatible.")
        else:
            validas[i] = j
            coste += calcular_coste_conexiones(avion, puertas[j], destinos)
    return validas, coste, errores


def generar_datos_conexiones(numero_aviones, numero_puertas, numero_conexiones,
                             numero_bloqueadas, generador, con_restricciones=False):
    cantidades = (numero_aviones, numero_puertas, numero_conexiones, numero_bloqueadas)
    if any(type(n) is not int or n < 0 for n in cantidades):
        raise ValueError("Las cantidades deben ser enteros no negativos.")
    if numero_conexiones + numero_bloqueadas > numero_puertas:
        raise ValueError("Hay más puertas reservadas que puertas totales.")
    if not isinstance(generador, Random) or type(con_restricciones) is not bool:
        raise ValueError("Indica un generador Random y una opción de restricciones válida.")
    estados = ["conexion"] * numero_conexiones + ["bloqueada"] * numero_bloqueadas
    estados += ["libre"] * (numero_puertas - len(estados))
    generador.shuffle(estados)
    puertas = []
    vuelos = []
    for i, estado in enumerate(estados):
        vuelo = None
        if estado == "conexion":
            vuelo = f"C{len(vuelos) + 1}"
            vuelos.append(vuelo)
        puertas.append([f"G{i + 1}", (i // 2) * 50,
                        "norte" if i % 2 == 0 else "sur",
                        generador.randint(1, 3) if con_restricciones else 3,
                        estado, vuelo])
    aviones = []
    for i in range(numero_aviones):
        salida = generador.randint(30, 250)
        conexiones = {}
        # Cada pasajero de conexión se contabiliza una sola vez.
        for _ in range(generador.randint(0, 120) if vuelos else 0):
            vuelo = generador.choice(vuelos)
            conexiones[vuelo] = conexiones.get(vuelo, 0) + 1
        tamano = generador.randint(1, 3) if con_restricciones else 1
        aviones.append([f"A{i + 1}", salida, conexiones, tamano])
    return aviones, puertas


def ejemplo_conexiones():
    return ([["A", 100, {"C1": 50}, 2], ["B", 0, {"C1": 20, "C2": 80}, 2]],
            [["G1", 0, "norte", 3, "libre", None],
             ["G2", 100, "sur", 3, "libre", None],
             ["G3", 150, "norte", 3, "conexion", "C1"],
             ["G4", 0, "sur", 3, "conexion", "C2"]])


def escenarios_web_conexiones():
    # Elegimos tamaños factibles, no una brecha concreta entre métodos.
    escenarios_nuevos = {"Ejemplo matemático": ejemplo_conexiones()}
    for nombre, a, p, c, b, semilla in [
        ("Hora punta", 16, 20, 3, 1, 2042),
        ("Comparación completa", 7, 10, 2, 0, 2036),
    ]:
        aviones, puertas = generar_datos_conexiones(a, p, c, b, Random(semilla), True)
        libres = sorted((puerta for puerta in puertas if puerta[4] == "libre"),
                        key=lambda puerta: puerta[3])
        # Una pareja de tamaños compatible por avión certifica la viabilidad.
        for avion, puerta in zip(sorted(aviones, key=lambda a: a[3]), libres):
            puerta[3] = max(puerta[3], avion[3])
        escenarios_nuevos[nombre] = aviones, puertas
    return escenarios_nuevos
