# AeroMatch

Práctica de Estructura de Datos y Algoritmos II de segundo curso de Ingeniería Matemática en la Universidad Alfonso X el Sabio. AeroMatch compara tres algoritmos para asignar aviones a puertas y minimizar la distancia total recorrida por los pasajeros. Los datos son simulados.

## Instalación y ejecución

Ejecuta estos comandos desde la carpeta del proyecto con Python 3.12 y PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Si ya existe el entorno local, omite su creación. Abre [localhost:8501](http://127.0.0.1:8501) en el navegador. En Linux o macOS, usa `./.venv/bin/python` como ejecutable del entorno. Streamlit proporciona la web, pandas las tablas y Altair las gráficas. El plano es un SVG generado en Python y mostrado con `st.image`.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe pruebas.py
.\.venv\Scripts\python.exe comparacion.py
```

`main.py` resuelve los siete escenarios por terminal. `pruebas.py` comprueba restricciones, trazas, reproducibilidad y las 19 683 matrices ternarias de orden 3. `comparacion.py` ejecuta la comparación completa con varias semillas y los escenarios con restricciones.

## Simulador

| Escenario | Aviones | Puertas | Semilla | Restricciones |
|---|---:|---:|---:|---|
| Hora punta (inicial) | 16 | 20 | 2042 | Sí |
| Comparación completa | 7 | 8 | 2036 | Sí |
| Personalizado | 1–20 | 1–24 | 0–4 294 967 295 | Opcionales |

Pulsa **Resolver y comparar** y elige el algoritmo que quieras ver. Cambiar la vista conserva los cálculos y los tiempos. El borde ámbar marca los aviones que cambian de puerta respecto a la solución anterior del mismo escenario. El plano es esquemático. Las distancias para el cálculo proceden de los datos de las puertas.

En **Hora punta** hay 3 103 pasajeros y 19 puertas disponibles. Greedy obtiene 723 908 pasajero-metros y el método húngaro 615 504. La diferencia de 108 404 supone una reducción del 14,97 % y un ahorro medio de 34,94 m por pasajero. En **Comparación completa**, Greedy obtiene 261 257 y ambos métodos exactos obtienen 207 855. Los dos escenarios usan `generar_datos` con semillas fijas.

**Personalizado** comienza con 12 aviones, 16 puertas, semilla 2026 y restricciones activadas. Cambiar los parámetros regenera los datos y descarta las ediciones de ese escenario. Con 20 aviones, 24 puertas, semilla 2002 y restricciones activadas, Greedy se bloquea y el método húngaro encuentra una solución. Debajo del plano se pueden consultar los resultados, desplazar la matriz, revisar los vuelos y editar o restaurar los datos. Los cambios se guardan en la sesión.

El reto manual admite hasta ocho aviones y ocho puertas, con suficientes puertas disponibles. Para jugar sin ver el óptimo, abre el reto antes de resolver y pide la comparación cuando tengas una asignación. En **Método húngaro** se puede recorrer la traza de dos ejemplos de orden tres, incluido el aeropuerto original.

## Modelo matemático

```text
C[i][j] = pasajeros_salida[i] * distancia_salida[j]
        + pasajeros_conexion[i] * distancia_conexion[j]
```

Se minimiza la suma de costes en pasajero-metros. Cada avión recibe una puerta y cada puerta admite a lo sumo un avión. Se excluyen las puertas ocupadas. Si quedan menos puertas que aviones, el recuento basta para detectar que no hay solución. Si sobran puertas, se añaden filas ficticias de coste cero hasta formar una matriz cuadrada.

Cada incompatibilidad de tamaño se representa con una X y se calcula como `M = n * coste_maximo_valido + 1`, donde `n` es el orden de la matriz. Si no hay costes válidos, el máximo vale cero. Una asignación válida cuesta como máximo `M - 1`, de modo que un óptimo que incluya una X demuestra la inviabilidad.

## Algoritmos y comparación

| Algoritmo | Procedimiento | Tiempo, peor caso | Espacio auxiliar sin traza |
|---|---|---|---|
| Fuerza bruta | Enumera las permutaciones con `itertools.permutations` y elige la de menor coste. | O(n · n!) | O(n) |
| Greedy | Recorre las filas en orden y elige la puerta libre de menor coste en la matriz penalizada. | O(n²) | O(n) |
| Método húngaro | Reduce filas y columnas, empareja ceros por caminos aumentantes, cubre los ceros con el mínimo de líneas y ajusta con el mínimo descubierto. Calcula el coste final en la matriz original. | O(n⁴) | O(n²) |

Un bloqueo de Greedy puede deberse a sus decisiones previas. En el aeropuerto original da **71 000** y los dos métodos exactos dan **61 000**. La reducción del **14,08 %** se calcula sobre el coste de Greedy. La brecha del **16,39 %** se calcula sobre el óptimo.

En el método húngaro cada búsqueda y ajuste cuesta O(n²). El ajuste conserva los caminos alternantes ya alcanzados y crea al menos un cero que llega a una columna nueva. Hay hasta O(n) ajustes entre aumentos y n aumentos, lo que da la cota O(n⁴).

En la web se usan los órdenes 3, 5, 7, 8, 10 y 20, con opción de incluir 50 y 100. Cada par de semilla y tamaño genera una matriz independiente, común a los tres métodos. Se toma la mediana de tres tiempos con `perf_counter()`, con la semilla 2026. La generación, la traza y la presentación quedan fuera del cronómetro. Los tiempos dependen del equipo.

## Límites y autoría

Fuerza bruta admite hasta ocho filas, incluidas las ficticias. En Hora punta tendría que evaluar 19! permutaciones y se omite. La brecha porcentual queda como `n/d` cuando falta un coste válido o el óptimo vale cero. La reducción porcentual requiere un coste de Greedy distinto de cero.

El desarrollo y la revisión contaron con asistencia de Codex y otras herramientas de apoyo. El plano y los dos escenarios reproducibles se adaptaron a partir del código de referencia aportado para esta práctica. La exposición y cualquier declaración académica formal deben ajustarse a las normas de la asignatura.
