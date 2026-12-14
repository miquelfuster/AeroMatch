from itertools import permutations
from statistics import median
from time import perf_counter


LIMITE_FUERZA_BRUTA = 8


def calcular_coste(matriz, asignacion):
    coste = 0
    for avion in range(len(asignacion)):
        coste += matriz[avion][asignacion[avion]]
    return coste


def fuerza_bruta(matriz):
    if len(matriz) > LIMITE_FUERZA_BRUTA:
        raise ValueError("Fuerza bruta admite hasta ocho filas.")
    mejor_asignacion = []
    mejor_coste = None

    for asignacion in permutations(range(len(matriz))):
        coste = calcular_coste(matriz, asignacion)
        if mejor_coste is None or coste < mejor_coste:
            mejor_asignacion = asignacion
            mejor_coste = coste

    return list(mejor_asignacion), mejor_coste


def greedy(matriz):
    n = len(matriz)
    puertas_usadas = [False] * n
    asignacion = []
    coste = 0

    for avion in range(n):
        mejor_puerta = None
        mejor_coste = None
        for puerta in range(n):
            if not puertas_usadas[puerta]:
                coste_puerta = matriz[avion][puerta]
                if mejor_coste is None or coste_puerta < mejor_coste:
                    mejor_puerta = puerta
                    mejor_coste = coste_puerta
        asignacion.append(mejor_puerta)
        puertas_usadas[mejor_puerta] = True
        coste += mejor_coste

    return asignacion, coste


def buscar_camino_aumentante(matriz, puerta_por_fila, fila_por_puerta):
    n = len(matriz)
    filas_visitadas = [False] * n
    fila_anterior_por_columna = [-1] * n
    pendientes = []

    for fila in range(n):
        if puerta_por_fila[fila] == -1:
            pendientes.append(fila)
            filas_visitadas[fila] = True

    # Avanzamos por ceros sin asignar y volvemos por parejas asignadas.
    posicion = 0
    while posicion < len(pendientes):
        fila = pendientes[posicion]
        posicion += 1
        for columna in range(n):
            if matriz[fila][columna] != 0 or columna == puerta_por_fila[fila]:
                continue
            if fila_anterior_por_columna[columna] != -1:
                continue

            fila_anterior_por_columna[columna] = fila
            fila_emparejada = fila_por_puerta[columna]
            if fila_emparejada == -1:
                # Invertimos las parejas del camino hasta llegar a la fila libre.
                while columna != -1:
                    fila = fila_anterior_por_columna[columna]
                    columna_anterior = puerta_por_fila[fila]
                    puerta_por_fila[fila] = columna
                    fila_por_puerta[columna] = fila
                    columna = columna_anterior
                return True, filas_visitadas, fila_anterior_por_columna

            if not filas_visitadas[fila_emparejada]:
                pendientes.append(fila_emparejada)
                filas_visitadas[fila_emparejada] = True

    return False, filas_visitadas, fila_anterior_por_columna


def ajustar_matriz(matriz, filas_cubiertas, columnas_cubiertas, pasos=None):
    n = len(matriz)
    minimo = None
    for fila in range(n):
        for columna in range(n):
            if not filas_cubiertas[fila] and not columnas_cubiertas[columna]:
                valor = matriz[fila][columna]
                if minimo is None or valor < minimo:
                    minimo = valor

    if pasos is not None:
        registrar_paso(pasos, "Menor valor descubierto", matriz,
                       cobertura=(filas_cubiertas[:], columnas_cubiertas[:]), minimo=minimo)

    for fila in range(n):
        for columna in range(n):
            if not filas_cubiertas[fila] and not columnas_cubiertas[columna]:
                matriz[fila][columna] -= minimo
            elif filas_cubiertas[fila] and columnas_cubiertas[columna]:
                matriz[fila][columna] += minimo
    return minimo


def registrar_paso(pasos, titulo, matriz, asignacion=None, cobertura=None, minimo=None):
    pasos.append({
        "titulo": titulo,
        "matriz": [fila[:] for fila in matriz],
        "asignacion": asignacion[:] if asignacion is not None else None,
        "cobertura": cobertura,
        "minimo": minimo,
    })


