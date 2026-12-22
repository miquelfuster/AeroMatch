from itertools import permutations, product
from random import Random

from algoritmos import fuerza_bruta, greedy, hungaro, resolver_asignacion
from comparacion import calcular_brecha, generar_matriz, porcentaje, resolver_varios, resultados_experimento, validar_optimo
from datos import calcular_matriz_costes, escenarios, escenarios_web, es_compatible, generar_datos
from datos import preparar_matriz, validar_datos, validar_manual
from datos import calcular_coste_conexiones, distancia_a_salida, distancia_entre_puertas, preparar_matriz_conexiones


def coste_referencia(aviones, puertas):
    # Enumeración rectangular de puertas reales, independiente de la matriz penalizada.
    disponibles = [puerta for puerta in puertas if puerta[4]]
    mejor_coste = None
    for candidatas in permutations(disponibles, len(aviones)):
        if any(avion[3] > puerta[3] for avion, puerta in zip(aviones, candidatas)):
            continue
        coste = 0
        for avion, puerta in zip(aviones, candidatas):
            coste += avion[1] * puerta[1] + avion[2] * puerta[2]
        if mejor_coste is None or coste < mejor_coste:
            mejor_coste = coste
    return mejor_coste


def comprobar_escenario(aviones, puertas):
    matriz, indices, prohibitivo = preparar_matriz(aviones, puertas)
    costes_originales = calcular_matriz_costes(aviones, puertas)
    costes_validos = []
    assert indices == [i for i, puerta in enumerate(puertas) if puerta[4]]
    assert len(matriz) == max(len(aviones), len(indices))
    for i, fila in enumerate(matriz):
        assert len(fila) == len(indices)
        for j, indice in enumerate(indices):
            if i >= len(aviones):
                assert fila[j] == 0
            elif es_compatible(aviones[i], puertas[indice]):
                assert fila[j] == costes_originales[i][indice]
                costes_validos.append(fila[j])
            else:
                assert fila[j] == prohibitivo
    assert prohibitivo == len(indices) * max(costes_validos, default=0) + 1

    copia = [fila[:] for fila in matriz]
    resultados = []
    for algoritmo in [greedy, fuerza_bruta, hungaro]:
        asignacion, coste, tiempo, estado = resolver_asignacion(
            algoritmo, matriz, indices, len(aviones), prohibitivo
        )
        assert matriz == copia
        if len(indices) < len(aviones):
            assert estado == "Puertas disponibles insuficientes"
            assert tiempo is None
        else:
            assert tiempo >= 0
        if asignacion is None:
            assert coste is None
        else:
            assert len(asignacion) == len(set(asignacion)) == len(aviones)
            for i, puerta in enumerate(asignacion):
                assert puerta in indices
                assert es_compatible(aviones[i], puertas[puerta])
            assert coste == sum(costes_originales[i][puerta] for i, puerta in enumerate(asignacion))
        resultados.append((asignacion, coste, estado))

    resultado_greedy, resultado_bruto, resultado_hungaro = resultados
    assert resultado_bruto[1:] == resultado_hungaro[1:]
    assert resultado_hungaro[1] == coste_referencia(aviones, puertas), (aviones, puertas)
    if resultado_greedy[0] is not None:
        assert resultado_hungaro[1] <= resultado_greedy[1]
    return resultados


def comprobar_matriz(matriz, coste_esperado=None):
    original = [fila[:] for fila in matriz]
    costes = []
    for algoritmo in [greedy, fuerza_bruta, hungaro]:
        asignacion, coste = algoritmo(matriz)
        assert matriz == original
        assert sorted(asignacion) == list(range(len(matriz)))
        assert coste == sum(matriz[fila][columna] for fila, columna in enumerate(asignacion))
        costes.append(coste)
    coste_greedy, coste_bruto, coste_hungaro = costes
    assert coste_bruto == coste_hungaro <= coste_greedy, matriz
    if coste_esperado is not None:
        assert coste_hungaro == coste_esperado


