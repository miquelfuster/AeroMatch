# AeroMatch

AeroMatch es una práctica de Estructura de Datos y Algoritmos II de segundo curso de Ingeniería Matemática en la Universidad Alfonso X el Sabio. Usa datos simulados para asignar aviones a puertas de embarque y minimizar la distancia total recorrida por los pasajeros.

## Instalación y ejecución

Con Python 3.12, ejecuta estos comandos en PowerShell desde la carpeta `AeroMatch`. El entorno se crea en una carpeta contigua.

```powershell
py -3.12 -m venv ..\AeroMatch-venv
..\AeroMatch-venv\Scripts\python.exe -m pip install streamlit==1.68.0 pandas==3.1.2 altair==6.4.0
..\AeroMatch-venv\Scripts\python.exe -B -m streamlit run app.py
```

Abre la dirección que indica Streamlit en la terminal, normalmente [localhost:8501](http://127.0.0.1:8501). Si el entorno ya está preparado, basta con el último comando.

En Linux o macOS, crea el entorno con `python3.12 -m venv ../AeroMatch-venv` y usa `../AeroMatch-venv/bin/python` para instalar las dependencias y ejecutar la aplicación.

## Pruebas y ejecución por terminal

```powershell
..\AeroMatch-venv\Scripts\python.exe -B pruebas.py
..\AeroMatch-venv\Scripts\python.exe -B main.py
..\AeroMatch-venv\Scripts\python.exe -B comparacion.py
```

`pruebas.py` verifica los costes, las restricciones, la traza del método húngaro y las 19 683 matrices ternarias de orden 3. `main.py` resuelve siete escenarios de ejemplo. `comparacion.py` mide los tiempos de los algoritmos en matrices reproducibles.

## Modelo de asignación

Cada avión recibe una puerta disponible y compatible con su tamaño. Cada puerta admite como máximo un avión. El coste de asignar el avión `i` a la puerta `j` se mide en pasajero-metros.

```text
C[i][j] = pasajeros_salida[i] * distancia_salida[j]
        + pasajeros_conexion[i] * distancia_conexion[j]
```

El objetivo es minimizar la suma de esos costes. Se excluyen las puertas ocupadas. Si sobran puertas, se añaden filas ficticias de coste cero para obtener una matriz cuadrada. Una pareja incompatible se marca con `X` y recibe un coste mayor que el de cualquier asignación válida completa.

| Algoritmo | Procedimiento | Tiempo en el peor caso | Espacio auxiliar sin traza |
|---|---|---|---|
| Fuerza bruta | Enumera las permutaciones y elige la de menor coste. | O(n · n!) | O(n) |
| Greedy | Para cada avión en orden, elige la puerta libre de menor coste en la matriz. | O(n²) | O(n) |
| Método húngaro | Reduce filas y columnas, empareja ceros por caminos aumentantes y ajusta la matriz a partir de una cobertura mínima. | O(n⁴) | O(n²) |

`n` es el orden de la matriz cuadrada. La cota del método húngaro se obtiene con hasta `n` aumentos y O(n) búsquedas y ajustes de O(n²) entre aumentos.

## Simulador y límites

El simulador permite comparar asignaciones en el plano y consultar la matriz y los vuelos. También incluye un reto manual para escenarios pequeños. Los otros dos apartados presentan la traza del método húngaro y comparan los tiempos medidos.

El plano es esquemático. El modelo usa distancias fijas y restricciones de tamaño y disponibilidad. Si faltan puertas compatibles, puede no existir una asignación válida. Greedy puede bloquearse aunque exista una solución. La fuerza bruta se omite cuando la matriz supera ocho filas, incluidas las ficticias.

## Asistencia en el desarrollo

El desarrollo y la revisión contaron con asistencia de Codex y otras herramientas de apoyo. El plano y dos escenarios reproducibles se adaptaron a partir del código de referencia aportado para la práctica.
