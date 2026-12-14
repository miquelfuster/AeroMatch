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