def comprobar_pasos_hungaro():
    matriz = [[4, 1, 3], [2, 0, 5], [3, 2, 2]]
    original = [fila[:] for fila in matriz]
    pasos = []
    asignacion, coste = hungaro(matriz, pasos=pasos)
    assert matriz == original == pasos[0]["matriz"]
    assert (asignacion, coste) == hungaro(matriz) == ([1, 0, 2], 5)
    assert pasos[1]["matriz"] == [[3, 0, 2], [2, 0, 5], [1, 0, 0]]
    assert pasos[2]["matriz"] == [[2, 0, 2], [1, 0, 5], [0, 0, 0]]
    for cobertura, minimo, ajuste in zip(pasos, pasos[1:], pasos[2:]):
        if cobertura["titulo"] == "Cobertura mínima":
            assert cobertura["cobertura"] == ([False, False, True], [False, True, False])
            assert minimo["titulo"] == "Menor valor descubierto"
            assert minimo["matriz"] == cobertura["matriz"]
            assert minimo["minimo"] == 1
            assert ajuste["titulo"] == "Ajuste de la matriz"
            assert ajuste["minimo"] == 1
            assert ajuste["matriz"] == [[1, 0, 1], [0, 0, 4], [0, 1, 0]]
            break
    else:
        assert False, "El ejemplo debe pasar por una cobertura y un ajuste"
    assert pasos[-1]["asignacion"] == asignacion
    assert pasos[-1]["matriz"] == original


def comprobar_validacion_y_experimentos():
    _, aviones, puertas = escenarios[0]
    assert validar_datos(aviones, puertas) is None
    assert validar_datos([aviones[0], aviones[0]], puertas)
    assert validar_datos(aviones, [puertas[0], puertas[0]])
    assert validar_datos([["A", -1, 0, 1]], puertas)
    assert validar_datos([["A", 1.5, 0, 1]], puertas)
    assert validar_datos([["A", 1, 0, 4]], puertas)
    assert validar_datos(aviones, [["G1", 1, -3, 3, True]])
    assert validar_datos(aviones, [["G1", 1, 1, 3, "sí"]])
    assert validar_datos(aviones, [])
    assert resolver_asignacion(hungaro, [], [], 0, 1)[:3] == (None, None, None)
    assert resolver_asignacion(hungaro, [[1, 2]], [0], 1, 3)[:3] == (None, None, None)
    assert resolver_asignacion(hungaro, [[-1]], [0], 1, 3)[:3] == (None, None, None)

    def desconocido(matriz):
        raise AssertionError("El algoritmo desconocido no debe ejecutarse.")

    for prohibitivo in (1, 2):
        assert resolver_asignacion(desconocido, [[1]], [0], 1, prohibitivo) == (
            None, None, None, "Algoritmo desconocido"
        )

    datos1 = generar_datos(3, 6, Random(2026), con_restricciones=True)
    datos2 = generar_datos(3, 6, Random(2026), con_restricciones=True)
    assert datos1 == datos2
    filas = list(resultados_experimento(2026, [3, 9], 1))
    assert filas[0][2] == filas[0][3][1][1] == filas[0][3][2][1]
    assert filas[1][3][1][1:3] == (None, None)
    assert "omitida" in filas[1][3][1][3]
    assert validar_datos([["A", 1001, 0, 1]], puertas)
    assert validar_datos(aviones, [["G", 0, 10001, 1, True]])
    assert resolver_asignacion(hungaro, [[0]], [-1], 1, 1)[0] is None
    assert resolver_asignacion(hungaro, [[0, 0], [0, 0]], [1, 1], 2, 1)[0] is None
    for tamanos in ([3, 5], [5], [5, 3], [1, 5, 3, 5]):
        for n, _, optimo, resultados in resultados_experimento(2026, tamanos, 1):
            matriz = generar_matriz(n, 2026)
            assert matriz == calcular_matriz_costes(*generar_datos(n, n, Random(f"2026:{n}")))
            assert hungaro(matriz)[1] == optimo
            assert greedy(matriz)[1] == resultados[0][1]
            if n == 5:
                assert optimo == 168316
    for coste in (None, 42):
        try:
            validar_optimo({"Fuerza bruta": ([0], 10, 0.1, ""), "Método húngaro": (None, coste, 0.1, "")})
        except ValueError as error:
            assert "discrepan" in str(error)
        else:
            assert False, "Se aceptó una discrepancia"