def hungaro(matriz, pasos=None):
    n = len(matriz)
    reducida = [fila[:] for fila in matriz]
    if pasos is not None:
        registrar_paso(pasos, "Matriz original", reducida)

    # Restar una constante por fila o columna conserva las asignaciones óptimas.
    for fila in reducida:
        minimo = min(fila)
        for columna in range(n):
            fila[columna] -= minimo
    if pasos is not None:
        registrar_paso(pasos, "Reducción de filas", reducida)

    for columna in range(n):
        minimo = min(fila[columna] for fila in reducida)
        for fila in reducida:
            fila[columna] -= minimo
    if pasos is not None:
        registrar_paso(pasos, "Reducción de columnas", reducida)

    puerta_por_fila = [-1] * n
    fila_por_puerta = [-1] * n
    asignados = 0

    while asignados < n:
        aumentado, filas_visitadas, fila_anterior_por_columna = buscar_camino_aumentante(
            reducida, puerta_por_fila, fila_por_puerta
        )
        if aumentado:
            asignados += 1
            if pasos is not None:
                registrar_paso(pasos, "Emparejamiento de ceros", reducida, puerta_por_fila)
        else:
            # La cobertura mínima usa las filas no visitadas y las columnas visitadas.
            filas_cubiertas = [not visitada for visitada in filas_visitadas]
            columnas_cubiertas = [fila != -1 for fila in fila_anterior_por_columna]
            if pasos is not None:
                registrar_paso(pasos, "Cobertura mínima", reducida, puerta_por_fila,
                               cobertura=(filas_cubiertas, columnas_cubiertas))
            minimo = ajustar_matriz(reducida, filas_cubiertas, columnas_cubiertas, pasos)
            if pasos is not None:
                registrar_paso(pasos, "Ajuste de la matriz", reducida, puerta_por_fila, minimo=minimo)

    coste = calcular_coste(matriz, puerta_por_fila)
    if pasos is not None:
        registrar_paso(pasos, "Asignación final", reducida, puerta_por_fila)
        registrar_paso(pasos, "Coste sobre la matriz original", matriz, puerta_por_fila)
    return puerta_por_fila, coste


def medir_algoritmo(algoritmo, matriz, repeticiones=1):
    tiempos = []
    for _ in range(repeticiones):
        inicio = perf_counter()
        asignacion, coste = algoritmo(matriz)
        tiempo = perf_counter() - inicio
        tiempos.append(tiempo)
    return asignacion, coste, median(tiempos)


def resolver_asignacion(algoritmo, matriz, indices_puertas, numero_aviones, prohibitivo, repeticiones=1):
    es_exacto = algoritmo is fuerza_bruta or algoritmo is hungaro
    if not es_exacto and algoritmo is not greedy:
        return None, None, None, "Algoritmo desconocido"
    if type(numero_aviones) is not int or numero_aviones < 1:
        return None, None, None, "Se necesita al menos un avión"
    if any(type(i) is not int or i < 0 for i in indices_puertas) or len(set(indices_puertas)) != len(indices_puertas):
        return None, None, None, "Índices de puertas inválidos o repetidos"
    if type(repeticiones) is not int or repeticiones < 1:
        return None, None, None, "Se necesita al menos una repetición"
    if len(indices_puertas) < numero_aviones:
        return None, None, None, "Puertas disponibles insuficientes"

    n = len(matriz)
    if not 0 < numero_aviones <= n or len(indices_puertas) != n or any(len(fila) != n for fila in matriz):
        return None, None, None, "Se necesita una matriz cuadrada de costes no vacía"
    if any(type(coste) is not int or coste < 0 for fila in matriz for coste in fila):
        return None, None, None, "Los costes deben ser enteros no negativos"

    if algoritmo is fuerza_bruta and len(matriz) > LIMITE_FUERZA_BRUTA:
        return None, None, None, f"Fuerza bruta omitida a partir de {LIMITE_FUERZA_BRUTA + 1} filas"

    asignacion, coste, tiempo = medir_algoritmo(algoritmo, matriz, repeticiones)
    if (any(type(j) is not int for j in asignacion) or sorted(asignacion) != list(range(n))
            or coste != calcular_coste(matriz, asignacion)):
        raise ValueError("El algoritmo devolvió una asignación o un coste incorrectos.")
    puertas_asignadas = []
    # Solo se traducen a índices originales las puertas de aviones reales.
    for avion in range(numero_aviones):
        columna = asignacion[avion]
        if matriz[avion][columna] == prohibitivo:
            if es_exacto:
                return None, None, tiempo, "No existe una asignación válida"
            return None, None, tiempo, "Greedy no encontró una asignación válida"
        puertas_asignadas.append(indices_puertas[columna])

    estado = "Asignación óptima" if es_exacto else "Asignación válida"
    return puertas_asignadas, coste, tiempo, estado


algoritmos_disponibles = [
    ("Greedy", greedy),
    ("Fuerza bruta", fuerza_bruta),
    ("Método húngaro", hungaro),
]
