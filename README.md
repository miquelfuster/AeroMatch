# AeroMatch

Práctica de Estructura de Datos y Algoritmos II de segundo curso de Ingeniería Matemática en la Universidad Alfonso X el Sabio. AeroMatch compara tres algoritmos para asignar aviones a puertas y minimizar la distancia total recorrida por los pasajeros. Los datos son simulados.

## Instalación y ejecución

Ejecuta estos comandos desde la carpeta del proyecto con Python 3.12 y PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Si ya existe el entorno local, omite su creación. La web se abre en [localhost:8501](http://127.0.0.1:8501). En Linux o macOS, usa `./.venv/bin/python` como ejecutable del entorno. Streamlit proporciona la web, pandas las tablas y Altair la gráfica de tiempos.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe pruebas.py
.\.venv\Scripts\python.exe comparacion.py
```

`main.py` resuelve los siete escenarios por terminal. `pruebas.py` comprueba restricciones, trazas, reproducibilidad y las 19 683 matrices ternarias de orden 3. `comparacion.py` ejecuta la comparación completa con varias semillas y los escenarios con restricciones.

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

El método húngaro de clase hace búsquedas y ajustes de O(n²). Cada ajuste sin aumento amplía el conjunto alcanzable. Con hasta O(n) ajustes por aumento y n aumentos se obtiene la cota O(n⁴).

En la web se usan los órdenes 3, 5, 7, 8, 10 y 20, con opción de incluir 50 y 100. Cada par de semilla y tamaño genera una matriz independiente, común a los tres métodos. Se toma la mediana de tres tiempos con `perf_counter()`, con la semilla 2026. La generación, la traza y la presentación quedan fuera del cronómetro. Los tiempos dependen del equipo.

## Límites y autoría

Fuerza bruta admite hasta ocho filas. El simulador permite generar hasta diez aviones y doce puertas. La disponibilidad es fija en cada ejecución y los datos editados viven en la sesión. La brecha porcentual queda como `n/d` cuando falta un coste válido o el óptimo vale cero.

El desarrollo y la revisión contaron con asistencia de Codex. La exposición y cualquier declaración académica formal deben ajustarse a las normas de la asignatura.