def comprobar_manual():
    _, aviones, puertas = escenarios[0]
    assert validar_manual(aviones, puertas, [1, 0, 2]) == ([1, 0, 2], 61000, [])
    assert validar_manual(aviones, puertas, [0, 1, 2]) == ([0, 1, 2], 71000, [])
    assert validar_manual(aviones, puertas, [0, 0, 2])[:2] == ([None, None, 2], 21000)
    assert validar_manual(aviones, puertas, [True, 1, 2]) == (
        [None, 1, 2], 61000, ["A tiene una puerta desconocida."]
    )
    for elecciones in ([], [0, 1], [0, 1, None], [0, 0, 1], [0, 1, 3], [-1, 1, 0], [True, 0, 2]):
        assert validar_manual(aviones, puertas, elecciones)[2]
    assert "ocupada" in validar_manual(*escenarios[3][1:], [1, 0, 3])[2][0]
    assert "incompatible" in validar_manual(*escenarios[4][1:], [0, 1])[2][0]
    assert validar_manual([["A", 0, 0, 1]], puertas, [0]) == ([0], 0, [])


def comprobar_traza(matriz):
    pasos = []
    copia = [fila[:] for fila in matriz]
    assert hungaro(matriz, pasos) == hungaro(matriz)
    assert matriz == copia
    n = len(matriz)
    for k, paso in enumerate(pasos):
        if paso["titulo"] == "Emparejamiento de ceros":
            elegidas = [(i, j) for i, j in enumerate(paso["asignacion"]) if j >= 0]
            assert len(elegidas) == len({j for i, j in elegidas})
            assert all(paso["matriz"][i][j] == 0 for i, j in elegidas)
        if paso["titulo"] != "Cobertura mínima":
            continue
        filas, columnas = paso["cobertura"]
        parejas = [(i, j) for i, j in enumerate(paso["asignacion"]) if j != -1]
        assert sum(filas) + sum(columnas) == len(parejas) == len(set(j for i, j in parejas))
        antes = paso["matriz"]
        assert all(antes[i][j] == 0 for i, j in parejas)
        assert all(filas[i] or columnas[j] for i in range(n) for j in range(n) if antes[i][j] == 0)
        minimo, ajuste = pasos[k + 1:k + 3]
        valor = min(antes[i][j] for i in range(n) for j in range(n) if not filas[i] and not columnas[j])
        assert minimo["matriz"] == antes
        assert minimo["cobertura"] == (filas, columnas)
        assert minimo["minimo"] == ajuste["minimo"] == valor > 0
        for i in range(n):
            for j in range(n):
                cambio = (filas[i] + columnas[j] - 1) * valor
                assert ajuste["matriz"][i][j] == antes[i][j] + cambio
    pasos[0]["matriz"][0][0] = -1
    assert matriz == copia == pasos[-1]["matriz"]
    assert all(paso["matriz"][0][0] >= 0 for paso in pasos[1:])


