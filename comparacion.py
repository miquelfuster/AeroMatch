from math import factorial
from random import Random

from algoritmos import LIMITE_FUERZA_BRUTA, algoritmos_disponibles, calcular_coste, fuerza_bruta, greedy, hungaro
from algoritmos import medir_algoritmo, resolver_asignacion
from datos import calcular_matriz_costes, escenarios, generar_datos, preparar_matriz


SEMILLAS = [2026, 2027, 2028]
REPETICIONES = 5
TAMANOS_EXPERIMENTO = (3, 5, 7, 8, 10, 20, 50, 100)


def generar_matriz(n, generador):
    aviones, puertas = generar_datos(n, n, generador)
    return calcular_matriz_costes(aviones, puertas)


def calcular_brecha(coste, coste_optimo):
    if coste is None or coste_optimo is None or coste_optimo == 0:
        return "n/d"
    brecha = 100 * (coste - coste_optimo) / coste_optimo
    return f"{brecha:.2f}".replace(".", ",")


def resultados_experimento(semilla, tamanos=TAMANOS_EXPERIMENTO, repeticiones=REPETICIONES):
    generador = Random(semilla)

    for n in tamanos:
        matriz = generar_matriz(n, generador)
        posibles = factorial(n)
        resultados = []
        coste_optimo = None
        for nombre, algoritmo in algoritmos_disponibles:
            if algoritmo is fuerza_bruta and n > LIMITE_FUERZA_BRUTA:
                resultados.append((nombre, None, None, "Omitida por coste computacional"))
                continue
            asignacion, coste, tiempo = medir_algoritmo(algoritmo, matriz, repeticiones)
            if sorted(asignacion) != list(range(n)) or calcular_coste(matriz, asignacion) != coste:
                resultados.append((nombre, None, tiempo, "Resultado inválido"))
                continue
            estado = "Asignación válida" if algoritmo is greedy else "Asignación óptima"
            resultados.append((nombre, coste, tiempo, estado))
            if algoritmo is hungaro or (algoritmo is fuerza_bruta and coste_optimo is None):
                coste_optimo = coste
        yield n, posibles, coste_optimo, resultados


def comparar(semilla):
    print(f"\nSemilla {semilla}. Mediana de {REPETICIONES} ejecuciones. Costes en pasajero-metros.")
    print(
        f"{'Aviones/puertas':<16} {'Algoritmo':<14} {'Coste':>10} "
        f"{'Mediana (ms)':>14} {'Brecha (%)':>12}  n!"
    )

    for n, posibles, coste_optimo, resultados in resultados_experimento(semilla):
        tamano = f"{n}/{n}"
        for nombre, coste, tiempo, estado in resultados:
            if coste is None:
                print(f"{tamano:<16} {nombre:<14} {estado}.")
                continue
            brecha = calcular_brecha(coste, coste_optimo)
            print(
                f"{tamano:<16} {nombre:<14} {coste:>10} "
                f"{tiempo * 1000:>14.3f} {brecha:>12}  {posibles}"
            )


def resultados_con_restricciones(repeticiones=REPETICIONES):
    for nombre, aviones, puertas in escenarios[1:]:
        matriz, indices_puertas, prohibitivo = preparar_matriz(aviones, puertas)
        resultados = []
        coste_optimo = None
        for nombre_algoritmo, algoritmo in algoritmos_disponibles:
            _, coste, tiempo, estado = resolver_asignacion(
                algoritmo, matriz, indices_puertas, len(aviones), prohibitivo, repeticiones
            )
            resultados.append((nombre_algoritmo, coste, tiempo, estado))
            if algoritmo is hungaro:
                coste_optimo = coste
        yield nombre, len(aviones), len(indices_puertas), coste_optimo, resultados


def comparar_con_restricciones():
    print(f"\nEscenarios con restricciones. Medianas de {REPETICIONES} ejecuciones.")
    for nombre, aviones, puertas, coste_optimo, resultados in resultados_con_restricciones():
        print(f"\n{nombre} ({aviones} aviones, {puertas} puertas disponibles)")
        print(f"{'Algoritmo':<15} {'Coste':>9} {'Mediana (ms)':>14} {'Brecha (%)':>11}  Estado")
        for nombre_algoritmo, coste, tiempo, estado in resultados:
            coste_texto = "--" if coste is None else str(coste)
            tiempo_texto = "--" if tiempo is None else f"{tiempo * 1000:.3f}"
            brecha = calcular_brecha(coste, coste_optimo)
            print(f"{nombre_algoritmo:<15} {coste_texto:>9} {tiempo_texto:>14} {brecha:>11}  {estado}")


if __name__ == "__main__":
    for semilla in SEMILLAS:
        comparar(semilla)
    comparar_con_restricciones()
