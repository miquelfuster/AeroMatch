from random import Random
from xml.sax.saxutils import escape

import altair as alt
import pandas as pd
import streamlit as st

from algoritmos import algoritmos_disponibles, hungaro, resolver_asignacion
from comparacion import SEMILLAS, TAMANOS_EXPERIMENTO, calcular_brecha, porcentaje
from comparacion import resolver_varios, resultados_experimento, validar_optimo
from datos import escenarios, generar_datos, preparar_matriz, validar_datos, validar_manual


GREEDY, BRUTA, HUNGARO = [nombre for nombre, _ in algoritmos_disponibles]
ALEATORIO = "Escenario aleatorio"
AZUL, VERDE, ROJO = "#7BCBFF", "#6AE0AA", "#FF91A0"
estado = st.session_state


def mostrar_terminal(aviones, puertas, asignacion):
    ocupantes = {j: aviones[i][0] for i, j in enumerate(asignacion or [])}
    dos_lados = len(puertas) > 6
    por_lado = (len(puertas) + 1) // 2 if dos_lados else len(puertas)
    ancho = max(540, 112 * por_lado + 24)
    centro = 148 if dos_lados else 30
    alto = centro + 148
    silueta = ("M0 -23 Q4 -23 4 -14 V-6 L23 6 V10 L4 5 L3 15 L9 20 V22 "
               "L0 19 L-9 22 V20 L-3 15 L-4 5 L-23 10 V6 L-4 -6 V-14 Q-4 -23 0 -23Z")
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}"
      font-family="system-ui, sans-serif" text-anchor="middle" fill="#E8F3FF">
      <rect width="100%" height="100%" rx="12" fill="#10263B"/>
      <rect x="12" y="{centro-17}" width="{ancho-24}" height="34" rx="8" fill="#244760" stroke="#52758F"/>
      <text x="{ancho/2}" y="{centro+5}" font-size="13" letter-spacing="3">TERMINAL</text>"""]
    for j, puerta in enumerate(puertas):
        lado = 1 if j < por_lado else -1
        cantidad = por_lado if lado == 1 else len(puertas) - por_lado
        x = 12 + (j % por_lado + 0.5) * (ancho - 24) / cantidad
        avion = ocupantes.get(j)
        if avion is not None:
            color, texto = VERDE, avion
        elif puerta[4]:
            color, texto = AZUL, "Libre"
        else:
            color, texto = ROJO, "Ocupada"
        svg.append(f"""
          <path d="M{x} {centro+lado*17} v{lado*30}" stroke="#52758F" stroke-width="2"/>
          <rect x="{x-38}" y="{centro+lado*83-36}" width="76" height="72" rx="9"
                fill="#0C1D2E" stroke="{color}" stroke-opacity=".55"/>
          <text x="{x}" y="{centro+lado*34+5}" fill="{color}" font-size="15" font-weight="700">{escape(puerta[0])}</text>
          <text x="{x}" y="{centro+lado*130+5}" fill="{color}" font-size="14">{escape(texto)}</text>""")
        if avion is not None:
            giro = 0 if lado == 1 else 180
            svg.append(f'<path d="{silueta}" transform="translate({x} {centro+lado*83}) rotate({giro})" fill="{color}"/>')
    st.image("".join(svg) + "</svg>", width="stretch")
    if asignacion:
        st.caption(" · ".join(f"{aviones[i][0]} → {puertas[j][0]}" for i, j in enumerate(asignacion)))
    else:
        st.caption("Aviones sin asignar · " + ", ".join(avion[0] for avion in aviones))


def mostrar_matriz(matriz, filas, columnas, prohibitivo=None, asignacion=None, cobertura=None,
                   minimo=None, anterior=None, marcar_ceros=False):
    valores, estilos = [], []
    for i, fila in enumerate(matriz):
        valores.append([])
        estilos.append([])
        for j, valor in enumerate(fila):
            fondo = ""
            texto = str(valor)
            if cobertura:
                if cobertura[0][i] or cobertura[1][j]:
                    fondo = "#214B70"
                elif valor == minimo:
                    fondo = "#79501A"
            elif asignacion and i < len(asignacion) and j == asignacion[i]:
                fondo = "#19634F"
            elif anterior is not None and valor != anterior[i][j]:
                fondo = "#79501A"
            elif marcar_ceros and valor == 0:
                fondo = "#214B70"
            if valor == prohibitivo:
                texto, fondo = "X", "#813248"
            valores[i].append(texto)
            estilos[i].append(f"background-color: {fondo}" if fondo else "")
    tabla = pd.DataFrame(valores, index=filas, columns=columnas)
    colores = pd.DataFrame(estilos, index=filas, columns=columnas)
    st.dataframe(tabla.style.apply(lambda _: colores, axis=None))


def escenario_aleatorio():
    parametros = estado.get("parametros", (3, 5, 2026))
    with st.form("generador", border=False):
        a, b, c, d = st.columns(4, vertical_alignment="bottom")
        cantidad = a.number_input("Aviones", 1, 10, parametros[0])
        total = b.number_input("Puertas", 1, 12, parametros[1])
        semilla = c.number_input("Semilla", 0, 2**32 - 1, parametros[2])
        if d.form_submit_button("Generar", width="stretch"):
            parametros = cantidad, total, semilla
            estado.parametros = parametros
            estado.ediciones.pop(ALEATORIO, None)
            estado.pop("simulacion", None)
    st.caption(f"Escenario generado · {parametros[0]} aviones, {parametros[1]} puertas, semilla {parametros[2]}")
    return generar_datos(parametros[0], parametros[1], Random(parametros[2]))


def editar_datos(nombre, aviones, puertas):
    origen = (nombre, estado.get("parametros")) if nombre == ALEATORIO else nombre
    with st.expander("Aviones y puertas"):
        st.caption("Tamaño 1 pequeño, 2 mediano y 3 grande. Desmarca Disponible para ocupar una puerta.")
        pasajeros = st.column_config.NumberColumn(min_value=0, max_value=1000, step=1, required=True)
        metros = st.column_config.NumberColumn(min_value=0, max_value=10000, step=1, required=True)
        tamano = st.column_config.SelectboxColumn(options=[1, 2, 3], required=True)
        with st.form(f"edicion_{origen}", border=False):
            a, b = st.columns(2)
            a.markdown("**Aviones · pasajeros**")
            tabla_a = a.data_editor(
                pd.DataFrame(aviones, columns=["Avión", "Salida", "Conexión", "Tamaño"]),
                disabled=["Avión"], hide_index=True,
                column_config={"Salida": pasajeros, "Conexión": pasajeros, "Tamaño": tamano},
            )
            b.markdown("**Puertas · distancias en metros**")
            tabla_p = b.data_editor(
                pd.DataFrame(puertas, columns=["Puerta", "Salida", "Conexión", "Máximo", "Disponible"]),
                disabled=["Puerta"], hide_index=True,
                column_config={"Salida": metros, "Conexión": metros, "Máximo": tamano,
                               "Disponible": st.column_config.CheckboxColumn(required=True)},
            )
            with st.container(horizontal=True):
                aplicar = st.form_submit_button("Aplicar cambios")
                restaurar = st.form_submit_button("Restaurar datos originales", disabled=nombre not in estado.ediciones)
        if restaurar:
            estado.ediciones.pop(nombre)
            estado.pop("simulacion", None)
            st.rerun()
        if aplicar:
            nuevos = tabla_a.values.tolist(), tabla_p.values.tolist()
            error = validar_datos(*nuevos)
            if error:
                st.error(error)
            elif nuevos != (aviones, puertas):
                estado.ediciones[nombre] = nuevos
                st.rerun()


def fila_resultado(nombre, coste, tiempo, mensaje, optimo):
    if nombre == GREEDY and coste is not None:
        if optimo is None:
            mensaje = "Válida, sin comparar con el óptimo"
        else:
            mensaje = "Coincide con el óptimo" if coste == optimo else "Subóptima"
    return {
        "Algoritmo": nombre, "Coste": coste,
        "Tiempo (ms)": tiempo * 1000 if tiempo is not None else None,
        "Estado": mensaje, "Brecha (%)": calcular_brecha(coste, optimo),
    }


def mostrar_resultados(filas, altura="content"):
    tabla = pd.DataFrame(filas)
    formato = {"Coste": "{:.0f}", "Tiempo (ms)": "{:.4f}"}
    st.table(tabla.style.format(formato, na_rep="—"), hide_index=True, height=altura)


def reto_manual(aviones, puertas, problema):
    with st.expander("Reto opcional · asignación manual"):
        if max(len(aviones), len(puertas)) > 8:
            st.caption("El reto admite hasta ocho aviones y ocho puertas.")
            return
        st.caption("Elige una puerta por avión para calcular tu coste.")
        elecciones = []
        columnas = st.columns(min(len(aviones), 4))
        for i, avion in enumerate(aviones):
            eleccion = columnas[i % 4].selectbox(
                f"Puerta para {avion[0]}", range(len(puertas)), index=None, placeholder="Elige una puerta",
                format_func=lambda j: puertas[j][0], key=f"manual_{estado.revision_escenario}_{i}",
            )
            elecciones.append(eleccion)
        if None in elecciones:
            return
        _, coste, errores = validar_manual(aviones, puertas, elecciones)
        if errores:
            st.error(" ".join(errores))
            return
        st.success(f"Coste manual · **{coste}** pasajero-metros")
        if st.button("Comparar con el método húngaro"):
            _, optimo, _, _ = resolver_asignacion(hungaro, *problema)
            brecha = calcular_brecha(coste, optimo)
            st.info(f"Coste óptimo · **{optimo}** pasajero-metros · Brecha (%) **{brecha}**")


def simulacion():
    estado.setdefault("ediciones", {})
    escenarios_por_nombre = {nombre: (aviones, puertas) for nombre, aviones, puertas in escenarios}
    escenario, metodo, ejecutar, comparar = st.columns([3, 2, 1, 1.5], vertical_alignment="bottom")
    nombre = escenario.selectbox("Escenario", [*escenarios_por_nombre, ALEATORIO],
                                 key="escenario", persist_state="session")
    elegido = metodo.selectbox("Algoritmo", [HUNGARO, GREEDY, BRUTA], key="metodo", persist_state="session")
    ejecutar = ejecutar.button("Ejecutar", type="primary", width="stretch")
    comparar = comparar.button("Comparar los tres", width="stretch")
    originales = escenario_aleatorio() if nombre == ALEATORIO else escenarios_por_nombre[nombre]
    aviones, puertas = estado.ediciones.get(nombre, originales)
    editar_datos(nombre, aviones, puertas)
    matriz, indices, prohibitivo = preparar_matriz(aviones, puertas)
    problema = matriz, indices, len(aviones), prohibitivo

    # Un cambio de escenario invalida los resultados y reinicia los selectores del reto.
    firma = nombre, aviones, puertas
    firma_anterior, resultados = estado.get("simulacion", (None, {}))
    if firma != firma_anterior:
        resultados = {}
        estado.revision_escenario = estado.get("revision_escenario", 0) + 1
        estado.simulacion = firma, resultados
    if ejecutar or comparar:
        resultados.update(resolver_varios(*problema, elegido=None if comparar else elegido))

    asignacion = resultados[elegido][0] if elegido in resultados else None
    plano, costes = st.columns([1.3, 1], gap="medium")
    with plano:
        st.subheader("Plano de la terminal")
        mostrar_terminal(aviones, puertas, asignacion)
    with costes:
        st.subheader("Matriz de costes")
        if indices:
            filas = [a[0] for a in aviones] + [f"Ficticia {i+1}" for i in range(len(indices) - len(aviones))]
            columnas = [puertas[j][0] for j in indices]
            parejas = [indices.index(j) for j in asignacion] if asignacion else None
            mostrar_matriz(matriz, filas, columnas, prohibitivo, parejas)
            st.caption(f"Pasajero-metros · X equivale a M = {prohibitivo}.")
            st.caption("Coste = pasajeros de salida × distancia a salida + "
                       "pasajeros en conexión × distancia a conexiones.")
            if len(indices) > len(aviones):
                st.caption("Las filas ficticias de coste cero representan las puertas sobrantes.")
        if len(indices) < len(aviones):
            st.warning("Puertas disponibles insuficientes para asignar todos los aviones.")

    if resultados:
        st.subheader("Resultados")
        optimo = validar_optimo(resultados)
        mostrar_resultados([fila_resultado(n, c, t, e, optimo) for n, (_, c, t, e) in resultados.items()])
        if resultados.get(GREEDY, (None, None, None))[2] is not None and resultados[GREEDY][0] is None:
            st.caption("Greedy puede elegir un coste penalizado tras agotar las puertas compatibles. "
                       "La inviabilidad se comprueba con un método exacto.")
        coste_greedy = resultados.get(GREEDY, (None, None))[1]
        if coste_greedy and optimo is not None:
            reduccion = porcentaje(coste_greedy - optimo, coste_greedy)
            st.caption(f"Reducción respecto al coste de Greedy · {reduccion} %")
        st.caption("Cambia el algoritmo para ver su asignación en el plano y en la matriz.")
    reto_manual(aviones, puertas, problema)


def explicar_hungaro():
    st.header("Método húngaro")
    ejemplo, selector = st.columns([1, 2])
    nombre = ejemplo.selectbox("Ejemplo", ["Matriz matemática 3 × 3", escenarios[0][0]])
    filas, columnas = ["A", "B", "C"], ["1", "2", "3"]
    if nombre == escenarios[0][0]:
        aviones, puertas = escenarios[0][1:]
        matriz, _, _ = preparar_matriz(aviones, puertas)
        filas, columnas = [a[0] for a in aviones], [p[0] for p in puertas]
    else:
        matriz = [[4, 1, 3], [2, 0, 5], [3, 2, 2]]
    pasos = []
    asignacion, coste = hungaro(matriz, pasos)
    i = selector.selectbox("Paso", range(len(pasos)), key=f"paso_{nombre}",
                           format_func=lambda i: f"{i+1} · {pasos[i]['titulo']}")
    paso = pasos[i]
    titulo = paso["titulo"]
    explicaciones = {
        "Matriz original": "Elige una celda por fila y columna para minimizar la suma de costes.",
        "Reducción de filas": "Resta el mínimo de cada fila a todas sus celdas.",
        "Reducción de columnas": "Resta el mínimo de cada columna a todas sus celdas. "
                                 "Las reducciones restan la misma cantidad a toda asignación completa.",
        "Emparejamiento de ceros": "Los caminos aumentantes permiten cambiar parejas y añadir un cero "
                                   "independiente sin repetir fila ni columna.",
        "Cobertura mínima": "Se cubren todos los ceros con las filas no alcanzadas y las columnas "
                            "alcanzadas en la búsqueda del camino aumentante.",
        "Menor valor descubierto": f"El menor valor fuera de las líneas es **{paso['minimo']}**.",
        "Ajuste de la matriz": f"Se resta **{paso['minimo']}** en las celdas descubiertas y se suma en "
                               "las intersecciones de dos líneas. Aparece al menos un cero nuevo.",
        "Asignación final": "Un cero independiente por fila y columna alcanza el mínimo de la matriz reducida.",
        "Coste sobre la matriz original": "Se suman los costes originales de las parejas elegidas.",
    }
    st.subheader(titulo)
    st.write(explicaciones[titulo])
    anterior = pasos[i-1]["matriz"] if titulo == "Ajuste de la matriz" else None
    mostrar_matriz(paso["matriz"], filas, columnas, asignacion=paso["asignacion"], cobertura=paso["cobertura"],
                   minimo=paso["minimo"], anterior=anterior, marcar_ceros=0 < i < len(pasos)-1)
    if paso["cobertura"]:
        st.caption("Azul · filas y columnas cubiertas. Ámbar · mínimo descubierto, cuando se calcula.")
    else:
        st.caption("Verde · ceros independientes o parejas finales. Azul · otros ceros. Ámbar · celdas ajustadas.")
    if titulo == "Coste sobre la matriz original":
        sumandos = " + ".join(str(matriz[i][j]) for i, j in enumerate(asignacion))
        st.success(f"Coste óptimo · {sumandos} = {coste}")


def eficiencia():
    st.header("Comparación de eficiencia")
    control, boton = st.columns([3, 1], vertical_alignment="center")
    ampliado = control.checkbox("Incluir matrices de orden 50 y 100")
    tamanos = TAMANOS_EXPERIMENTO if ampliado else TAMANOS_EXPERIMENTO[:6]
    semilla, repeticiones = SEMILLAS[0], 3
    st.caption(f"Órdenes {', '.join(map(str, tamanos))} · Semilla {semilla} · Mediana de {repeticiones} ejecuciones")
    if boton.button("Ejecutar experimentos", type="primary", width="stretch"):
        filas = []
        with st.spinner("Midiendo los algoritmos…"):
            for n, _, optimo, resultados in resultados_experimento(semilla, tamanos, repeticiones):
                for nombre, coste, tiempo, mensaje in resultados:
                    filas.append({"n": n, **fila_resultado(nombre, coste, tiempo, mensaje, optimo)})
        estado.mediciones = tamanos, filas
    tamanos_medidos, filas = estado.get("mediciones", (None, []))
    if tamanos_medidos == tamanos:
        st.subheader("Tiempos medidos")
        tiempos = [fila for fila in filas if (fila["Tiempo (ms)"] or 0) > 0]
        if tiempos:
            grafica = alt.Chart(pd.DataFrame(tiempos)).mark_line(point=True).encode(
                x=alt.X("n:Q", title="Orden de la matriz", axis=alt.Axis(values=list(tamanos))),
                y=alt.Y("Tiempo (ms):Q", title="Mediana (ms) · escala logarítmica", scale=alt.Scale(type="log")),
                color=alt.Color("Algoritmo:N", sort=[GREEDY, BRUTA, HUNGARO]),
                tooltip=["n:Q", "Algoritmo:N", alt.Tooltip("Tiempo (ms):Q", format=".4g")],
            ).properties(height=270)
            st.altair_chart(grafica)
        st.caption("Fuerza bruta se omite a partir de nueve filas. El cronómetro mide los algoritmos sin traza.")
        st.subheader("Costes y brechas")
        mostrar_resultados(filas, altura=370)
    st.subheader("Complejidad teórica")
    st.markdown("""
| Algoritmo | Tiempo en el peor caso | Espacio auxiliar sin traza |
|---|---|---|
| Fuerza bruta | O(n · n!) | O(n) |
| Greedy | O(n²) | O(n) |
| Método húngaro | O(n⁴) | O(n²) |
""")
    st.caption("n es el orden de la matriz cuadrada. Las cotas teóricas describen el crecimiento con n.")


st.set_page_config(page_title="AeroMatch", page_icon="✈️", layout="wide")
st.title("✈ AeroMatch")
st.caption("Asignación de aviones a puertas · Estructura de Datos y Algoritmos II")
apartado = st.segmented_control("Apartados", ["Simulador", "Método húngaro", "Comparación de eficiencia"],
                               default="Simulador", required=True, label_visibility="collapsed")
if apartado == "Simulador":
    simulacion()
elif apartado == "Método húngaro":
    explicar_hungaro()
else:
    eficiencia()