def comprobar_simulador():
    ejemplos = escenarios_web()
    assert ejemplos == escenarios_web()
    casos = [
        (ejemplos["Hora punta"], 19, 3103, [723908, None, 615504], 16),
        (ejemplos["Comparación completa"], 8, 1399, [261257, 207855, 207855], 6),
        (generar_datos(20, 24, Random(2026)), 24, 4050, [1145877, None, 1033557], 18),
    ]
    for (aviones, puertas), disponibles, pasajeros, costes, cambios in casos:
        matriz, indices, prohibitivo = preparar_matriz(aviones, puertas)
        assert len(indices) == disponibles
        assert sum(a[1] + a[2] for a in aviones) == pasajeros
        resultados = resolver_varios(matriz, indices, len(aviones), prohibitivo)
        assert [r[1] for r in resultados.values()] == costes
        assert validar_optimo(resultados) == costes[-1]
        for asignacion, coste, tiempo, mensaje in resultados.values():
            if asignacion is None:
                assert tiempo is None and "omitida" in mensaje
                continue
            assert validar_manual(aviones, puertas, asignacion) == (asignacion, coste, [])
            assert coste == sum(matriz[i][indices.index(j)] for i, j in enumerate(asignacion))
        inicial = resultados["Greedy"][0]
        final = resultados["Método húngaro"][0]
        assert sum(a != b for a, b in zip(inicial, final)) == cambios

    aviones, puertas = generar_datos(20, 24, Random(2002), con_restricciones=True)
    matriz, indices, prohibitivo = preparar_matriz(aviones, puertas)
    resultados = resolver_varios(matriz, indices, len(aviones), prohibitivo)
    assert sum(avion[1] + avion[2] for avion in aviones) == 3967
    assert resultados["Greedy"][:2] == (None, None)
    assert resultados["Greedy"][3] == "Greedy no encontró una asignación válida"
    asignacion, coste, _, estado = resultados["Método húngaro"]
    assert estado == "Asignación óptima" and coste == 789326 and len(asignacion) == 20
    assert validar_manual(aviones, puertas, asignacion) == (asignacion, coste, [])
    comprobar_traza(matriz)


def comprobar_ejemplo_conexiones():
    g1 = ["G1", 0, "norte", 3, "libre", None]
    g2 = ["G2", 100, "sur", 3, "libre", None]
    g3 = ["G3", 150, "norte", 3, "conexion", "C1"]
    g4 = ["G4", 0, "sur", 3, "conexion", "C2"]
    a = ["A", 100, {"C1": 50}, 2]
    b = ["B", 0, {"C1": 20, "C2": 80}, 2]

    assert distancia_a_salida(g1) == 30
    assert distancia_a_salida(g2) == 130
    for origen, destino, metros in ((g1, g1, 0), (g1, g2, 160), (g1, g3, 210),
                                    (g2, g3, 110), (g1, g4, 60), (g2, g4, 160)):
        assert distancia_entre_puertas(origen, destino) == distancia_entre_puertas(destino, origen) == metros

    # Cálculo de referencia con los recorridos del enunciado, sin funciones del modelo.
    esperada = [[100 * 30 + 50 * 210, 100 * 130 + 50 * 110],
                [20 * 210 + 80 * 60, 20 * 110 + 80 * 160]]
    assert esperada == [[13500, 18500], [9000, 15000]]
    matriz, indices, prohibitivo = preparar_matriz_conexiones([a, b], [g1, g2, g3, g4])
    assert matriz == esperada and indices == [0, 1] and prohibitivo == 37001
    assert calcular_coste_conexiones(b, g1, {"C1": g3, "C2": g4}) == 9000

    coste_greedy = esperada[0][0] + esperada[1][1]
    coste_optimo = esperada[0][1] + esperada[1][0]
    assert (coste_greedy, coste_optimo) == (28500, 27500)
    for algoritmo, asignacion, coste in ((greedy, [0, 1], coste_greedy),
                                         (fuerza_bruta, [1, 0], coste_optimo),
                                         (hungaro, [1, 0], coste_optimo)):
        assert resolver_asignacion(algoritmo, matriz, indices, 2, prohibitivo)[:2] == (asignacion, coste)


