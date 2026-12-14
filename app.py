from random import Random

import altair as alt
import pandas as pd
import streamlit as st

from algoritmos import LIMITE_FUERZA_BRUTA, algoritmos_disponibles, fuerza_bruta, greedy
from algoritmos import hungaro, resolver_asignacion
from comparacion import REPETICIONES, SEMILLAS, calcular_brecha
from comparacion import resultados_con_restricciones, resultados_experimento
from datos import escenarios, generar_datos, preparar_matriz


TAMANOS = ["Pequeño", "Mediano", "Grande"]


def mostrar_matriz(matriz, filas, columnas, prohibitivo=None, asignacion=None, cobertura=None):
    tabla = pd.DataFrame(matriz, index=filas, columns=columnas)
    estilos = pd.DataFrame("", index=filas, columns=columnas)
    for i, fila in enumerate(matriz):
        for j, valor in enumerate(fila):
            if valor == prohibitivo:
                estilos.iat[i, j] = "background-color:#652B3D;color:#FFE3EA"
            elif asignacion is not None and i < len(asignacion) and j == asignacion[i]:
                estilos.iat[i, j] = "background-color:#145845;color:#DCFFEE;font-weight:bold"
            elif cobertura is not None and (cobertura[0][i] or cobertura[1][j]):
                estilos.iat[i, j] = "background-color:#1C4768;color:#E8F3FF"
    tabla = tabla.style.apply(lambda _: estilos, axis=None)
    if prohibitivo is not None:
        tabla = tabla.format(lambda valor: "×" if valor == prohibitivo else str(valor))
    st.dataframe(tabla, width="stretch", height="auto")


def mostrar_terminal(aviones, puertas, asignacion):
    ocupantes = [None] * len(puertas)
    if asignacion is not None:
        for avion, puerta in enumerate(asignacion):
            ocupantes[puerta] = aviones[avion]

    for inicio in range(0, len(puertas), 4):
        columnas = st.columns(4)
        for columna, indice in zip(columnas, range(inicio, min(inicio + 4, len(puertas)))):
            puerta = puertas[indice]
            avion = ocupantes[indice]
            with columna.container(border=True):
                st.markdown(f"**Puerta {puerta[0]}**")
                if avion is not None:
                    st.markdown(":green-background[Asignada]")
                    st.write(f"Avión {avion[0]} · {TAMANOS[avion[3] - 1]} · {avion[1] + avion[2]} pasajeros")
                elif puerta[4]:
                    st.markdown(":blue-background[Libre]")
                    st.caption(f"Tamaño máximo · {TAMANOS[puerta[3] - 1]}")
                else:
                    st.markdown(":red-background[Ocupada]")
                    st.caption(f"Tamaño máximo · {TAMANOS[puerta[3] - 1]}")


def mostrar_datos(aviones, puertas):
    datos_aviones = [[a[0], TAMANOS[a[3] - 1], a[1], a[2], a[1] + a[2]] for a in aviones]
    datos_puertas = [[p[0], TAMANOS[p[3] - 1], p[1], p[2], "Disponible" if p[4] else "Ocupada"]
                     for p in puertas]
    st.markdown("**Aviones**")
    st.dataframe(pd.DataFrame(datos_aviones, columns=["Avión", "Tamaño", "Salida", "Conexión", "Pasajeros"]),
                 hide_index=True)
    st.markdown("**Puertas**")
    st.dataframe(pd.DataFrame(datos_puertas, columns=["Puerta", "Tamaño máximo", "Salida (m)",
                                                    "Conexiones (m)", "Disponibilidad"]), hide_index=True)


