from comparacion import calcular_brecha, porcentaje, resolver_varios, validar_optimo
from datos import escenarios_web_conexiones, escenarios_limite, preparar_matriz_conexiones


def mostrar_escenario(nombre, aviones, puertas):
    matriz, indices_puertas, prohibitivo = preparar_matriz_conexiones(aviones, puertas)
    print(f"\n{nombre}")
    print("Matriz de costes (pasajero-metros, X = incompatible)")
    print("Avión", *(puertas[indice][0] for indice in indices_puertas), sep="\t")
    for i, fila in enumerate(matriz):
        etiqueta = aviones[i][0] if i < len(aviones) else "Ficticia"
        costes = ["X" if coste == prohibitivo else coste for coste in fila]
        print(etiqueta, *costes, sep="\t")

    resultados = resolver_varios(matriz, indices_puertas, len(aviones), prohibitivo)
    coste_greedy = resultados["Greedy"][1]
    coste_optimo = validar_optimo(resultados)
    for nombre_algoritmo, (asignacion, coste, tiempo, estado) in resultados.items():
        print(f"{nombre_algoritmo}: {estado}")
        if asignacion is not None:
            for avion, puerta in enumerate(asignacion):
                print(f"  {aviones[avion][0]} -> {puertas[puerta][0]}")
            print(f"  Coste total: {coste} pasajero-metros")
        if tiempo is not None:
            print(f"  Tiempo: {tiempo * 1000:.3f} ms")

    if coste_greedy is not None and coste_optimo is not None:
        reduccion = porcentaje(coste_greedy - coste_optimo, coste_greedy)
        print(f"Reducción respecto a Greedy: {reduccion} %")
        print(f"Brecha respecto al óptimo: {calcular_brecha(coste_greedy, coste_optimo)} %")


if __name__ == "__main__":
    for nombre, (aviones, puertas) in escenarios_web_conexiones().items():
        mostrar_escenario(nombre, aviones, puertas)
    for escenario in escenarios_limite():
        mostrar_escenario(*escenario)