def comprobar_asignaciones_conexiones():
    libre_pequena = ["G1", 0, "norte", 1, "libre", None]
    libre_grande = ["G2", 100, "sur", 3, "libre", None]
    bloqueada = ["G3", 0, "sur", 3, "bloqueada", None]
    conexion = ["G4", 50, "norte", 3, "conexion", "C1"]
    libre_lejana = ["G5", 200, "norte", 1, "libre", None]
    salida = ["A", 7, {}, 3]
    escala = ["B", 0, {"C1": 3}, 1]
    puertas = [bloqueada, libre_pequena, conexion, libre_grande, libre_lejana]

    matriz, indices, prohibitivo = preparar_matriz_conexiones([salida, escala], puertas)
    assert indices == [1, 3, 4]
    assert matriz == [[2731, 910, 2731], [330, 330, 630], [0, 0, 0]]
    assert prohibitivo == 3 * 910 + 1
    for algoritmo in (fuerza_bruta, hungaro):
        assert resolver_asignacion(algoritmo, matriz, indices, 2, prohibitivo)[:2] == ([3, 1], 1240)

    # Ambos aviones grandes caben individualmente, pero compiten por la misma puerta.
    otro_grande = ["B", 0, {"C1": 3}, 3]
    matriz, indices, prohibitivo = preparar_matriz_conexiones([salida, otro_grande], puertas)
    for algoritmo in (fuerza_bruta, hungaro):
        resultado = resolver_asignacion(algoritmo, matriz, indices, 2, prohibitivo)
        assert resultado[:2] == (None, None) and resultado[3] == "No existe una asignación válida"

    dos_llegadas = [salida, ["B", 0, {}, 3]]
    for puertas_insuficientes in ([], [bloqueada, conexion], [libre_grande, bloqueada, conexion]):
        matriz, indices, prohibitivo = preparar_matriz_conexiones(dos_llegadas, puertas_insuficientes)
        for algoritmo in (greedy, fuerza_bruta, hungaro):
            assert resolver_asignacion(algoritmo, matriz, indices, 2, prohibitivo) == (
                None, None, None, "Puertas disponibles insuficientes"
            )

    sin_pasajeros = ["B", 0, {}, 1]
    cero_conexiones = ["B", 0, {"C1": 0}, 1]
    sin_vuelos_fijos = preparar_matriz_conexiones([salida, sin_pasajeros], [libre_grande, libre_pequena])
    con_cero_conexiones = preparar_matriz_conexiones([salida, cero_conexiones], [libre_grande, libre_pequena, conexion])
    assert sin_vuelos_fijos == con_cero_conexiones == ([[910, 1821], [0, 0]], [0, 1], 1821)
    assert preparar_matriz_conexiones([sin_pasajeros], [libre_pequena]) == ([[0]], [0], 1)
    matriz, indices, prohibitivo = sin_vuelos_fijos
    for algoritmo in (fuerza_bruta, hungaro):
        assert resolver_asignacion(algoritmo, matriz, indices, 2, prohibitivo)[:2] == ([0, 1], 910)


def comprobar_validacion_conexiones():
    libre = ["G1", 0, "norte", 3, "libre", None]
    bloqueada = ["G2", 100, "sur", 3, "bloqueada", None]
    conexion = ["G3", 50, "norte", 3, "conexion", "C1"]
    puertas = [libre, bloqueada, conexion]
    avion = ["A", 5, {"C1": 2}, 2]
    invalidos = [
        ([avion, avion], puertas, "identificadores de vuelos"),
        ([["C1", 5, {}, 2]], puertas, "identificadores de vuelos"),
        ([avion], puertas + [["G4", 60, "sur", 3, "conexion", "C1"]], "identificadores de vuelos"),
        ([avion], puertas + [libre], "identificadores de puertas"),
        ([avion], [libre, bloqueada], "vuelo de conexión 'C1'"),
        ([["A", 5, {"X": 0}, 2]], puertas, "vuelo de conexión 'X'"),
        ([avion], [libre, ["G3", 50, "norte", 3, "bloqueada", "C1"]], "vuelo fijo"),
        ([avion], [libre, ["G3", 50, "norte", 3, "ocupada", None]], "estado"),
        ([avion], [libre, ["G3", -1, "norte", 3, "conexion", "C1"]], "posiciones longitudinales"),
        ([["A", 5, 2, 2]], puertas, "diccionario"),
        ([["A", 5, {}, 4]], puertas, "tamaños"),
    ]
    for cantidad in (-1, 1.5, True, "2"):
        invalidos.append(([["A", cantidad, {}, 2]], puertas, "cantidades de pasajeros"))
        invalidos.append(([["A", 5, {"C1": cantidad}, 2]], puertas, "cantidades de pasajeros"))

    for aviones, puertas_caso, mensaje in invalidos:
        try:
            preparar_matriz_conexiones(aviones, puertas_caso)
        except ValueError as error:
            assert mensaje in str(error)
        else:
            assert False, f"Se aceptó un escenario inválido: {aviones}, {puertas_caso}"


