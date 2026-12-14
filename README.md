# AeroMatch

AeroMatch es una práctica de Estructura de Datos y Algoritmos II de segundo curso de Ingeniería Matemática en la Universidad Alfonso X el Sabio. Compara tres estrategias de asignación de aviones a puertas mediante datos simulados y una interfaz web local.

## Problema

El coste de asignar el avión \(i\) a la puerta \(j\) es la suma de los pasajeros de salida multiplicados por la distancia a la salida y los pasajeros en conexión multiplicados por la distancia a conexiones. La unidad es pasajero-metros. El objetivo es minimizar el coste total y dar exactamente una puerta a cada avión. Una puerta admite como máximo un avión, debe estar disponible y debe aceptar su tamaño.

Para formar la matriz cuadrada se descartan las puertas ocupadas y, si sobran puertas disponibles, se añaden filas ficticias de coste cero. Si faltan puertas disponibles, el problema es inviable. Las parejas incompatibles se penalizan con `M = n * coste_maximo_valido + 1`. Como todos los costes válidos son enteros no negativos, cualquier asignación que contenga `M` cuesta más que una asignación completamente compatible.

## Algoritmos

| Algoritmo | Función en la práctica | Tiempo, caso peor | Espacio auxiliar |
|---|---|---|---|
| Fuerza bruta | Enumera permutaciones y sirve como referencia exacta para matrices pequeñas. Se ejecuta hasta 8 filas. | `O(n · n!)` | `O(n)` |
| Greedy | Elige la puerta libre más barata para cada avión en orden. Sirve de referencia rápida y puede bloquearse aunque exista una solución. | `O(n²)` | `O(n)` |
| Método húngaro | Encuentra un óptimo mediante reducciones, caminos aumentantes, cobertura mínima de ceros y ajustes. | `O(n⁴)` | `O(n²)` |

`n` es el orden de la matriz cuadrada. El espacio auxiliar excluye la entrada. En el húngaro, cada búsqueda y ajuste cuesta `O(n²)`. Entre dos aumentos hay como máximo `O(n)` ajustes y se realizan `n` aumentos. La traza didáctica guarda copias y se desactiva al medir.

## Instalación y ejecución

Comandos para PowerShell desde la carpeta del proyecto. Se comprobó con Python 3.12 y las versiones fijadas en `requirements.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

La web está disponible en `http://127.0.0.1:8501`. En Linux y macOS se puede sustituir el ejecutable del entorno por `./.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe pruebas.py
.\.venv\Scripts\python.exe comparacion.py
```

La simulación incluye siete escenarios y generación por semilla. El laboratorio húngaro muestra los pasos reales de dos ejemplos. El análisis de eficiencia ejecuta las mediciones cuando se pulsa el botón y utiliza las mismas instancias para todos los métodos.

## Resultado de referencia

| Método | Asignación | Coste en pasajero-metros |
|---|---|---:|
| Greedy | A → G1, B → G2, C → G3 | 71 000 |
| Fuerza bruta y húngaro | A → G2, B → G1, C → G3 | 61 000 |

La reducción sobre Greedy es del **14,08 %**. La brecha de Greedy sobre el óptimo es del **16,39 %**. La validación incluye 130 escenarios con una enumeración directa independiente y 126 matrices cuadradas. La comparación predeterminada usa tres semillas y cinco repeticiones por algoritmo e instancia. Se registra la mediana de los tiempos, excluyendo la generación de datos y su presentación.

## Archivos

- `app.py` y `.streamlit/config.toml` contienen la interfaz y su configuración visual y local.
- `datos.py` define los escenarios, la compatibilidad y las matrices de costes.
- `algoritmos.py` contiene los métodos de asignación y su validación.
- `main.py`, `comparacion.py` y `pruebas.py` ejecutan los ejemplos, los experimentos y las comprobaciones.
- `visualizacion.py` conserva temporalmente la interfaz anterior en Tkinter.
- `requirements.txt` define las dependencias directas de la web.

## Límites

El modelo cubre una única franja con disponibilidad fija y distancias simuladas. El simulador admite hasta 10 aviones y 12 puertas. Se trata de un modelo docente. Sus tiempos dependen del equipo y de las instancias sintéticas utilizadas.

El desarrollo y la revisión del código contaron con asistencia de IA. La exposición y cualquier declaración académica formal deben ajustarse a las normas de la asignatura.