def simulacion():
    st.title("Simulación de terminal")
    opciones = {nombre: (aviones, puertas) for nombre, aviones, puertas in escenarios}
    aleatorio = "Escenario aleatorio"
    if "selector_escenario" not in st.session_state:
        st.session_state.selector_escenario = st.session_state.get("escenario_activo", next(iter(opciones)))
    nombre = st.sidebar.selectbox("Escenario", [*opciones, aleatorio], key="selector_escenario")
    if nombre != st.session_state.get("escenario_activo"):
        st.session_state.escenario_activo = nombre
        st.session_state.resultados_simulacion = {}

    if nombre == aleatorio:
        with st.sidebar.form("generar_escenario"):
            cantidad_aviones = st.number_input("Aviones", 1, 10, 3, step=1)
            cantidad_puertas = st.number_input("Puertas", 1, 12, 5, step=1)
            if st.form_submit_button("Generar escenario"):
                st.session_state.datos_aleatorios = generar_datos(
                    cantidad_aviones, cantidad_puertas, Random(), con_restricciones=True
                )
                st.session_state.resultados_simulacion = {}
        if "datos_aleatorios" not in st.session_state:
            st.info("Indica el número de aviones y puertas en el panel lateral y genera el escenario.")
            return
        aviones, puertas = st.session_state.datos_aleatorios
    else:
        aviones, puertas = opciones[nombre]

    matriz, indices, prohibitivo = preparar_matriz(aviones, puertas)
    pasajeros = sum(avion[1] + avion[2] for avion in aviones)
    indicadores = [("Aviones", len(aviones)), ("Puertas totales", len(puertas)),
                   ("Puertas disponibles", len(indices)), ("Pasajeros", pasajeros)]
    for columna, (etiqueta, valor) in zip(st.columns(4), indicadores):
        columna.metric(etiqueta, valor, border=True)

    algoritmos = dict(algoritmos_disponibles)
    if len(indices) > LIMITE_FUERZA_BRUTA:
        algoritmos = {etiqueta: funcion for etiqueta, funcion in algoritmos.items() if funcion is not fuerza_bruta}
        st.caption(f"Fuerza bruta se omite con más de {LIMITE_FUERZA_BRUTA} puertas disponibles.")
    seleccion, boton_ejecutar, boton_comparar = st.columns([3, 1, 1], vertical_alignment="bottom")
    elegido = seleccion.selectbox("Algoritmo", list(algoritmos), index=len(algoritmos) - 1)
    ejecutar = boton_ejecutar.button("Ejecutar", type="primary", width="stretch")
    comparar = boton_comparar.button("Comparar", width="stretch")
    resultados = st.session_state.resultados_simulacion
    if ejecutar or comparar:
        for etiqueta in algoritmos if comparar else [elegido]:
            resultados[etiqueta] = resolver_asignacion(
                algoritmos[etiqueta], matriz, indices, len(aviones), prohibitivo
            )

    coste_optimo = None
    for etiqueta, (_, coste, _, _) in resultados.items():
        if algoritmos[etiqueta] is not greedy and coste is not None:
            coste_optimo = coste

    asignacion = None
    if elegido in resultados:
        asignacion, coste, tiempo, estado = resultados[elegido]
        if asignacion is None:
            st.error(estado)
        elif algoritmos[elegido] is greedy and coste_optimo is not None:
            if coste > coste_optimo:
                st.warning("Asignación válida · subóptima")
            else:
                st.success("Asignación válida · coincide con el óptimo")
        else:
            st.success(estado)

    st.subheader("Terminal")
    mostrar_terminal(aviones, puertas, asignacion)

    if resultados:
        st.subheader("Resultados")
        filas = []
        for etiqueta, (_, coste, tiempo, estado) in resultados.items():
            if algoritmos[etiqueta] is greedy and coste is not None and coste_optimo is not None:
                estado = "Subóptima" if coste > coste_optimo else "Coincide con el óptimo"
            filas.append([etiqueta, coste, None if tiempo is None else tiempo * 1000, estado,
                          calcular_brecha(coste, coste_optimo)])
        st.dataframe(pd.DataFrame(filas, columns=["Algoritmo", "Coste (pasajero-metros)", "Tiempo (ms)",
                                                 "Estado", "Brecha (%)"]), hide_index=True,
                     column_config={"Tiempo (ms)": st.column_config.NumberColumn(format="%.3f")})
        coste_greedy = resultados.get("Greedy", (None, None))[1]
        if coste_greedy is not None and coste_greedy > 0 and coste_optimo is not None:
            reduccion = f"{100 * (coste_greedy - coste_optimo) / coste_greedy:.2f}".replace(".", ",")
            st.caption(f"Reducción del coste óptimo respecto a Greedy · {reduccion} %")

    pestana_matriz, pestana_datos = st.tabs(["Matriz de costes", "Aviones y puertas"])
    with pestana_matriz:
        st.caption("× Incompatible · Las filas ficticias dejan puertas libres · Verde: asignación mostrada")
        filas = [avion[0] for avion in aviones]
        filas += [f"Ficticia {i + 1}" for i in range(len(matriz) - len(aviones))]
        columnas = [puertas[indice][0] for indice in indices]
        seleccionadas = [indices.index(indice) for indice in asignacion] if asignacion is not None else None
        mostrar_matriz(matriz, filas, columnas, prohibitivo, seleccionadas)
    with pestana_datos:
        mostrar_datos(aviones, puertas)


