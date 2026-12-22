# AeroMatch

Práctica de Estructura de Datos y Algoritmos II de segundo curso de Ingeniería Matemática (UAX). El programa asigna aviones que aterrizan a puertas disponibles para minimizar el recorrido total de sus pasajeros. Tras la exposición inicial, el modelo se amplió para considerar vuelos de conexión concretos, en lugar de una zona común de escalas.

## Instalación y ejecución

Con Python 3.12, ejecuta desde la carpeta del proyecto:

```powershell
py -3.12 -m venv ..\AeroMatch-venv
..\AeroMatch-venv\Scripts\python.exe -m pip install streamlit==1.68.0 pandas==3.1.2 altair==6.4.0
..\AeroMatch-venv\Scripts\python.exe -B -m streamlit run app.py
```

En Linux/macOS, desde la misma carpeta:

```bash
python3.12 -m venv ../AeroMatch-venv
../AeroMatch-venv/bin/python -m pip install streamlit==1.68.0 pandas==3.1.2 altair==6.4.0
../AeroMatch-venv/bin/python -B -m streamlit run app.py
```

Abre la dirección que indica Streamlit, normalmente http://localhost:8501.

Los programas de terminal no requieren dependencias externas:

```text
python pruebas.py
python main.py
python comparacion.py
```

## Modelo

Los vuelos de conexión ya están estacionados en puertas fijas. Cada avión de llegada puede transportar pasajeros que salen del aeropuerto y otros que deben tomar uno o varios vuelos de conexión. Cada puerta libre recibe como máximo un avión compatible con su tamaño (1, 2 o 3). Las puertas bloqueadas y las de conexión quedan fuera de la asignación.

En el plano esquemático, el pasillo tiene la salida en la posición 0 y cada puerta está a 30 m del pasillo. Si una puerta está en posición x, la distancia a la salida es 30+x. Entre puertas distintas en posiciones x e y, la distancia por el pasillo es 60+|x-y|. Los datos no corresponden a un aeropuerto real. Los tamaños solo expresan compatibilidad con la puerta; no modelan aforo ni capacidad de la aeronave.

Para asignar el avión i a la puerta j se calcula el coste en pasajero-metros:

```text
C[i][j] = pasajeros_salida[i] * distancia_salida[j]
        + suma(pasajeros_conexion[i][k] * distancia_entre_puertas[j][k])
```

Los dos tipos de pasajeros tienen el mismo peso. Se busca minimizar la suma de costes. Si sobran puertas libres, se añaden filas ficticias de coste cero hasta formar una matriz cuadrada. Un emparejamiento incompatible recibe M = n * Cmax + 1, mayor que el coste total de cualquier solución válida, y se verifica al terminar.

## Algoritmos

| Algoritmo | Idea | Tiempo (peor caso) | Espacio auxiliar sin traza |
|---|---|---|---|
| Greedy | Elige la puerta libre más barata para cada avión por orden de la lista. | O(n²) | O(n) |
| Fuerza bruta | Enumera permutaciones y busca el coste mínimo. | O(n · n!) | O(n) |
| Método húngaro | Reduce filas y columnas, empareja ceros y ajusta la matriz a partir de una cobertura mínima. | O(n⁴) | O(n²) |

n es el número de puertas libres (orden de la matriz cuando existen suficientes puertas). La implementación concreta del método húngaro puede realizar O(n) búsquedas y ajustes de O(n²) entre aumentos y hasta n aumentos. La versión eficiente estudiada en clase puede llegar a O(n³); se conserva aquí la implementación didáctica utilizada en la exposición, que permite seguir las reducciones y coberturas. Para construir la matriz, con a llegadas, n puertas libres y hasta r vuelos de conexión por llegada, se calculan a·n costes, cada uno en O(r+1), más el relleno de filas ficticias. La matriz cuadrada ocupa O(n²).

### Del ejercicio de clase al programa

