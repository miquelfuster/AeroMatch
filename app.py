from math import factorial
from numbers import Real
from random import Random
from xml.sax.saxutils import escape

import altair as alt
import pandas as pd
import streamlit as st

from algoritmos import LIMITE_FUERZA_BRUTA, algoritmos_disponibles, hungaro, resolver_asignacion
from comparacion import SEMILLAS, TAMANOS_EXPERIMENTO, calcular_brecha, porcentaje
from comparacion import resolver_varios, resultados_experimento, validar_optimo
from datos import (escenarios_web_conexiones, es_compatible_conexiones, generar_datos_conexiones,
                   preparar_matriz_conexiones, validar_manual_conexiones, total_pasajeros,
                   total_conexiones, destinos_conexion, distancia_a_salida, distancia_entre_puertas)


GREEDY, BRUTA, HUNGARO = [nombre for nombre, _ in algoritmos_disponibles]
PERSONALIZADO = "Personalizado"
MAX_AVIONES, MAX_PUERTAS = 20, 24
AZUL, VERDE, AMBAR, ROJO = "#7BCBFF", "#6AE0AA", "#F5C96B", "#FF91A0"
VIOLETA = "#C7A7FF"
COLORES = {GREEDY: AMBAR, BRUTA: AZUL, HUNGARO: VERDE}
TAMANOS = ["Pequeño", "Mediano", "Grande"]
estado = st.session_state
ESTILOS = """
<style>
.block-container {max-width:1680px; padding:.85rem clamp(1rem, 3vw, 3rem) 2rem}
.marca {display:flex; align-items:center; gap:.75rem}
.marca-icono {display:grid; place-items:center; width:2.8rem; height:2.8rem; border-radius:.6rem;
  background:#163854; color:#8dd3ff; font-size:1.75rem; transform:rotate(-25deg)}
.marca h1 {font-size:1.85rem; line-height:1.1; padding:0; margin:0; letter-spacing:-.04em}
.marca p,.leyenda {margin:0; color:#aec6da; font-size:.86rem}
.st-key-cabecera {padding-bottom:.55rem; border-bottom:1px solid #2b4359}
[data-testid="stBaseButton-primary"]:not(:disabled) {color:#0a1d2c}
.leyenda,.indicadores {display:flex; align-items:center; gap:.5rem 1.2rem; flex-wrap:wrap}
.indicadores {padding:.6rem 1rem; border-radius:.5rem; background:#102337; color:#bdd1e4; font-size:.9rem}
.indicadores b {font-size:1.25rem; margin-left:.35rem; color:#edf7ff; font-variant-numeric:tabular-nums}
.indicadores .leyenda {margin-left:auto}
.resultado {display:flex; flex-wrap:wrap; align-items:baseline; gap:.3rem .9rem; color:#bcd3e6}
.resultado strong {color:var(--estado); font-size:1.55rem}
.resultado b {color:#ebf6ff; font-size:1.15rem}
.block-container button[role=radio][aria-checked=true] {background:#164263; color:#bfe6ff}
.block-container [data-testid="stCaptionContainer"] {opacity:1; color:#aec6da}
.punto::before {content:""; display:inline-block; width:.46rem; height:.46rem; margin-right:.4rem;
  border-radius:50%; background:var(--estado); vertical-align:.1em}
.tabla-marco {overflow:auto; border:1px solid #2b4359; border-radius:.55rem; background:#0d1b2b}
.aero-tabla {width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; white-space:nowrap}
.aero-tabla :is(td,th) {padding:.52rem .68rem; border:0; text-align:left}
.aero-tabla th {background:#152a3e; color:#bddef9; font-size:.78rem}
.aero-tabla tr + tr td, .aero-tabla tbody th {border-top:1px solid #1e3348}
.vuelos td {font-variant-numeric:tabular-nums; font-size:.95rem}
.vuelos td:first-child {color:#b4dfff; font-weight:700}
.matriz td {min-width:5rem; background:#101f31}
.matriz th {position:sticky; left:0; font-size:.95rem}
.matriz thead th {top:0; left:auto; z-index:1}
.matriz thead th:first-child {left:0; z-index:2}
.tabla-marco:has(.matriz) {max-height:70vh; scrollbar-color:#597e9c #132439}
@media (min-width:1050px) and (max-height:1015px) and (min-aspect-ratio:8/5) {
  .block-container {padding-top:.45rem; max-width:clamp(1140px, 200vh - 380px + 6vw, 1680px)}
  .block-container > [data-testid="stVerticalBlock"] {gap:.6rem}
  .indicadores {padding:.3rem .8rem}
}
@media (max-width:1050px) {
  [data-testid="stImageContainer"] {overflow-x:auto}
  [data-testid="stImageContainer"] img {min-width:940px}
}
.matriz :is(td,th) {text-align:center; font-family:ui-monospace, Consolas, monospace}
.traza td,.traza th {width:25%; padding:clamp(.65rem, 2vw, 1.65rem); font-size:clamp(1rem, 2.1vw, 1.65rem)}
.matriz .cero {color:#9ed8ff; background:#16334d} .matriz .pareja {color:#b5f9d6; background:#18523f; font-weight:700}
.matriz .cambio {color:#ffe0a2; background:#573e20} .matriz .prohibida {color:#ffc1ca; background:#532a3a}
.matriz .fila {box-shadow:inset 0 -3px #68b7f5} .matriz .columna {border-right:3px solid #68b7f5}
</style>
"""