def explicar_hungaro():
    st.title("Método húngaro")
    st.caption("Ejemplo de tres aviones y tres puertas que requiere un ajuste.")
    aviones = ["A", "B", "C"]
    puertas = ["G1", "G2", "G3"]
    original = [[4, 1, 3], [2, 0, 5], [3, 2, 2]]
    pasos = []
    asignacion, coste = hungaro(original, pasos=pasos)

    etapas = [f"{i + 1} · {paso['titulo']}" for i, paso in enumerate(pasos)]
    numero = st.selectbox("Paso del algoritmo", range(len(pasos)), format_func=lambda i: etapas[i])
    paso = pasos[numero]
    titulo = paso["titulo"]
    if titulo == "Matriz original":
        st.write("Cada celda indica el coste de asignar un avión a una puerta.")
    elif titulo == "Reducción de filas":
        st.write("Se resta el menor valor de cada fila a todas sus celdas.")
    elif titulo == "Reducción de columnas":
        st.write("Se resta el menor valor de cada columna a todas sus celdas.")
    elif titulo == "Emparejamiento de ceros":
        st.write("Un camino aumentante permite añadir una pareja sin repetir filas ni columnas. Los ceros emparejados se marcan en verde.")
    elif titulo == "Cobertura mínima":
        filas, columnas = paso["cobertura"]
        nombres_filas = ", ".join(avion for avion, cubierta in zip(aviones, filas) if cubierta) or "ninguna"
        nombres_columnas = ", ".join(puerta for puerta, cubierta in zip(puertas, columnas) if cubierta) or "ninguna"
        st.write(f"Líneas de cobertura · Filas: {nombres_filas} · Columnas: {nombres_columnas}.")
        st.caption("Se cubren las filas no alcanzadas y las columnas alcanzadas en la búsqueda alternante.")
    else:
        minimo = paso["minimo"]
        st.write(f"El mínimo sin cubrir era {minimo}. Se resta de las celdas sin cubrir y se suma en las intersecciones de dos líneas.")
    mostrar_matriz(paso["matriz"], aviones, puertas, asignacion=paso["asignacion"], cobertura=paso["cobertura"])

    st.subheader("Asignación final")
    with st.container(border=True):
        parejas = [f"{avion} → {puertas[indice]}" for avion, indice in zip(aviones, asignacion)]
        sumandos = [str(original[i][indice]) for i, indice in enumerate(asignacion)]
        st.markdown("**" + " · ".join(parejas) + "**")
        st.success(f"Coste sobre la matriz original · {' + '.join(sumandos)} = {coste}")