def comprobar_generacion_conexiones():
    from datos import (generar_datos_conexiones, escenarios_web_conexiones,
                       total_pasajeros, total_conexiones, validar_manual_conexiones,
                       matriz_rectangular_conexiones, ejemplo_conexiones)
    from itertools import permutations

    assert generar_datos_conexiones(3, 5, 1, 1, Random(42), True) == generar_datos_conexiones(3, 5, 1, 1, Random(42), True)
    a, p = ejemplo_conexiones()
    assert matriz_rectangular_conexiones(a, p) == [[13500, 18500], [9000, 15000]]
    assert validar_manual_conexiones(a, p, [1, 0]) == ([1, 0], 27500, [])
    assert validar_manual_conexiones(a, p, [0, 0])[1] == 0
    assert validar_manual_conexiones(a, p, [2, 0])[0] == [None, 0]
    # En lados opuestos se permite la misma posición; en el mismo lado no.
    preparar_matriz_conexiones(a, p)
    try:
        preparar_matriz_conexiones(a, p + [["G5", 0, "norte", 3, "libre", None]])
    except ValueError:
        pass
    else:
        assert False, "Se aceptó una puerta superpuesta."
    for cantidades in [(-1, 4, 0, 0), (1, 2, 2, 1), (True, 3, 0, 0)]:
        try:
            generar_datos_conexiones(*cantidades, Random(0))
        except ValueError:
            pass
        else:
            assert False, "Se aceptaron cantidades inválidas."
    generador = Random(540)
    for _ in range(120):
        n = generador.randint(1, 5)
        m = generador.randint(0, 6)
        c = generador.randint(0, m)
        b = generador.randint(0, m - c)
        aviones, puertas = generar_datos_conexiones(n, m, c, b, generador, True)
        assert sum(p[4] == "conexion" for p in puertas) == c
        assert sum(p[4] == "bloqueada" for p in puertas) == b
        assert len({(p[1], p[2]) for p in puertas}) == m
        destinos = {p[5]: p for p in puertas if p[4] == "conexion"}
        libres = [i for i, p in enumerate(puertas) if p[4] == "libre"]
        for a in aviones:
            assert set(a[2]) <= set(destinos)
            assert 30 <= a[1] <= 250 and 0 <= total_conexiones(a) <= 120
            assert total_pasajeros(a) == a[1] + sum(a[2].values())
            if not c:
                assert a[2] == {}
        # Referencia independiente de la función de coste del programa.
        def coste_directo(avion, puerta):
            return avion[1] * (30 + puerta[1]) + sum(
                q * (60 + abs(puerta[1] - destinos[v][1])) for v, q in avion[2].items()
            )
        costes = []
        for asignacion in permutations(libres, n):
            if all(a[3] <= puertas[j][3] for a, j in zip(aviones, asignacion)):
                costes.append(sum(coste_directo(a, puertas[j]) for a, j in zip(aviones, asignacion)))
        matriz, indices, M = preparar_matriz_conexiones(aviones, puertas)
        assert indices == libres
        for algoritmo in (fuerza_bruta, hungaro):
            asignacion, coste, _, _ = resolver_asignacion(algoritmo, matriz, indices, n, M)
            assert coste == min(costes, default=None)
            if coste is not None:
                assert validar_manual_conexiones(aviones, puertas, asignacion) == (asignacion, coste, [])
    for a, p in escenarios_web_conexiones().values():
        matriz, indices, M = preparar_matriz_conexiones(a, p)
        assert resolver_asignacion(hungaro, matriz, indices, len(a), M)[1] is not None
    print("120 escenarios de conexiones verificados frente a permutaciones independientes.")


