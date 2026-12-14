from math import factorial
from random import Random
from xml.sax.saxutils import escape

import altair as alt
import pandas as pd
import streamlit as st

from algoritmos import LIMITE_FUERZA_BRUTA, algoritmos_disponibles, fuerza_bruta, greedy
from algoritmos import hungaro, resolver_asignacion
from comparacion import REPETICIONES, SEMILLAS, TAMANOS_EXPERIMENTO, calcular_brecha
from comparacion import resultados_con_restricciones, resultados_experimento
from datos import calcular_matriz_costes, escenarios, generar_datos, preparar_matriz, validar_datos


TAMANOS = ["Pequeño", "Mediano", "Grande"]


def mostrar_matriz(matriz, filas, columnas, prohibitivo=None, asignacion=None, cobertura=None,
                   minimo=None, anterior=None, marcar_ceros=False):
    tabla = pd.DataFrame(matriz, index=filas, columns=columnas)
    estilos = pd.DataFrame("", index=filas, columns=columnas)
    for i, fila in enumerate(matriz):
        for j, valor in enumerate(fila):
            if valor == prohibitivo:
                estilos.iat[i, j] = "background-color:#652B3D;color:#FFE3EA"
            elif minimo is not None and not cobertura[0][i] and not cobertura[1][j] and valor == minimo:
                estilos.iat[i, j] = "background-color:#6D5124;color:#FFF1CF;font-weight:bold"
            elif anterior is not None and valor != anterior[i][j]:
                estilos.iat[i, j] = "background-color:#6D5124;color:#FFF1CF"
            elif asignacion is not None and i < len(asignacion) and j == asignacion[i]:
                estilos.iat[i, j] = "background-color:#145845;color:#DCFFEE;font-weight:bold"
            elif cobertura is not None and (cobertura[0][i] or cobertura[1][j]):
                estilos.iat[i, j] = "background-color:#1C4768;color:#E8F3FF"
            elif marcar_ceros and valor == 0:
                estilos.iat[i, j] = "background-color:#243B52;color:#BCE8FF;font-weight:bold"
    tabla = tabla.style.apply(lambda _: estilos, axis=None)
    if prohibitivo is not None:
        tabla = tabla.format(lambda valor: "×" if valor == prohibitivo else str(valor))
    st.dataframe(tabla, width="stretch", height="auto")


def mostrar_terminal(aviones, puertas, asignacion):
    ocupantes = [None] * len(puertas)
    if asignacion is not None:
        for avion, puerta in enumerate(asignacion):
            ocupantes[puerta] = aviones[avion]

    por_fila = 6
    dos_lados = len(puertas) > por_fila
    altura = 334 if dos_lados else 207
    centro = 167 if dos_lados else 39
    separacion = 850 / min(len(puertas), por_fila)
    svg = [f'<svg viewBox="0 0 900 {altura}" width="100%" font-family="sans-serif" '
           'role="img" aria-label="Plano de la terminal">',
           f'<rect width="900" height="{altura}" rx="12" fill="#0E1E31"/>',
           f'<rect x="25" y="{centro - 18}" width="850" height="36" rx="8" fill="#204260"/>',
           f'<text x="450" y="{centro + 5}" fill="#C5E7FF" text-anchor="middle" font-size="14">TERMINAL</text>']
    for i, puerta in enumerate(puertas):
        avion = ocupantes[i]
        direccion = 1 if i < por_fila else -1
        x = 25 + (i % por_fila + 0.5) * separacion
        y = centro + direccion * 91
        if avion is not None:
            estado, color, fondo = "Asignada", "#6AE0AA", "#13392F"
        elif puerta[4]:
            estado, color, fondo = "Libre", "#A4B8CA", "#192B40"
        else:
            estado, color, fondo = "Ocupada", "#FF8F9F", "#432636"
        svg.append(f'<g text-anchor="middle" font-family="sans-serif"><title>{escape(puerta[0])} · {estado}</title>')
        svg.append(f'<path d="M {x} {centro + direccion * 18} V {y}" stroke="{color}" stroke-dasharray="4 4"/>')
        svg.append(f'<rect x="{x - 63}" y="{y - 43}" width="126" height="86" rx="8" fill="{fondo}" stroke="{color}"/>')
        svg.append(f'<text x="{x}" y="{centro + direccion * 33 + 4}" fill="{color}" font-size="13" font-weight="bold">{escape(puerta[0])}</text>')
        if avion is None:
            svg.append(f'<text x="{x}" y="{y + 4}" fill="{color}" font-size="13">{estado}</text>')
        else:
            escala = [0.65, 0.85, 1][avion[3] - 1]
            giro = 0 if direccion == 1 else 180
            detalle = f"{avion[0]} · {TAMANOS[avion[3] - 1]} · {avion[1] + avion[2]} pax"
            svg.append(f'<path fill="{color}" transform="translate({x},{y - 3}) rotate({giro}) scale({escala})" '
                       'd="M0 -25 Q4 -25 4 -14 L4 -6 L24 6 L24 10 L4 5 L4 17 L11 22 L11 25 L0 22 L-11 25 '
                       'L-11 22 L-4 17 L-4 5 L-24 10 L-24 6 L-4 -6 L-4 -14 Q-4 -25 0 -25 Z"/>')
            svg.append(f'<text x="{x}" y="{y + 35}" fill="#F0FFF8" font-size="11">{escape(detalle)}</text>')
        svg.append('</g>')
    svg.append('</svg>')
    st.image("".join(svg), width="stretch")
    st.markdown(":green-background[Asignada] · :gray-background[Libre] · :red-background[Ocupada]")