def eficiencia():
    st.title("Análisis de eficiencia")
    st.caption(f"Semillas {', '.join(map(str, SEMILLAS))} · Medianas de {REPETICIONES} ejecuciones por algoritmo")
    if st.button("Ejecutar experimentos", type="primary"):
        with st.spinner("Midiendo los algoritmos en las mismas instancias…"):
            st.session_state.experimentos = {semilla: list(resultados_experimento(semilla)) for semilla in SEMILLAS}
            st.session_state.experimentos_restringidos = list(resultados_con_restricciones())

    if "experimentos" in st.session_state:
        semilla = st.selectbox("Semilla", SEMILLAS)
        filas = []
        for n, posibles, optimo, resultados in st.session_state.experimentos[semilla]:
            for algoritmo, coste, tiempo in resultados:
                filas.append([n, algoritmo, tiempo * 1000, coste, calcular_brecha(coste, optimo), str(posibles)])
        mediciones = pd.DataFrame(filas, columns=["Tamaño", "Algoritmo", "Tiempo (ms)",
                                                 "Coste (pasajero-metros)", "Brecha (%)", "Asignaciones n!"])
        st.subheader("Tiempos medidos")
        tiempos = mediciones[mediciones["Tiempo (ms)"] > 0]
        grafica = alt.Chart(tiempos).mark_line(point=True).encode(
            x=alt.X("Tamaño:Q", title="Aviones y puertas (n)"),
            y=alt.Y("Tiempo (ms):Q", title="Mediana (ms) · escala logarítmica", scale=alt.Scale(type="log")),
            color="Algoritmo:N",
            tooltip=["Algoritmo:N", "Tamaño:Q", alt.Tooltip("Tiempo (ms):Q", format=".3f")],
        ).properties(height=320)
        st.altair_chart(grafica, width="stretch", alt="Medianas medidas de cada algoritmo según el tamaño de la matriz")
        st.caption(f"Fuerza bruta solo se mide hasta {LIMITE_FUERZA_BRUTA} filas. La brecha se calcula respecto al coste óptimo.")
        st.dataframe(mediciones, hide_index=True,
                     column_config={"Tiempo (ms)": st.column_config.NumberColumn(format="%.3f")})

        with st.expander("Comparación en escenarios con restricciones"):
            filas = []
            for nombre, aviones, puertas, optimo, resultados in st.session_state.experimentos_restringidos:
                for algoritmo, coste, tiempo, estado in resultados:
                    filas.append([nombre, aviones, puertas, algoritmo, coste, None if tiempo is None else tiempo * 1000,
                                  calcular_brecha(coste, optimo), estado])
            tabla = pd.DataFrame(filas, columns=["Escenario", "Aviones", "Puertas disponibles", "Algoritmo",
                                                "Coste (pasajero-metros)", "Tiempo (ms)", "Brecha (%)", "Estado"])
            st.dataframe(tabla, hide_index=True,
                         column_config={"Tiempo (ms)": st.column_config.NumberColumn(format="%.3f")})

    st.subheader("Complejidad teórica")
    st.table(pd.DataFrame([
        ["Greedy", "O(n²)", "O(n)"],
        ["Fuerza bruta", "O(n · n!)", "O(n)"],
        ["Método húngaro", "O(n⁴)", "O(n²)"],
    ], columns=["Algoritmo", "Tiempo en el peor caso", "Espacio auxiliar"]))
    st.caption("n es el tamaño de la matriz cuadrada. Estas cotas corresponden a los algoritmos sin registrar pasos.")


st.set_page_config(page_title="AeroMatch", layout="wide")
st.html("<style>[data-testid='stMainBlockContainer'] {padding-top: 2.7rem; max-width: 90rem;}</style>")
st.sidebar.title("AeroMatch")
apartado = st.sidebar.radio("Apartados", ["Simulación", "Método húngaro", "Análisis de eficiencia"])
if apartado == "Simulación":
    simulacion()
elif apartado == "Método húngaro":
    explicar_hungaro()
else:
    eficiencia()