Consideramos una asignación de tres filas a tres columnas, como en la sesión de optimización. Una de las matrices de práctica ya comprobadas en `pruebas.py` es:

```text
Original          Reducida          Ajustada
7  7  2           3  5  0           0  2  0
8  7  1           5  6  0           2  3  0
4  2  4           0  0  2           0  0  5
```

Greedy elige (1,3), (2,2), (3,1), con coste 13. Al restar los mínimos de fila (2, 1, 2) y columna (2, 0, 0), aparecen ceros que se cubren con dos líneas (fila 3 y columna 3). Restamos el menor valor descubierto, 3, fuera de las líneas y lo sumamos en su intersección. Ahora hay tres ceros independientes: (1,1), (2,3), (3,2). El coste se calcula en la matriz original: 7+1+2=10, igual al de fuerza bruta. Las operaciones de fila y columna no cambian qué asignación minimiza el coste, porque cada solución toma una casilla de cada fila y de cada columna.

El mismo procedimiento se aplica a la matriz de aviones y puertas; los algoritmos solo reciben costes. Esta separación conecta la optimización con el análisis teórico y empírico de eficiencia de la asignatura. Puede comprobarse sin instalar la web:

```powershell
python -c "from algoritmos import greedy,fuerza_bruta,hungaro; m=[[7,7,2],[8,7,1],[4,2,4]]; print(greedy(m), fuerza_bruta(m), hungaro(m))"
```

## Resultados reproducibles

| Escenario | Llegadas / puertas totales | Greedy | Fuerza bruta | Húngaro |
|---|---:|---:|---:|---:|
| Ejemplo matemático | 2 / 4 | 28 500 | 27 500 | 27 500 |
| Hora punta (semilla 2042) | 16 / 20 | No viable | Omitida | 645 180 |
| Comparación completa (semilla 2036) | 7 / 10 | 136 950 | 133 950 | 133 950 |

Costes en pasajero-metros. En el ejemplo, Greedy asigna A a G1 y B a G2. Los métodos exactos intercambian ambas puertas y reducen el recorrido en 1 000 pasajero-metros (3,51 % respecto a Greedy).

La fuerza bruta se omite si la matriz supera ocho filas, incluidas las ficticias. Greedy puede bloquearse aunque exista solución. La comparación experimental usa semillas 2026–2028, matrices sin incompatibilidades y dos vuelos fijos; mide la mediana de cinco ejecuciones de cada algoritmo en terminal. La web emplea la semilla 2026 y tres repeticiones. Los tiempos dependen del equipo y excluyen la preparación de la matriz.

## Interfaz y límites

- Simulador: plano con salida, llegadas, conexiones fijas y puertas bloqueadas; comparación de los tres métodos, matriz y detalle del cálculo por destino.
- Escenario personalizado: número de llegadas, puertas, conexiones fijas, bloqueadas, semilla y tamaños. Se pueden editar pasajeros y tamaños, bloquear/liberar puertas sin vuelo fijo y hacer asignaciones manuales en casos pequeños.
- Método húngaro: explicación paso a paso con matrices y ceros independientes.
- Eficiencia: comparación de tiempos, costes y complejidad, con descarga de los resultados en CSV.

El proyecto no planifica horarios, retrasos ni despegues, ni tiene en cuenta a quienes llegan desde fuera del aeropuerto para embarcar. Los vuelos de conexión no se reasignan, pues eso cambiaría el tipo de problema matemático.

`pruebas.py` conserva la regresión del modelo presentado y comprueba la generación de 120 escenarios nuevos frente a permutaciones independientes, así como las 19 683 matrices ternarias de orden 3, restricciones, traza del húngaro, empates y validación de datos.

## Asistencia en el desarrollo

El desarrollo y revisión contaron con asistencia de Codex y otras herramientas de apoyo. El plano y dos escenarios reproducibles se adaptaron a partir del código de referencia aportado para la práctica.