def mostrar_datos(aviones, puertas):
    tabla_aviones = pd.DataFrame(aviones, columns=["Avión", "Salida", "Conexión", "Tamaño"])
    tabla_aviones["Total de pasajeros"] = tabla_aviones["Salida"] + tabla_aviones["Conexión"]
    tabla_puertas = pd.DataFrame(puertas, columns=["Puerta", "Salida (m)", "Conexiones (m)",
                                                  "Tamaño máximo", "Disponible"])
    entero = st.column_config.NumberColumn(min_value=0, step=1, required=True)
    tamano = st.column_config.SelectboxColumn(options=[1, 2, 3], required=True)
    st.caption("Tamaños · 1 pequeño, 2 mediano, 3 grande. Aplica los cambios para recalcular la matriz.")
    revision = st.session_state.revision_datos
    with st.form("edicion_escenario"):
        st.markdown("**Aviones**")
        tabla_aviones = st.data_editor(tabla_aviones, hide_index=True, key=f"aviones_{revision}",
                                       disabled=["Avión", "Total de pasajeros"],
                                       column_config={"Salida": entero, "Conexión": entero, "Tamaño": tamano})
        st.markdown("**Puertas**")
        tabla_puertas = st.data_editor(tabla_puertas, hide_index=True, key=f"puertas_{revision}", disabled=["Puerta"],
                                       column_config={"Salida (m)": entero, "Conexiones (m)": entero,
                                                      "Tamaño máximo": tamano})
        aplicar = st.form_submit_button("Aplicar cambios")
    if aplicar:
        nuevos_aviones = tabla_aviones.drop(columns="Total de pasajeros").values.tolist()
        nuevas_puertas = tabla_puertas.values.tolist()
        error = validar_datos(nuevos_aviones, nuevas_puertas)
        if error:
            st.error(error)
        elif (nuevos_aviones, nuevas_puertas) != (aviones, puertas):
            st.session_state.datos_editados = nuevos_aviones, nuevas_puertas
            reiniciar_resultados()
            st.rerun()


def reiniciar_resultados():
    st.session_state.resultados_simulacion = {}
    st.session_state.revision_datos = st.session_state.get("revision_datos", 0) + 1


def mostrar_comparacion_costes(tabla):
    costes = tabla.dropna(subset=["Coste (pasajero-metros)"])
    if costes.empty:
        st.caption("No hay costes de asignaciones válidas para comparar.")
        return
    st.bar_chart(costes, x="Algoritmo", y="Coste (pasajero-metros)", color="Algoritmo", height=205,
                 alt="Costes de las asignaciones válidas de cada algoritmo")


