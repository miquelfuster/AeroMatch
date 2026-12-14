from algoritmos import algoritmos_disponibles, greedy, hungaro, resolver_asignacion
from datos import escenarios, preparar_matriz


def mostrar_escenario(nombre, aviones, puertas):
    matriz, indices_puertas, prohibitivo = preparar_matriz(aviones, puertas)
    print(f"\n{nombre}")
    print("Matriz de costes (pasajero-metros, X = incompatible)")
    print("Avión", *(puertas[indice][0] for indice in indices_puertas), sep="\t")
    for i, fila in enumerate(matriz):
        etiqueta = aviones[i][0] if i < len(aviones) else "Ficticia"
        costes = ["X" if coste == prohibitivo else coste for coste in fila]
        print(etiqueta, *costes, sep="\t")

    coste_greedy = coste_optimo = None
    for nombre_algoritmo, algoritmo in algoritmos_disponibles:
        asignacion, coste, tiempo, estado = resolver_asignacion(
            algoritmo, matriz, indices_puertas, len(aviones), prohibitivo
        )
        if algoritmo is greedy:
            coste_greedy = coste
        elif algoritmo is hungaro:
            coste_optimo = coste
        print(f"{nombre_algoritmo}: {estado}")
        if asignacion is not None:
            for avion, puerta in enumerate(asignacion):
                print(f"  {aviones[avion][0]} -> {puertas[puerta][0]}")
            print(f"  Coste total: {coste} pasajero-metros")
        if tiempo is not None:
            print(f"  Tiempo: {tiempo * 1000:.3f} ms")

    if coste_greedy is not None and coste_greedy > 0 and coste_optimo is not None:
        reduccion = 100 * (coste_greedy - coste_optimo) / coste_greedy
        porcentaje = f"{reduccion:.2f}".replace(".", ",")
        print(f"Reducción del coste óptimo respecto a Greedy: {porcentaje} %")


if __name__ == "__main__":
    for escenario in escenarios:
        mostrar_escenario(*escenario)
