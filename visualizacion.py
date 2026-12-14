from random import Random

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError as error:
    raise SystemExit(f"Tkinter no está disponible en este Python. {error}") from None

from algoritmos import LIMITE_FUERZA_BRUTA, algoritmos_disponibles, resolver_asignacion
from datos import escenarios, es_compatible, generar_datos, preparar_matriz


def dibujar_aeropuerto(canvas, aviones, puertas, asignacion):
    canvas.delete("all")
    ocupantes = [None] * len(puertas)
    if asignacion is not None:
        for avion, puerta in enumerate(asignacion):
            ocupantes[puerta] = aviones[avion][0]

    canvas.create_line(16, 94, 890, 94, fill="#61768a", width=2)
    for i, puerta in enumerate(puertas):
        x = 16 + (i % 6) * 146
        y = 10 + (i // 6) * 96
        if not puerta[4]:
            estado, color = "Ocupada", "#e0e4e9"
        elif ocupantes[i] is not None:
            estado, color = f"Avión {ocupantes[i]} asignado", "#c5ecdb"
        elif any(es_compatible(avion, puerta) for avion in aviones):
            estado, color = "Libre", "#d8ebfa"
        else:
            estado, color = "Libre · incompatible", "#f9dfcb"

        canvas.create_line(x + 67, 94, x + 67, y + 36, fill="#61768a")
        canvas.create_rectangle(x, y, x + 134, y + 72, fill=color, outline="#61768a")
        canvas.create_text(x + 67, y + 18, text=puerta[0], font=("Segoe UI", 11, "bold"))
        canvas.create_text(x + 67, y + 39, text=f"Tamaño máx. {puerta[3]}")
        canvas.create_text(x + 67, y + 57, text=estado)


def mostrar_matriz(tabla, aviones, puertas, matriz, indices_puertas, prohibitivo):
    tabla.delete(*tabla.get_children())
    columnas = ["Avión"] + [puertas[indice][0] for indice in indices_puertas]
    tabla.configure(columns=columnas)
    for columna in columnas:
        tabla.heading(columna, text=columna)
        ancho = 110 if columna == "Avión" else 58
        tabla.column(columna, width=ancho, minwidth=ancho, anchor="center")

    for i, fila in enumerate(matriz):
        etiqueta = f"{aviones[i][0]} (tam. {aviones[i][3]})" if i < len(aviones) else "Ficticia"
        costes = ["X" if coste == prohibitivo else coste for coste in fila]
        tabla.insert("", "end", values=[etiqueta] + costes)


def crear_interfaz(ventana):
    ventana.title("AeroMatch · Asignación de puertas")
    ventana.resizable(False, False)
    marco = ttk.Frame(ventana, padding=12)
    marco.grid()
    generador = Random()
    aviones = puertas = matriz = indices_puertas = []
    prohibitivo = 0

    def cargar(aviones_nuevos, puertas_nuevas):
        nonlocal aviones, puertas, matriz, indices_puertas, prohibitivo
        aviones, puertas = aviones_nuevos, puertas_nuevas
        matriz, indices_puertas, prohibitivo = preparar_matriz(aviones, puertas)
        nombres = [nombre for nombre, _ in algoritmos_disponibles]
        aviso = ""
        if len(indices_puertas) > LIMITE_FUERZA_BRUTA:
            nombres.remove("Fuerza bruta")
            aviso = f"Fuerza bruta disponible hasta {LIMITE_FUERZA_BRUTA} filas."
        selector_algoritmo.configure(values=nombres)
        if selector_algoritmo.get() not in nombres:
            selector_algoritmo.set("Método húngaro")
        aviso_algoritmo.configure(text=aviso)
        tabla_resultados.delete(*tabla_resultados.get_children())
        detalle.configure(text="Selecciona un algoritmo para resolver el escenario.")
        mostrar_matriz(tabla_matriz, aviones, puertas, matriz, indices_puertas, prohibitivo)
        dibujar_aeropuerto(canvas, aviones, puertas, None)

    def seleccionar(_evento=None):
        _, aviones_nuevos, puertas_nuevas = escenarios[selector_escenario.current()]
        cargar(aviones_nuevos, puertas_nuevas)

    def generar():
        try:
            numero_aviones = int(entrada_aviones.get())
            numero_puertas = int(entrada_puertas.get())
        except ValueError:
            messagebox.showerror("Tamaño del escenario", "Escribe dos números enteros.", parent=ventana)
            return
        if not (1 <= numero_aviones <= 10 and 1 <= numero_puertas <= 12):
            messagebox.showerror("Tamaño del escenario", "Indica entre 1 y 10 aviones y entre 1 y 12 puertas.", parent=ventana)
            return
        selector_escenario.set("Escenario aleatorio")
        cargar(*generar_datos(numero_aviones, numero_puertas, generador, con_restricciones=True))

    def ejecutar(comparar=False):
        permitido = selector_algoritmo.cget("values")
        for nombre, algoritmo in algoritmos_disponibles:
            if nombre not in permitido or (not comparar and nombre != selector_algoritmo.get()):
                continue
            asignacion, coste, tiempo, estado = resolver_asignacion(
                algoritmo, matriz, indices_puertas, len(aviones), prohibitivo
            )
            coste_texto = "--" if coste is None else str(coste)
            tiempo_texto = "--" if tiempo is None else f"{tiempo * 1000:.3f}"
            valores = (nombre, coste_texto, tiempo_texto, estado)
            if tabla_resultados.exists(nombre):
                tabla_resultados.item(nombre, values=valores)
            else:
                tabla_resultados.insert("", "end", iid=nombre, values=valores)
            detalle.configure(text=f"{nombre} · {estado}")
            dibujar_aeropuerto(canvas, aviones, puertas, asignacion)

    controles = ttk.Frame(marco)
    controles.grid(row=0, sticky="w", pady=(0, 6))
    ttk.Label(controles, text="Escenario").grid(row=0, column=0, padx=(0, 6))
    selector_escenario = ttk.Combobox(controles, width=33, state="readonly",
                                     values=[nombre for nombre, _, _ in escenarios])
    selector_escenario.grid(row=0, column=1, padx=(0, 18))
    selector_escenario.bind("<<ComboboxSelected>>", seleccionar)
    ttk.Label(controles, text="Aviones").grid(row=0, column=2)
    entrada_aviones = ttk.Spinbox(controles, from_=1, to=10, width=4)
    entrada_aviones.set("3")
    entrada_aviones.grid(row=0, column=3, padx=(6, 12))
    ttk.Label(controles, text="Puertas").grid(row=0, column=4)
    entrada_puertas = ttk.Spinbox(controles, from_=1, to=12, width=4)
    entrada_puertas.set("5")
    entrada_puertas.grid(row=0, column=5, padx=6)
    ttk.Button(controles, text="Generar escenario", command=generar).grid(row=0, column=6)

    acciones = ttk.Frame(marco)
    acciones.grid(row=1, sticky="w", pady=(0, 6))
    selector_algoritmo = ttk.Combobox(acciones, width=18, state="readonly")
    selector_algoritmo.set("Método húngaro")
    selector_algoritmo.grid(row=0, column=0, padx=(0, 6))
    ttk.Button(acciones, text="Ejecutar", command=ejecutar).grid(row=0, column=1, padx=(0, 6))
    ttk.Button(acciones, text="Comparar algoritmos", command=lambda: ejecutar(True)).grid(row=0, column=2)
    aviso_algoritmo = ttk.Label(acciones)
    aviso_algoritmo.grid(row=0, column=3, padx=8)

    detalle = ttk.Label(marco)
    detalle.grid(row=2, sticky="w", pady=(2, 4))
    canvas = tk.Canvas(marco, width=908, height=188, bg="#f4f8fc", highlightthickness=0)
    canvas.grid(row=3, sticky="w")

    ttk.Label(marco, text="Matriz de costes · X = incompatible · Las puertas ocupadas se excluyen").grid(
        row=4, sticky="w", pady=(8, 3)
    )
    marco_matriz = ttk.Frame(marco)
    marco_matriz.grid(row=5, sticky="ew")
    tabla_matriz = ttk.Treeview(marco_matriz, show="headings", height=7)
    tabla_matriz.pack(side="left", fill="x", expand=True)
    barra = ttk.Scrollbar(marco_matriz, orient="vertical", command=tabla_matriz.yview)
    barra.pack(side="right", fill="y")
    tabla_matriz.configure(yscrollcommand=barra.set)

    columnas = ("Algoritmo", "Coste (pasajero-metros)", "Tiempo (ms)", "Estado")
    tabla_resultados = ttk.Treeview(marco, columns=columnas, show="headings", height=3)
    tabla_resultados.grid(row=6, sticky="ew", pady=(8, 0))
    for columna, ancho in zip(columnas, [160, 185, 110, 450]):
        tabla_resultados.heading(columna, text=columna)
        tabla_resultados.column(columna, width=ancho, anchor="w")

    selector_escenario.current(0)
    seleccionar()


if __name__ == "__main__":
    try:
        ventana = tk.Tk()
    except tk.TclError as error:
        raise SystemExit(f"No se pudo iniciar Tcl/Tk. {error}") from None
    crear_interfaz(ventana)
    ventana.mainloop()
