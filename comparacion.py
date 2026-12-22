from math import factorial
from random import Random

from algoritmos import LIMITE_FUERZA_BRUTA, algoritmos_disponibles, resolver_asignacion
from datos import (generar_datos_conexiones, matriz_rectangular_conexiones,
                   escenarios_web_conexiones, escenarios_limite, preparar_matriz_conexiones)


SEMILLAS = [2026, 2027, 2028]
REPETICIONES = 5
TAMANOS_EXPERIMENTO = (3, 5, 7, 8, 10, 20, 50, 100)


def generar_matriz(n, semilla):
    # Cada par genera su propia secuencia, independientemente del recorrido.
    generador = Random(f"{semilla}:{n}")
    aviones, puertas = generar_datos_conexiones(n, n+2, 2, 0, generador)
    return matriz_rectangular_conexiones(aviones, puertas)


def porcentaje(diferencia, base):
    if diferencia is None or not base:
        return "n/d"
    return f"{100 * diferencia / base:.2f}".replace(".", ",")


def calcular_brecha(coste, coste_optimo):
    if coste is None or coste_optimo is None:
        return "n/d"
    return porcentaje(coste - coste_optimo, coste_optimo)


def validar_optimo(resultados):
    exactos = []
    for nombre in ("Fuerza bruta", "Método húngaro"):
        if nombre in resultados:
            _, coste, tiempo, _ = resultados[nombre]
            # Una ejecución inviable también debe coincidir con la otra.
            if tiempo is not None:
                exactos.append(coste)
    if len(set(exactos)) > 1:
        raise ValueError("Los métodos exactos discrepan. No se puede certificar el óptimo.")
    return exactos[0] if exactos else None


def resolver_varios(matriz, indices, cantidad, prohibitivo, repeticiones=1):
    resultados = {}
    for nombre, algoritmo in algoritmos_disponibles:
        resultados[nombre] = resolver_asignacion(
            algoritmo, matriz, indices, cantidad, prohibitivo, repeticiones
        )
    return resultados


def resumir(resultados):
    return [(nombre, coste, tiempo, estado) for nombre, (_, coste, tiempo, estado) in resultados.items()]


def resultados_experimento(semilla, tamanos=TAMANOS_EXPERIMENTO, repeticiones=REPETICIONES):
    for n in tamanos:
        if type(n) is not int or not 1 <= n <= 100:
            raise ValueError("El orden de la matriz debe estar entre 1 y 100.")
        matriz = generar_matriz(n, semilla)
        resultados = resolver_varios(matriz, list(range(n)), n, None, repeticiones)
        yield n, factorial(n), validar_optimo(resultados), resumir(resultados)


def imprimir_resultados(resultados, coste_optimo):
    print(f"{'Algoritmo':<15} {'Coste':>9} {'Mediana (ms)':>14} {'Brecha (%)':>11}  Estado")
    for nombre, coste, tiempo, estado in resultados:
        coste_texto = "--" if coste is None else str(coste)
        tiempo_texto = "--" if tiempo is None else f"{tiempo * 1000:.3f}"
        brecha = calcular_brecha(coste, coste_optimo)
        print(f"{nombre:<15} {coste_texto:>9} {tiempo_texto:>14} {brecha:>11}  {estado}")


def comparar(semilla):
    print(f"\nSemilla {semilla}. Mediana de {REPETICIONES} ejecuciones. Costes en pasajero-metros.")
    for n, posibles, coste_optimo, resultados in resultados_experimento(semilla):
        print(f"\nOrden {n}" + (f" · {posibles} permutaciones" if n <= LIMITE_FUERZA_BRUTA else ""))
        imprimir_resultados(resultados, coste_optimo)


def resultados_con_restricciones(repeticiones=REPETICIONES):
    for nombre, (aviones, puertas) in escenarios_web_conexiones().items():
        matriz, indices_puertas, prohibitivo = preparar_matriz_conexiones(aviones, puertas)
        resultados = resolver_varios(matriz, indices_puertas, len(aviones), prohibitivo, repeticiones)
        yield nombre, len(aviones), len(indices_puertas), validar_optimo(resultados), resumir(resultados)


def comparar_con_restricciones():
    print(f"\nEscenarios con restricciones. Medianas de {REPETICIONES} ejecuciones.")
    for nombre, aviones, puertas, coste_optimo, resultados in resultados_con_restricciones():
        print(f"\n{nombre} ({aviones} aviones, {puertas} puertas disponibles)")
        imprimir_resultados(resultados, coste_optimo)


if __name__ == "__main__":
    for semilla in SEMILLAS:
        comparar(semilla)
    comparar_con_restricciones()