def simulacion():
    st.header("Simulación del aeropuerto")
    opciones = {nombre: (aviones, puertas) for nombre, aviones, puertas in escenarios}
    aleatorio = "Escenario aleatorio"
    if "selector_escenario" not in st.session_state:
        st.session_state.selector_escenario = st.session_state.get("escenario_activo", next(iter(opciones)))
    nombre = st.sidebar.selectbox("Escenario", [*opciones, aleatorio], key="selector_escenario")
    if nombre != st.session_state.get("escenario_activo"):
        st.session_state.escenario_activo = nombre
        st.session_state.datos_editados = None
        reiniciar_resultados()

    if nombre == aleatorio:
        with st.sidebar.form("generar_escenario"):
            cantidad_aviones = st.number_input("Aviones", 1, 10, 3, step=1)
            cantidad_puertas = st.number_input("Puertas", 1, 12, 5, step=1)
            semilla = st.number_input("Semilla aleatoria", 0, 2**32 - 1,
                                     st.session_state.get("semilla_simulacion", 2026), step=1)
            if st.form_submit_button("Generar escenario"):
                st.session_state.semilla_simulacion = semilla
                st.session_state.datos_aleatorios = generar_datos(
                    cantidad_aviones, cantidad_puertas, Random(semilla), con_restricciones=True
                )
                st.session_state.datos_editados = None
                reiniciar_resultados()
        if "datos_aleatorios" not in st.session_state:
            st.info("Indica el número de aviones y puertas en el panel lateral y genera el escenario.")
            return
        aviones, puertas = st.session_state.datos_aleatorios
        nombre += f" · semilla {st.session_state.semilla_simulacion}"
    else:
        aviones, puertas = opciones[nombre]

    if st.session_state.datos_editados is not None:
        aviones, puertas = st.session_state.datos_editados
        nombre += " · datos editados"
    st.caption(nombre)
    error = validar_datos(aviones, puertas)
    if error:
        st.error(error)
        return
    matriz, indices, prohibitivo = preparar_matriz(aviones, puertas)
    conexiones = sum(avion[2] for avion in aviones)
    pasajeros = sum(avion[1] for avion in aviones) + conexiones
    indicadores = [("Aviones", len(aviones)), ("Puertas totales", len(puertas)),
                   ("Puertas disponibles", len(indices)), ("Pasajeros", pasajeros), ("En conexión", conexiones)]
    for columna, (etiqueta, valor) in zip(st.columns(5), indicadores):
        columna.metric(etiqueta, valor, border=True)

    algoritmos = dict(algoritmos_disponibles)
    disponibles = list(algoritmos)
    if len(indices) > LIMITE_FUERZA_BRUTA:
        disponibles = [etiqueta for etiqueta in algoritmos if algoritmos[etiqueta] is not fuerza_bruta]
        st.caption(f"Fuerza bruta se omite con más de {LIMITE_FUERZA_BRUTA} puertas disponibles.")
    seleccion, boton_ejecutar, boton_comparar = st.columns([3, 1, 1], vertical_alignment="bottom")
    elegido = seleccion.selectbox("Algoritmo", disponibles, index=len(disponibles) - 1)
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
        elif algoritmos[elegido] is greedy and coste_optimo is None:
            st.warning("Asignación válida · optimalidad sin certificar")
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
            if algoritmos[etiqueta] is greedy and coste is not None:
                if coste_optimo is None:
                    estado = "Válida · optimalidad sin certificar"
                else:
                    estado = "Subóptima" if coste > coste_optimo else "Coincide con el óptimo"
            filas.append([etiqueta, coste, None if tiempo is None else tiempo * 1000, estado,
                          calcular_brecha(coste, coste_optimo)])
        tabla = pd.DataFrame(filas, columns=["Algoritmo", "Coste (pasajero-metros)", "Tiempo (ms)",
                                            "Estado", "Brecha (%)"])
        st.dataframe(tabla, hide_index=True,
                     column_config={"Tiempo (ms)": st.column_config.NumberColumn(format="%.3f")})
        coste_greedy = resultados.get("Greedy", (None, None))[1]
        if coste_greedy is not None and coste_greedy > 0 and coste_optimo is not None:
            reduccion = f"{100 * (coste_greedy - coste_optimo) / coste_greedy:.2f}".replace(".", ",")
            st.caption(f"Reducción del coste óptimo respecto a Greedy · {reduccion} %")
        if len(resultados) > 1:
            with st.expander("Comparación gráfica de costes"):
                mostrar_comparacion_costes(tabla)

    pestana_matriz, pestana_asignacion, pestana_datos = st.tabs(["Matriz de costes", "Asignación", "Aviones y puertas"])
    with pestana_matriz:
        st.caption("Pasajero-metros · × Incompatible · Verde: pareja seleccionada")
        if len(matriz) > len(aviones):
            st.caption("Las filas ficticias tienen coste cero y representan puertas libres al resolver la matriz cuadrada.")
        if len(indices) < len(aviones):
            st.warning("Hay menos puertas disponibles que aviones. No existe una asignación completa.")
        filas = [avion[0] for avion in aviones]
        filas += [f"Ficticia {i + 1}" for i in range(len(matriz) - len(aviones))]
        columnas = [puertas[indice][0] for indice in indices]
        seleccionadas = [indices.index(indice) for indice in asignacion] if asignacion is not None else None
        if columnas:
            mostrar_matriz(matriz, filas, columnas, prohibitivo, seleccionadas)
        with st.expander("Cómo se representan las incompatibilidades"):
            st.write("La penalización interna M es uno más que n por el mayor coste permitido. "
                     "Por tanto, una sola incompatibilidad cuesta más que cualquier asignación completamente válida.")
    with pestana_asignacion:
        if asignacion is None:
            st.caption("El algoritmo seleccionado todavía no tiene una asignación válida para este escenario.")
        else:
            parejas = [[avion[0], puertas[puerta][0], matriz[i][seleccionadas[i]]]
                       for i, (avion, puerta) in enumerate(zip(aviones, asignacion))]
            st.dataframe(pd.DataFrame(parejas, columns=["Avión", "Puerta", "Coste individual"]), hide_index=True)
            st.caption(f"Coste total · {sum(pareja[2] for pareja in parejas)} pasajero-metros")
    with pestana_datos:
        mostrar_datos(aviones, puertas)