def ejecutar_pruebas():
    resultados = [comprobar_escenario(aviones, puertas) for _, aviones, puertas in escenarios]
    assert resultados[0][0][:2] == ([0, 1, 2], 71000)
    assert resultados[0][1][:2] == resultados[0][2][:2] == ([1, 0, 2], 61000)
    assert porcentaje(71000 - 61000, 71000) == "14,08"
    assert calcular_brecha(71000, 61000) == "16,39"
    assert resultados[1][2][:2] == ([0, 1, 2], 71000)
    assert resultados[2][2][1] == 47000
    assert resultados[3][2][:2] == ([2, 0, 3], 61000)
    assert resultados[4][0] == (None, None, "Greedy no encontró una asignación válida")
    assert resultados[4][2][:2] == ([1, 0], 300)
    assert resultados[5][0][2] == "Greedy no encontró una asignación válida"
    assert resultados[5][2] == (None, None, "No existe una asignación válida")
    assert resultados[6][2] == (None, None, "Puertas disponibles insuficientes")

    aviones = [["A", 0, 0, 3]]
    assert comprobar_escenario(aviones, [["G1", 1, 1, 1, True]])[2][1] is None
    assert comprobar_escenario(aviones, [["G1", 1, 1, 3, True]])[2][1] == 0
    assert comprobar_escenario(aviones, [["G1", 1, 1, 3, False]])[2][1] is None
    assert calcular_brecha(None, 300) == calcular_brecha(0, 0) == calcular_brecha(1, None) == "n/d"
    assert calcular_brecha(375, 300) == "25,00"

    comprobar_matriz([[7]], 7)
    comprobar_matriz([[6, 6], [6, 6]], 12)
    comprobar_matriz([[0, 0], [0, 0]], 0)
    comprobar_matriz([[1, 1, 9], [1, 1, 9], [9, 9, 0]], 2)
    comprobar_matriz([[4, 1, 3], [2, 0, 5], [3, 2, 2]], 5)
    primera_clase = [[8, 3, 6], [5, 7, 4], [2, 6, 9]]
    segunda_clase = [[7, 7, 2], [8, 7, 1], [4, 2, 4]]
    comprobar_matriz(primera_clase, 9)
    comprobar_matriz(segunda_clase, 10)
    comprobar_traza(primera_clase)
    comprobar_traza(segunda_clase)
    pasos_clase = []
    hungaro(segunda_clase, pasos_clase)
    assert any(paso["titulo"] == "Ajuste de la matriz" for paso in pasos_clase)
    comprobar_pasos_hungaro()
    comprobar_validacion_y_experimentos()
    comprobar_matriz([[1, 1], [1, 9]], 2)
    assert greedy([[1, 1], [1, 9]]) == ([0, 1], 10)

    matriz_grande = [[0] * 9 for _ in range(9)]
    asignacion, coste, tiempo, estado = resolver_asignacion(fuerza_bruta, matriz_grande, list(range(9)), 9, 1)
    assert asignacion is None and coste is None and tiempo is None
    assert "omitida" in estado

    generador = Random(107)
    for _ in range(120):
        aviones, puertas = generar_datos(
            generador.randint(1, 5), generador.randint(1, 6), generador, con_restricciones=True
        )
        comprobar_escenario(aviones, puertas)

    generador = Random(108)
    for n in range(1, 7):
        for _ in range(20):
            matriz = [[generador.randint(0, 20) for _ in range(n)] for _ in range(n)]
            comprobar_matriz(matriz)
            comprobar_traza(matriz)

    comprobar_manual()
    comprobar_simulador()
    print("Escenarios web y correspondencia entre matriz y puertas originales comprobados.")
    for valores in product(range(3), repeat=9):
        matriz = [list(valores[i:i + 3]) for i in (0, 3, 6)]
        comprobar_matriz(matriz)
        comprobar_traza(matriz)
    print("19 683 matrices ternarias de orden 3 verificadas con y sin traza. Reto manual comprobado.")

    print("Pruebas superadas: 130 escenarios con referencia directa y 128 matrices cuadradas.")
    print("También se verificaron la traza del húngaro, los empates, las brechas y el límite de fuerza bruta.")
    print("Validación de datos y reproducibilidad experimental comprobadas.")

    comprobar_generacion_conexiones()
    comprobar_ejemplo_conexiones()
    comprobar_asignaciones_conexiones()
    comprobar_validacion_conexiones()
    print("Conexiones entre puertas verificadas. Greedy: 28 500. Fuerza bruta y húngaro: 27 500 pasajero-metros.")


if __name__ == "__main__":
    ejecutar_pruebas()