def generar_plano(aviones, puertas, asignacion=None, estado="pendiente", anterior=None):
    """Índices de puertas originales, no columnas de la matriz penalizada.
    El estado puede ser pendiente, valida o fallo. La solución anterior es opcional.
    El orden y la separación longitudinal de las puertas son los del modelo.
    """
    if estado not in ("pendiente", "valida", "fallo"):
        raise ValueError("Estado del plano desconocido")
    if not puertas or len(puertas) > MAX_PUERTAS or len(aviones) > MAX_AVIONES:
        raise ValueError(f"El plano admite hasta {MAX_AVIONES} aviones y entre 1 y {MAX_PUERTAS} puertas.")
    if asignacion is not None:
        if (estado != "valida" or len(asignacion) != len(aviones)
                or len(set(asignacion)) != len(asignacion)
                or any(type(j) is not int or not 0 <= j < len(puertas)
                       or not es_compatible_conexiones(aviones[i], puertas[j])
                       for i, j in enumerate(asignacion))):
            raise ValueError("No se puede dibujar una asignación inválida")
    elif estado == "valida":
        raise ValueError("Falta la asignación válida")
    ocupantes = {j: i for i, j in enumerate(asignacion or [])}
    comparar = asignacion is not None and anterior is not None and len(anterior) == len(aviones)
    cambios = {i for i, j in enumerate(asignacion or []) if comparar and anterior[i] != j}
    posiciones = sorted({0, *(p[1] for p in puertas)})
    diferencias = [b-a for a, b in zip(posiciones, posiciones[1:])]
    # Escala visual proporcional, con un mínimo de espacio entre puestos.
    escala = 128 / min(diferencias, default=50)
    ancho = max(880, int(escala * max(posiciones)) + 230)
    centro = 284
    base = 530
    columnas = min(10, (ancho-48)//105, len(aviones))
    filas_espera = (len(aviones) + columnas - 1) // columnas if columnas and asignacion is None else 0
    alto = base + (30 + filas_espera * 57 if filas_espera else 0)
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
      viewBox="0 0 {ancho} {alto}" font-family="Arial,sans-serif" text-anchor="middle" fill="#e9f4ff" color="#e9f4ff">
      <title>Plano esquemático de AeroMatch</title>
      <defs>
        <pattern id="pavimento" width="34" height="34" patternUnits="userSpaceOnUse">
          <path d="M34 0H0V34" fill="none" stroke="#344b5c" stroke-opacity=".35"/>
        </pattern>
        <pattern id="vidrio" width="24" height="17" patternUnits="userSpaceOnUse">
          <rect x="3" y="3" width="18" height="11" rx="2" fill="#719cb9" opacity=".55"/>
        </pattern>
        <pattern id="bloqueo" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="3" height="9" fill="#c75b70" opacity=".23"/>
        </pattern>
        <linearGradient id="terminal" x2="0" y2="1"><stop stop-color="#345870"/><stop offset="1" stop-color="#203c54"/></linearGradient>
        <g id="aeronave">
          <path d="M0 -39 C4 -39 6 -31 6 -21 L6 -9 L34 9 L34 16 L6 9 L5 23 L15 32 L15 37 L0 33 L-15 37 L-15 32 L-5 23 L-6 9 L-34 16 L-34 9 L-6 -9 L-6 -21 C-6 -31 -4 -39 0 -39Z" fill="currentColor" stroke="#101f2a" stroke-width="1.3"/>
          <path d="M0 -25V31" stroke="#76bce1" stroke-width="2.8"/>
          <path d="M-4 -29Q0 -33 4 -29" fill="none" stroke="#264763" stroke-width="2.8"/>
          <path d="M-32 12L-7 3M32 12L7 3" fill="none" stroke="#90b8d7" stroke-width="1.8"/>
          <rect x="-18" y="7" width="6" height="14" rx="3" fill="#c3d6e5"/>
          <rect x="12" y="7" width="6" height="14" rx="3" fill="#c3d6e5"/>
        </g>
      </defs>
      <rect x="1" y="1" width="{ancho-2}" height="{alto-2}" rx="17" fill="#0a1826" stroke="#34546c"/>
      <rect x="15" y="46" width="{ancho-30}" height="{base-59}" rx="12" fill="#1b2c3a"/>
      <rect x="15" y="46" width="{ancho-30}" height="{base-59}" rx="12" fill="url(#pavimento)"/>
      <text x="28" y="29" text-anchor="start" font-size="15" font-weight="bold" letter-spacing="2" fill="#b4d7ee">AEROMATCH / PLATAFORMA 01</text>
      <text x="{ancho-28}" y="29" text-anchor="end" font-size="13" fill="#91abc0">ESQUEMA · NO A ESCALA</text>''']
    if comparar:
        texto = f"Cambios de puerta · {len(cambios)} de {len(aviones)}" if cambios else "Sin cambios de puerta"
        svg.append(f'<text x="{ancho/2}" y="29" fill="{AMBAR}" font-size="14">{texto}</text>')
    # Calles de rodaje y terminal central: elementos de contexto visual.
    for y in (70, 498):
        svg.append(f'''<rect x="25" y="{y-16}" width="{ancho-50}" height="32" rx="5" fill="#0e1c29" stroke="#526a7a"/>
          <path d="M36 {y}H{ancho-36}" stroke="#d7b76b" stroke-width="2" stroke-dasharray="17 10"/>
          <path d="M37 {y-12}H{ancho-37}M37 {y+12}H{ancho-37}" stroke="#6dbdff" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="1 54"/>
          <rect x="{ancho/2-92}" y="{y-10}" width="184" height="20" rx="4" fill="#0e1c29"/>
          <text x="{ancho/2}" y="{y+4}" font-size="11" letter-spacing="2" fill="#e8cb86">CALLE DE RODAJE</text>''')
    svg.append(f'''<rect x="26" y="{centro-29}" width="{ancho-52}" height="58" rx="7" fill="url(#terminal)" stroke="#7795ac"/>
      <rect x="36" y="{centro-22}" width="{ancho-72}" height="44" rx="4" fill="url(#vidrio)"/>
      <rect x="{ancho/2-125}" y="{centro-20}" width="250" height="40" rx="5" fill="#142a3b" stroke="#7f9bb2"/>
      <text x="{ancho/2}" y="{centro+5}" font-weight="bold" font-size="16" letter-spacing="3">TERMINAL PRINCIPAL</text>''')
    svg.append(f'<rect x="102" y="{centro-19}" width="96" height="38" rx="5" fill="#204b3c" stroke="{VERDE}"/>'
               f'<text x="150" y="{centro+5}" fill="{VERDE}" font-size="13" font-weight="bold">SALIDA · 0 m</text>')
    for j, puerta in enumerate(puertas):
        lado = -1 if puerta[2] == "norte" else 1
        paso = 128
        x = 150 + puerta[1] * escala
        y = centro + lado*105
        i = ocupantes.get(j)
        asignada = i is not None
        disponible = puerta[4] == "libre"
        conexion = puerta[4] == "conexion"
        color = VERDE if asignada else VIOLETA if conexion else AZUL if disponible else ROJO
        fondo = "#173b37" if asignada else "#352e52" if conexion else "#192c3d" if disponible else "#392b39"
        ancho_puesto = min(118, paso-10)
        # Pasarela y posición de estacionamiento.
        svg.append(f'''<path d="M{x-20} {centro+lado*29}v{lado*17}h20v{lado*17}" fill="none" stroke="#91a9bc" stroke-width="6" stroke-linejoin="round"/>
          <rect x="{x-ancho_puesto/2}" y="{y-43}" width="{ancho_puesto}" height="86" rx="7" fill="{fondo}" stroke="{AMBAR if i in cambios else color}" stroke-width="{2.8 if i in cambios else 1.4}" stroke-dasharray="5 3"/>
          <path d="M{x-13} {y-lado*26}h26m-13 0v{lado*61}" stroke="#e5be6e" stroke-width="2" stroke-opacity=".65"/>
          <rect x="{x-24}" y="{centro+lado*43-11}" width="48" height="22" rx="4" fill="#0d2030" stroke="{color}"/>
          <text x="{x}" y="{centro+lado*43+4}" fill="{color}" font-size="15" font-weight="bold">{escape(puerta[0])}</text>''')
        if asignada:
            avion = aviones[i]
            # El tamaño cambia la silueta, no la posición ni el coste.
            svg.append(f'''<use xlink:href="#aeronave" transform="translate({x} {y}) rotate({180 if lado == -1 else 0}) scale({.59+.14*avion[3]})"/>
              <circle cx="{x+ancho_puesto/2-10}" cy="{y-32}" r="3.5" fill="{VERDE}"/>''')
            texto, detalle = escape(avion[0]), f"{total_pasajeros(avion)} pax"
        elif conexion:
            svg.append(f'<use xlink:href="#aeronave" transform="translate({x} {y}) rotate({180 if lado == -1 else 0}) scale(.89)" color="{VIOLETA}"/>'
                       f'<circle cx="{x+ancho_puesto/2-10}" cy="{y-32}" r="5" fill="{VIOLETA}"/>')
            texto, detalle = escape(puerta[5]), "Conexión fija"
        else:
            if not disponible:
                svg.append(f'<rect x="{x-ancho_puesto/2}" y="{y-43}" width="{ancho_puesto}" height="86" rx="7" fill="url(#bloqueo)"/>')
            texto, detalle = ("Libre" if disponible else "Bloqueada"), f"{distancia_a_salida(puerta)} m · T{puerta[3]}"
        # Etiquetas alejadas de la terminal, sin tapar la aeronave.
        etiqueta_y = y + lado*65 - 4
        svg.append(f'''<text x="{x}" y="{etiqueta_y}" font-size="17" font-weight="bold" fill="{color}">{texto}</text>
          <text x="{x}" y="{etiqueta_y+16}" font-size="14" fill="#c6daea">{detalle}</text>''')
    if filas_espera:
        titulo_espera = "SIN ASIGNACIÓN VÁLIDA" if estado == "fallo" else "PENDIENTES DE ASIGNACIÓN"
        color_espera = ROJO if estado == "fallo" else AMBAR
        svg.append(f'<text x="28" y="{base+11}" text-anchor="start" font-size="14" letter-spacing="1" fill="{color_espera}">{titulo_espera}</text>')
        columnas = (len(aviones) + filas_espera - 1) // filas_espera
        paso = min(170, (ancho-48)/columnas)
        for i, (nombre, salida, conexion, tamano) in enumerate(aviones):
            x, y = 24+(i % columnas)*paso, base+23+(i//columnas)*57
            svg.append(f'''<rect x="{x}" y="{y}" width="{paso-6}" height="49" rx="6" fill="#182a39" stroke="{color_espera}" stroke-opacity=".6"/>
              <use xlink:href="#aeronave" transform="translate({x+paso*.24} {y+24}) scale({.34+.064*tamano})"/>
              <text x="{x+paso*.64}" y="{y+20}" font-size="15" font-weight="bold">{escape(nombre)}</text>
              <text x="{x+paso*.64}" y="{y+37}" font-size="14" fill="{color_espera}">{salida+sum(conexion.values())} pax</text>''')
    return "".join(svg) + "</svg>"


def leyenda(*etiquetas):
    elementos = "".join(f'<span class="punto" style="--estado:{color}">{texto}</span>' for texto, color in etiquetas)
    return f'<div class="leyenda">{elementos}</div>'


def panel_vuelos(aviones, puertas, asignacion, calculado):
    filas = []
    texto, color = "Pendiente", AMBAR
    if asignacion:
        texto, color = "Asignado", VERDE
    elif calculado:
        texto, color = "Sin asignar", ROJO
    for i, (nombre, salida, conexion, tamano) in enumerate(aviones):
        puerta = escape(puertas[asignacion[i]][0]) if asignacion else "—"
        filas.append(f'<tr><td>{escape(nombre)}</td><td>{salida+sum(conexion.values())}</td><td>{TAMANOS[tamano-1]}</td>'
                     f'<td>{salida}</td><td>{escape(", ".join(f"{v}: {q}" for v, q in conexion.items())) or "—"}</td><td>{puerta}</td><td class="punto" style="--estado:{color}">{texto}</td></tr>')
    st.html('<div class="tabla-marco"><table class="aero-tabla vuelos"><thead><tr><th>Vuelo</th><th>Pax</th>'
            '<th>Tamaño</th><th>Salida</th><th>Escala por vuelo</th><th>Puerta</th><th>Estado</th></tr></thead><tbody>' + "".join(filas) + "</tbody></table></div>")


def mostrar_matriz(matriz, filas, columnas, prohibitivo=None, asignacion=None, cobertura=None,
                   minimo=None, anterior=None, traza=False):
    encabezado = "".join(f"<th scope='col'>{escape(columna)}</th>" for columna in columnas)
    tabla = [f"<thead><tr><th scope='col'>{'Fila' if traza else 'Avión'}</th>{encabezado}</tr></thead><tbody>"]
    for i, fila in enumerate(matriz):
        tabla.append(f"<tr><th scope='row'>{escape(filas[i])}</th>")
        fila_cubierta = cobertura[0][i] if cobertura else False
        for j, valor in enumerate(fila):
            clases = []
            texto = str(valor)
            columna_cubierta = cobertura[1][j] if cobertura else False
            if valor == prohibitivo:
                texto = "X"
                clases.append("prohibida")
            elif asignacion and i < len(asignacion) and j == asignacion[i]:
                clases.append("pareja")
            elif ((cobertura and valor == minimo and not (fila_cubierta or columna_cubierta))
                  or (anterior is not None and valor != anterior[i][j])):
                clases.append("cambio")
            elif traza and valor == 0:
                clases.append("cero")
            if fila_cubierta:
                clases.append("fila")
            if columna_cubierta:
                clases.append("columna")
            tabla.append(f'<td class="{" ".join(clases)}">{texto}</td>')
        tabla.append("</tr>")
    st.html(f'<div class="tabla-marco"><table class="aero-tabla matriz {"traza" if traza else ""}">'
            + "".join(tabla) + "</tbody></table></div>")


def escenario_personalizado():
    a, b, c = st.columns(3)
    cantidad = a.number_input("Aviones de llegada", 1, MAX_AVIONES, 12, key="aviones", required=True, persist_state="session")
    total = b.number_input("Puertas totales", 1, MAX_PUERTAS, 16, key="puertas", required=True, persist_state="session")
    semilla = c.number_input("Semilla", 0, 2**32 - 1, 2026, key="semilla", required=True, persist_state="session")
    a, b, c = st.columns(3)
    # Conservamos los controles al cambiar de apartado; limitamos reservas al total.
    if "conexiones" not in estado or estado.conexiones > total:
        estado.conexiones = min(estado.get("conexiones", 2), total)
    conexiones = a.number_input("Vuelos de conexión", 0, total, key="conexiones", required=True, persist_state="session")
    max_bloqueadas = total - conexiones
    if "bloqueadas" not in estado or estado.bloqueadas > max_bloqueadas:
        estado.bloqueadas = min(estado.get("bloqueadas", 1), max_bloqueadas)
    bloqueadas = b.number_input("Puertas bloqueadas", 0, max_bloqueadas, key="bloqueadas", required=True, persist_state="session")
    restricciones = c.toggle("Tamaños diferentes", True, key="restricciones", persist_state="session")
    parametros = cantidad, total, conexiones, bloqueadas, semilla, restricciones
    if parametros != estado.get("parametros"):
        estado.parametros = parametros
        estado.ediciones.pop(PERSONALIZADO, None)
    return generar_datos_conexiones(cantidad, total, conexiones, bloqueadas, Random(semilla), restricciones)


def entero_de_tabla(valor):
    # Pandas puede devolver enteros de NumPy o flotantes enteros.
    if isinstance(valor, bool) or not isinstance(valor, Real):
        raise ValueError("Introduce cantidades enteras.")
    entero = int(valor)
    if entero != valor:
        raise ValueError("Introduce cantidades enteras, sin decimales.")
    return entero


def editar_datos(nombre, aviones, puertas):
    with st.expander("Editar pasajeros, tamaños y disponibilidad"):
        st.caption("Las puertas de conexión son fijas. Puedes bloquear o liberar las demás. Los cambios solo se incorporan al pulsar Aplicar cambios.")
        vuelos = list(destinos_conexion(aviones, puertas))
        editables = [i for i, puerta in enumerate(puertas) if puerta[4] != "conexion"]
        pasajeros = st.column_config.NumberColumn(min_value=0, max_value=1000, step=1, required=True)
        tamano = st.column_config.SelectboxColumn(options=[1, 2, 3], required=True)
        with st.form(f"edicion_{estado.revision_escenario}", border=False):
            tabla_a = st.data_editor(
                pd.DataFrame([[a[0], a[1], *[a[2].get(v, 0) for v in vuelos], a[3]] for a in aviones],
                             columns=["Avión", "Salida", *vuelos, "Tamaño"]).astype({c: float for c in ["Salida", *vuelos]}),
                disabled=["Avión"], hide_index=True, key=f"tabla_aviones_{estado.revision_escenario}",
                column_config={"Salida": pasajeros, **{v: pasajeros for v in vuelos}, "Tamaño": tamano},
            )
            if editables:
                tabla_p = st.data_editor(
                    pd.DataFrame([[*puertas[i][:4], puertas[i][4] == "libre"] for i in editables],
                                 columns=["Puerta", "Posición (m)", "Lado", "Máximo", "Disponible"]),
                    disabled=["Puerta", "Posición (m)", "Lado"], hide_index=True, key=f"tabla_puertas_{estado.revision_escenario}",
                    column_config={"Máximo": tamano, "Disponible": st.column_config.CheckboxColumn(required=True)},
                )
            if vuelos:
                st.caption("Puertas de conexión (no se reasignan)")
                st.dataframe(pd.DataFrame([[p[0], p[1], p[2], p[5]] for p in puertas if p[4] == "conexion"],
                                          columns=["Puerta", "Posición (m)", "Lado", "Vuelo fijo"]), hide_index=True)
            aplicar = st.form_submit_button("Aplicar cambios")
            restaurar = st.form_submit_button("Restaurar datos originales", disabled=nombre not in estado.ediciones)
        if restaurar:
            estado.ediciones.pop(nombre, None)
            st.rerun()
        if aplicar:
            try:
                nuevos_aviones = []
                for f in tabla_a.values.tolist():
                    conexiones = {}
                    for k, vuelo in enumerate(vuelos):
                        cantidad = entero_de_tabla(f[k+2])
                        if cantidad:
                            conexiones[vuelo] = cantidad
                    nuevos_aviones.append([f[0], entero_de_tabla(f[1]), conexiones, entero_de_tabla(f[-1])])
                nuevas_puertas = [p[:] for p in puertas]
                if editables:
                    for i, f in zip(editables, tabla_p.values.tolist()):
                        nuevas_puertas[i][3] = entero_de_tabla(f[3])
                        nuevas_puertas[i][4] = "libre" if f[4] else "bloqueada"
                destinos_conexion(nuevos_aviones, nuevas_puertas)
            except (TypeError, ValueError, OverflowError) as error:
                st.error(f"Datos no válidos: {error}")
            else:
                if (nuevos_aviones, nuevas_puertas) != (aviones, puertas):
                    estado.ediciones[nombre] = nuevos_aviones, nuevas_puertas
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
        "Estado": mensaje, "Brecha respecto al óptimo (%)": calcular_brecha(coste, optimo),
    }


def mostrar_resultados(filas, altura="auto"):
    st.dataframe(pd.DataFrame(filas), hide_index=True, height=altura, placeholder="—", column_config={
        "Coste": st.column_config.NumberColumn("Coste (pasajero-metros)", format="%.0f"),
        "Tiempo (ms)": st.column_config.NumberColumn(format="%.4f"),
        "Estado": st.column_config.TextColumn(width=345),
    })


def colores_grafica(colores=COLORES):
    return alt.Scale(domain=list(colores), range=list(colores.values()))


def grafica_costes(costes, colores=COLORES):
    datos = pd.DataFrame({"Serie": list(costes), "Coste": list(costes.values()),
                          "Etiqueta": [cifra(c) for c in costes.values()]})
    base = alt.Chart(datos).encode(
        y=alt.Y("Serie:N", title=None, sort=list(costes), axis=alt.Axis(labelLimit=180, labelFontSize=13)),
        x=alt.X("Coste:Q", title="Pasajero-metros", scale=alt.Scale(domain=[0, max(1, max(costes.values()) * 1.25)]),
                axis=alt.Axis(tickCount=5, format="~s", gridOpacity=.4)),
        color=alt.Color("Serie:N", scale=colores_grafica(colores), legend=None),
        tooltip=[alt.Tooltip("Serie:N", title="Resultado"), alt.Tooltip("Coste:Q", format=".0f")],
    )
    barras = base.mark_bar(size=25, cornerRadiusEnd=4)
    cifras = base.mark_text(align="left", dx=8, fontSize=15, fontWeight="bold").encode(text="Etiqueta:N")
    st.altair_chart(barras + cifras, height=95 + 29 * len(costes))


def cifra(valor):
    return f"{valor:,}".replace(",", " ")


def comparar_asignaciones(resultados, elegido, pasajeros):
    optimo = validar_optimo(resultados)
    filas = {}
    costes = {}
    for nombre, (_, coste, tiempo, mensaje) in resultados.items():
        filas[nombre] = fila_resultado(nombre, coste, tiempo, mensaje, optimo)
        if coste is not None:
            costes[nombre] = coste
    if elegido in costes:
        st.html(f"""<div class="resultado" style="--estado:{COLORES[elegido]}">
            <b class="punto">{elegido}</b><span><strong>{cifra(costes[elegido])}</strong> pasajero-metros</span>
            <span>· {filas[elegido]['Estado']}</span></div>""")
    elif optimo is None:
        st.error("No existe una asignación válida. Revisa los tamaños y la disponibilidad de las puertas.")
    else:
        st.warning("Greedy se ha bloqueado. Selecciona un método exacto para ver una asignación válida.")

    st.subheader("Comparación de algoritmos")
    if GREEDY in costes and optimo is not None:
        ahorro = costes[GREEDY] - optimo
        reduccion = porcentaje(ahorro, costes[GREEDY])
        cambios = sum(a != b for a, b in zip(resultados[GREEDY][0], resultados[HUNGARO][0]))
        a, b, c = st.columns(3)
        a.metric("Ahorro total · pasajero-metros", cifra(ahorro))
        b.metric("Reducción respecto a Greedy", f"{reduccion} %" if reduccion != "n/d" else "—")
        c.metric("Aviones que cambian de puerta", cambios)
        if pasajeros:
            media = f"{ahorro / pasajeros:.2f}".replace(".", ",")
            st.caption(f"Frente a Greedy, el método húngaro ahorra **{cifra(ahorro)} pasajero-metros**. "
                       f"Para los {cifra(pasajeros)} pasajeros, la media es de **{media} m por persona**.")
    elif GREEDY not in costes:
        st.caption("Greedy puede bloquearse por sus decisiones anteriores. Un método exacto determina si hay solución.")
    if len(costes) > 1:
        grafica_costes(costes)
    mostrar_resultados(list(filas.values()))


def reto_manual(aviones, puertas, problema):
    with st.expander("Reto manual · ¿Puedes encontrar la asignación óptima?"):
        st.caption("Elige una puerta distinta y compatible para cada avión.")
        elecciones = []
        columnas = st.columns(min(len(aviones), 4))
        for i, avion in enumerate(aviones):
            eleccion = columnas[i % 4].selectbox(
                f"{avion[0]} · {total_pasajeros(avion)} pax · {TAMANOS[avion[3]-1]}", [j for j, p in enumerate(puertas) if p[4] == "libre"],
                index=None, placeholder="Elige una puerta",
                format_func=lambda j: puertas[j][0], key=f"manual_{estado.revision_escenario}_{i}",
            )
            elecciones.append(eleccion)
        if None in elecciones:
            return
        _, coste, errores = validar_manual_conexiones(aviones, puertas, elecciones)
        if errores:
            st.error(" ".join(errores))
            return
        a, b = st.columns([1, 2], vertical_alignment="center")
        a.metric("Tu coste · pasajero-metros", coste)
        firma = estado.revision_escenario, elecciones
        if b.button("Comparar con el método húngaro"):
            if HUNGARO in estado.resultados:
                optimo = estado.resultados[HUNGARO][1]
            else:
                _, optimo, _, _ = resolver_asignacion(hungaro, *problema)
            estado.comparacion_manual = firma, optimo
        firma_anterior, optimo = estado.get("comparacion_manual", (None, None))
        if firma == firma_anterior and optimo is not None:
            grafica_costes({"Tu asignación": coste, HUNGARO: optimo}, {"Tu asignación": AMBAR, HUNGARO: VERDE})
            if coste == optimo:
                st.success("Has encontrado una asignación óptima.")
            else:
                brecha = calcular_brecha(coste, optimo)
                porcentaje_brecha = f" · Brecha del {brecha} %" if brecha != "n/d" else ""
                st.info(f"Diferencia respecto al óptimo · {coste-optimo} pasajero-metros{porcentaje_brecha}")


def simulacion():
    estado.setdefault("ediciones", {})
    ejemplos = escenarios_web_conexiones()
    escenario, vista, accion = st.columns([4.3, 3.8, 2], vertical_alignment="center")
    nombre = escenario.segmented_control("Escenario", [*ejemplos, PERSONALIZADO], default=next(iter(ejemplos)),
                                         required=True, key="escenario", persist_state="session", label_visibility="collapsed")
    originales = escenario_personalizado() if nombre == PERSONALIZADO else ejemplos[nombre]
    aviones, puertas = estado.ediciones.get(nombre, originales)
    pasajeros = sum(total_pasajeros(a) for a in aviones)
    matriz, indices, prohibitivo = preparar_matriz_conexiones(aviones, puertas)
    problema = matriz, indices, len(aviones), prohibitivo
    suficientes = len(indices) >= len(aviones)

    # La vista anterior y el reto solo tienen sentido con los mismos datos.
    firma = nombre, aviones, puertas, estado.get("parametros")
    if firma != estado.get("firma"):
        estado.firma = firma
        estado.resultados = {}
        estado.revision_escenario = estado.get("revision_escenario", 0) + 1
        for clave in ("metodo", "ultimo", "anterior", "comparacion_manual"):
            estado.pop(clave, None)
    if accion.button("Resolver y comparar", type="primary", icon=":material/play_arrow:",
                     disabled=not suficientes, width="stretch"):
        estado.resultados = resolver_varios(*problema)

    resultados = estado.resultados
    asignacion, anterior, situacion = None, None, "pendiente"
    if resultados:
        ejecutados = [n for n, r in resultados.items() if r[2] is not None]
        inicial = GREEDY if resultados[GREEDY][0] else HUNGARO
        elegido = vista.segmented_control("Resultado en el plano", ejecutados, default=inicial, required=True,
                                         key="metodo", persist_state="session", label_visibility="collapsed")
        asignacion = resultados[elegido][0]
        situacion = "valida" if asignacion else "fallo"
        if elegido != estado.get("ultimo"):
            estado.anterior = estado.get("ultimo")
            estado.ultimo = elegido
        if asignacion and estado.anterior:
            anterior = resultados[estado.anterior][0]
    elif not suficientes:
        vista.caption("Faltan puertas libres. No es posible asignar todos los aviones.")
        situacion = "fallo"
    elif len(matriz) > LIMITE_FUERZA_BRUTA:
        vista.caption(f"Greedy y método húngaro · Fuerza bruta omitida ({len(matriz)} filas).")
    else:
        vista.caption("Se compararán Greedy, fuerza bruta y el método húngaro.")

    etiquetas = [("Libre", AZUL), ("Bloqueada", ROJO), ("Conexión fija", VIOLETA)]
    asignados = len(asignacion) if asignacion else 0
    if asignacion:
        etiquetas.append(("Asignada", VERDE))
        if anterior and anterior != asignacion:
            etiquetas.append((f"Cambio respecto a {estado.anterior}", AMBAR))
    else:
        etiquetas.append(("Pendiente", AMBAR) if situacion == "pendiente" else ("Sin asignar", ROJO))
    st.html(f"""<div class="indicadores"><span>Aviones <b>{len(aviones)}</b></span>
        <span>Puertas libres al inicio <b>{len(indices)} / {len(puertas)}</b></span>
        <span>Pasajeros <b>{cifra(pasajeros)}</b></span><span>En conexión <b>{cifra(sum(total_conexiones(a) for a in aviones))}</b></span>
        <span>Asignados <b>{asignados}</b></span>{leyenda(*etiquetas)}</div>""")
    plano = generar_plano(aviones, puertas, asignacion, situacion, anterior)
    with st.container(horizontal=True, horizontal_alignment="center"):
        st.image(plano, width="stretch" if len(puertas) > 12 else 980,
                 alt=f"Plano de {nombre} con {asignados} aviones asignados")
    if resultados:
        comparar_asignaciones(resultados, elegido, pasajeros)
    st.subheader("Matriz de costes")
    if indices:
        filas = [a[0] for a in aviones] + [f"Ficticia {i+1}" for i in range(len(indices) - len(aviones))]
        columnas = [puertas[j][0] for j in indices]
        parejas = [indices.index(j) for j in asignacion] if asignacion else None
        mostrar_matriz(matriz, filas, columnas, prohibitivo, parejas)
        st.caption("Coste en pasajero-metros = pasajeros de salida × distancia a la salida + suma de pasajeros por vuelo de conexión "
                   f"× distancia a su puerta fija. X indica tamaño incompatible (M = {prohibitivo}).")
        if len(indices) > len(aviones):
            st.caption("Las filas ficticias de coste cero representan las puertas sobrantes.")
    else:
        st.caption("No hay puertas disponibles para formar la matriz.")
    if asignacion:
        with st.expander("¿Cómo se calcula el coste de cada avión?"):
            destinos = destinos_conexion(aviones, puertas)
            filas_coste = []
            for avion, j in zip(aviones, asignacion):
                puerta = puertas[j]
                destinos_vuelo = [("Salida", avion[1], distancia_a_salida(puerta))]
                destinos_vuelo += [(v, q, distancia_entre_puertas(puerta, destinos[v])) for v, q in avion[2].items()]
                for destino, cantidad, metros in destinos_vuelo:
                    filas_coste.append([avion[0], puerta[0], destino, cantidad, metros, cantidad*metros])
            st.dataframe(pd.DataFrame(filas_coste, columns=["Avión", "Puerta", "Destino", "Pasajeros", "Metros", "Coste"]), hide_index=True)
    st.subheader("Panel de vuelos")
    panel_vuelos(aviones, puertas, asignacion, situacion != "pendiente")
    editar_datos(nombre, aviones, puertas)
    if suficientes and max(len(aviones), len(indices)) <= 8:
        reto_manual(aviones, puertas, problema)


def explicar_hungaro():
    st.header("Método húngaro")
    ejemplo, selector, anterior, siguiente = st.columns([2, 2.5, 1, 1], vertical_alignment="bottom")
    nombre = ejemplo.selectbox("Ejemplo", ["Matriz matemática 3 × 3", "Ejemplo matemático"])
    filas, columnas = ["A", "B", "C"], ["1", "2", "3"]
    if nombre == "Ejemplo matemático":
        aviones, puertas = escenarios_web_conexiones()[nombre]
        matriz, indices, _ = preparar_matriz_conexiones(aviones, puertas)
        filas, columnas = [a[0] for a in aviones], [puertas[j][0] for j in indices]
    else:
        matriz = [[4, 1, 3], [2, 0, 5], [3, 2, 2]]
    pasos = []
    asignacion, coste = hungaro(matriz, pasos)
    clave = f"paso_{nombre}"
    i = selector.selectbox("Ir a la etapa", range(len(pasos)), key=clave,
                           format_func=lambda i: f"{i+1} · {pasos[i]['titulo']}")
    anterior.button("← Anterior", disabled=i == 0, on_click=estado.update, args=({clave: i-1},), width="stretch")
    siguiente.button("Siguiente →", disabled=i == len(pasos)-1, on_click=estado.update, args=({clave: i+1},), width="stretch")
    paso = pasos[i]
    titulo = paso["titulo"]
    explicaciones = {
        "Matriz original": "Elige una celda por fila y columna para minimizar la suma de costes.",
        "Reducción de filas": "Resta el mínimo de cada fila a todas sus celdas.",
        "Reducción de columnas": "Resta el mínimo de cada columna. Cada asignación completa pierde la misma cantidad.",
        "Emparejamiento de ceros": "Se buscan ceros que no compartan fila ni columna. Un camino aumentante reordena parejas para aumentar su número en uno.",
        "Cobertura mínima": "Cubre todos los ceros con el menor número de líneas. El programa marca las filas no alcanzadas y las columnas alcanzadas desde las filas sin pareja. Si hay menos de n líneas, falta al menos un cero independiente.",
        "Menor valor descubierto": "Busca el menor valor entre las celdas que quedan fuera de las líneas.",
        "Ajuste de la matriz": "Resta el mínimo a las celdas descubiertas y súmalo en los cruces de dos líneas. Las cubiertas una sola vez no cambian. Es equivalente a restar por filas y sumar por columnas, por lo que todas las asignaciones completas cambian por igual.",
        "Asignación final": "Un cero independiente por fila y columna completa la asignación óptima. La matriz reducida es no negativa, así que ninguna asignación puede mejorar el coste reducido cero.",
        "Coste sobre la matriz original": "Se suman los costes originales de las parejas elegidas.",
    }
    st.caption(f"Paso {i+1} de {len(pasos)}")
    st.subheader(titulo)
    dibujo, detalle = st.columns([1.55, 1], gap="medium")
    with dibujo:
        previa = pasos[i-1]["matriz"] if titulo in ("Reducción de filas", "Reducción de columnas", "Ajuste de la matriz") else None
        mostrar_matriz(paso["matriz"], filas, columnas, asignacion=paso["asignacion"], cobertura=paso["cobertura"],
                       minimo=paso["minimo"], anterior=previa, traza=True)
    with detalle:
        st.write(explicaciones[titulo])
        if paso["cobertura"]:
            for etiqueta, nombres, marcas in zip(("Filas", "Columnas"), (filas, columnas), paso["cobertura"]):
                cubiertas = ", ".join(n for n, cubierta in zip(nombres, marcas) if cubierta)
                st.markdown(f"**{etiqueta} cubiertas** · {cubiertas or 'Ninguna'}")
            st.caption("Las líneas azules recorren los bordes de las celdas cubiertas.")
        if paso["minimo"] is not None:
            st.metric("Mínimo descubierto", paso["minimo"])
        if titulo == "Coste sobre la matriz original":
            sumandos = " + ".join(str(matriz[i][j]) for i, j in enumerate(asignacion))
            st.metric("Coste óptimo", coste)
            st.caption(f"{sumandos} = {coste}")
            st.html(leyenda(("Parejas finales", VERDE)))
        else:
            etiquetas = [("Ceros", AZUL)]
            if paso["asignacion"]:
                etiquetas.append(("Ceros independientes", VERDE))
            if previa is not None or paso["minimo"] is not None:
                etiquetas.append(("Celdas modificadas" if previa is not None else "Mínimo descubierto", AMBAR))
            st.html(leyenda(*etiquetas))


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
            grafica = alt.Chart(pd.DataFrame(tiempos)).mark_line(
                strokeWidth=2.8, point=alt.OverlayMarkDef(filled=True, size=75)
            ).encode(
                x=alt.X("n:Q", title="Orden de la matriz", axis=alt.Axis(values=list(tamanos))),
                y=alt.Y("Tiempo (ms):Q", title="Mediana (ms) · escala logarítmica", scale=alt.Scale(type="log"),
                        axis=alt.Axis(tickCount=6, gridOpacity=.45)),
                color=alt.Color("Algoritmo:N", scale=colores_grafica(), legend=alt.Legend(orient="top", title=None)),
                tooltip=[alt.Tooltip("n:Q", title="Orden"), "Algoritmo:N", alt.Tooltip("Tiempo (ms):Q", format=".4f")],
            )
            st.altair_chart(grafica, height=400)
        st.caption("El cronómetro mide los algoritmos sin traza. La gráfica solo incluye tiempos de ejecuciones reales.")
        st.subheader("Costes y brechas")
        mostrar_resultados(filas, altura=352)
        st.download_button("Descargar resultados CSV", pd.DataFrame(filas).to_csv(index=False),
                           file_name="aeromatch_eficiencia.csv", mime="text/csv")
    st.subheader("Complejidad teórica")
    st.markdown("""
| Algoritmo | Tiempo en el peor caso | Espacio auxiliar sin traza |
|---|---|---|
| Fuerza bruta | O(n · n!) | O(n) |
| Greedy | O(n²) | O(n) |
| Método húngaro | O(n⁴) | O(n²) |
""")
    st.caption("El método húngaro eficiente estudiado en clase se puede implementar en O(n³). Aquí conservamos una versión didáctica de reducciones y coberturas: O(n⁴) es la cota de esta implementación, sin traza.")
    n = len(preparar_matriz_conexiones(*escenarios_web_conexiones()["Hora punta"])[0])
    st.caption(f"Fuerza bruta evalúa n! permutaciones. Con las {n} filas de Hora punta serían "
               f"{cifra(factorial(n))}. Por eso se omite si n supera {LIMITE_FUERZA_BRUTA}.")


st.set_page_config(page_title="AeroMatch", page_icon="✈️", layout="wide")
st.html(ESTILOS)
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="cabecera"):
    st.html("""<header class="marca"><span class="marca-icono" aria-hidden="true">✈</span>
      <div><h1>AeroMatch</h1><p>Asignación de puertas de embarque</p></div></header>""", width="content")
    apartado = st.segmented_control("Apartados", ["Simulador", "Método húngaro", "Comparación de eficiencia"],
                                   default="Simulador", required=True, label_visibility="collapsed")
if apartado == "Simulador":
    simulacion()
elif apartado == "Método húngaro":
    explicar_hungaro()
else:
    eficiencia()
st.caption("Estructura de Datos y Algoritmos II · Desarrollo y revisión con asistencia de Codex y otras herramientas de apoyo.")