def explicar_hungaro():
    st.header("Método húngaro paso a paso")
    ejemplo = st.selectbox("Ejemplo", ["Ajuste de una matriz 3 × 3", "Aeropuerto original"])
    if ejemplo == "Aeropuerto original":
        _, datos_aviones, datos_puertas = escenarios[0]
        aviones = [avion[0] for avion in datos_aviones]
        puertas = [puerta[0] for puerta in datos_puertas]
        original = calcular_matriz_costes(datos_aviones, datos_puertas)
    else:
        aviones = ["A", "B", "C"]
        puertas = ["G1", "G2", "G3"]
        original = [[4, 1, 3], [2, 0, 5], [3, 2, 2]]
    pasos = []
    asignacion, coste = hungaro(original, pasos=pasos)

    etapas = [f"{i + 1} · {paso['titulo']}" for i, paso in enumerate(pasos)]
    numero = st.selectbox("Paso del algoritmo", range(len(pasos)), format_func=lambda i: etapas[i], key=f"paso_{ejemplo}")
    paso = pasos[numero]
    titulo = paso["titulo"]
    minimo = anterior = None
    if titulo == "Matriz original":
        st.write("Cada celda indica el coste de asignar un avión a una puerta.")
    elif titulo == "Reducción de filas":
        st.write("Se resta el mínimo de cada fila. Todas las asignaciones completas usan una celda "
                 "por fila, así que sus costes bajan en la misma cantidad.")
    elif titulo == "Reducción de columnas":
        st.write("Se resta el mínimo de cada columna. Todas las asignaciones completas usan una celda "
                 "por columna, por lo que conservan el mismo orden por coste.")
    elif titulo == "Emparejamiento de ceros":
        parejas = sum(columna != -1 for columna in paso["asignacion"])
        st.write(f"El camino aumentante alterna parejas nuevas y existentes entre una fila libre y una columna libre. "
                 f"Invertir el camino deja {parejas} parejas independientes.")
    elif titulo == "Cobertura mínima":
        filas, columnas = paso["cobertura"]
        nombres_filas = ", ".join(avion for avion, cubierta in zip(aviones, filas) if cubierta) or "ninguna"
        nombres_columnas = ", ".join(puerta for puerta, cubierta in zip(puertas, columnas) if cubierta) or "ninguna"
        st.write(f"Líneas de cobertura · Filas: {nombres_filas} · Columnas: {nombres_columnas}.")
        minimo = pasos[numero + 1]["minimo"]
        st.caption(f"Las filas no alcanzadas y las columnas alcanzadas cubren todos los ceros con una línea "
                   f"por pareja del emparejamiento máximo. El mínimo descubierto es {minimo}.")
    elif titulo == "Ajuste de la matriz":
        anterior = pasos[numero - 1]["matriz"]
        st.write(f"Se resta {paso['minimo']} de las celdas sin cubrir y se suma en las intersecciones de dos líneas. "
                 "Así aparece al menos un cero nuevo y se puede repetir la búsqueda.")
    elif titulo == "Asignación final":
        st.write("Una asignación completa de ceros es óptima: la matriz reducida tiene costes no negativos "
                 "y las transformaciones conservan las diferencias de coste.")
    else:
        st.write("Se suman las celdas elegidas usando los costes de entrada.")
    mostrar_matriz(paso["matriz"], aviones, puertas, asignacion=paso["asignacion"], cobertura=paso["cobertura"],
                   minimo=minimo, anterior=anterior, marcar_ceros=True)
    st.caption("Verde: pareja · Azul: cobertura o cero · Amarillo: mínimo descubierto o celda ajustada")

    st.subheader("Asignación final")
    with st.container(border=True):
        parejas = [f"{avion} → {puertas[indice]}" for avion, indice in zip(aviones, asignacion)]
        sumandos = [str(original[i][indice]) for i, indice in enumerate(asignacion)]
        st.markdown("**" + " · ".join(parejas) + "**")
        st.success(f"Coste sobre la matriz original · {' + '.join(sumandos)} = {coste}")


def eficiencia():
    st.header("Análisis de eficiencia")
    tamanos_posibles = [*range(1, 11), 15, 20, 30, 40, 50, 75, 100]
    with st.form("configuracion_experimentos"):
        tamanos = st.multiselect("Tamaños de matriz", tamanos_posibles, default=list(TAMANOS_EXPERIMENTO), max_selections=8)
        semillas_texto = st.text_input("Semillas separadas por comas", ", ".join(map(str, SEMILLAS)))
        repeticiones = st.slider("Repeticiones por algoritmo", 1, 7, REPETICIONES)
        ejecutar = st.form_submit_button("Ejecutar experimentos", type="primary")
    if ejecutar:
        try:
            semillas = [int(semilla.strip()) for semilla in semillas_texto.split(",")]
        except ValueError:
            semillas = []
        if not tamanos or not 1 <= len(semillas) <= 3 or len(set(semillas)) != len(semillas) or any(
            semilla < 0 or semilla > 2**32 - 1 for semilla in semillas
        ):
            st.error("Selecciona al menos un tamaño e indica entre una y tres semillas enteras distintas de 0 a 4 294 967 295.")
        else:
            progreso = st.progress(0, text="Midiendo los algoritmos…")
            experimentos = {}
            for i, semilla in enumerate(semillas):
                experimentos[semilla] = list(resultados_experimento(semilla, sorted(tamanos), repeticiones))
                progreso.progress((i + 1) / (len(semillas) + 1), text=f"Semilla {semilla} medida")
            st.session_state.experimentos = experimentos
            st.session_state.experimentos_restringidos = list(resultados_con_restricciones(repeticiones))
            st.session_state.repeticiones_medidas = repeticiones
            progreso.empty()

    if "experimentos" in st.session_state:
        experimentos = st.session_state.experimentos
        st.caption(f"Mediana de {st.session_state.repeticiones_medidas} ejecuciones por algoritmo e instancia. "
                   f"Semillas ejecutadas: {', '.join(map(str, experimentos))}.")
        semilla = st.selectbox("Semilla mostrada", list(experimentos))
        filas = []
        for n, posibles, optimo, resultados in experimentos[semilla]:
            for algoritmo, coste, tiempo, estado in resultados:
                if algoritmo == "Greedy" and coste is not None and optimo is not None:
                    estado = "Subóptima" if coste > optimo else "Coincide con el óptimo"
                filas.append([n, semilla, algoritmo, None if tiempo is None else tiempo * 1000, coste,
                              estado, calcular_brecha(coste, optimo), str(posibles)])
        mediciones = pd.DataFrame(filas, columns=["Tamaño", "Semilla", "Algoritmo", "Tiempo (ms)",
                                                 "Coste (pasajero-metros)", "Estado", "Brecha (%)", "Asignaciones n!"])
        st.subheader("Tiempos medidos")
        tiempos = mediciones[mediciones["Tiempo (ms)"] > 0]
        grafica = alt.Chart(tiempos).mark_line(point=True).encode(
            x=alt.X("Tamaño:Q", title="Aviones y puertas (n)"),
            y=alt.Y("Tiempo (ms):Q", title="Mediana (ms) · escala logarítmica", scale=alt.Scale(type="log")),
            color="Algoritmo:N",
            tooltip=["Algoritmo:N", "Tamaño:Q", alt.Tooltip("Tiempo (ms):Q", format=".3f")],
        ).properties(height=320)
        st.altair_chart(grafica, width="stretch", alt="Medianas medidas de cada algoritmo según el tamaño de la matriz")
        st.caption(f"Fuerza bruta solo se mide hasta {LIMITE_FUERZA_BRUTA} filas. Las ejecuciones omitidas figuran en la tabla.")
        st.dataframe(mediciones, hide_index=True,
                     column_config={"Tiempo (ms)": st.column_config.NumberColumn(format="%.3f")})

        st.subheader("Calidad de las soluciones")
        tamano = st.selectbox("Tamaño para comparar los costes", [n for n, *_ in experimentos[semilla]])
        instancia = mediciones[mediciones["Tamaño"] == tamano]
        mostrar_comparacion_costes(instancia)
        brecha = instancia[instancia["Algoritmo"] == "Greedy"]["Brecha (%)"].iloc[0]
        if brecha != "n/d":
            st.caption(f"Brecha de Greedy para esta instancia · {brecha} %")
        st.caption("La brecha divide la diferencia de costes por el óptimo. La reducción respecto a Greedy divide por el coste de Greedy.")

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
    st.caption("La entrada ocupa O(n²). El espacio auxiliar de la tabla es adicional. La variante de clase del húngaro "
               "tiene cota O(n⁴). Otras implementaciones alcanzan O(n³).")
    with st.expander("Crecimiento teórico de las cotas"):
        crecimiento = pd.DataFrame([[n, n**2, n**4, n * factorial(n)] for n in range(1, 13)],
                                   columns=["n", "n²", "n⁴", "n · n!"])
        datos = crecimiento.melt(id_vars="n", var_name="Expresión", value_name="Magnitud")
        grafica = alt.Chart(datos).mark_line(point=True).encode(
            x="n:Q", y=alt.Y("Magnitud:Q", scale=alt.Scale(type="log")), color="Expresión:N",
        ).properties(height=240)
        st.altair_chart(grafica, width="stretch", alt="Comparación teórica de n al cuadrado, n a la cuarta y n por n factorial")
        st.caption("Magnitudes de las expresiones, en escala logarítmica. Cada curva ilustra el crecimiento de una cota.")


st.set_page_config(page_title="AeroMatch", layout="wide")
st.title("AeroMatch")
st.caption("Optimización de asignación de aviones a puertas de embarque.")
apartado = st.sidebar.radio("Apartados", ["Simulación", "Método húngaro", "Análisis de eficiencia"])
st.sidebar.caption("Estructura de Datos y Algoritmos II · Ingeniería Matemática · UAX")
if apartado == "Simulación":
    simulacion()
elif apartado == "Método húngaro":
    explicar_hungaro()
else:
    eficiencia()
