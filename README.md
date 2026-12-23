# AeroMatch

Proyecto de Estructura de Datos y Algoritmos II — Miquel Fuster.

Simulador que asigna aviones de llegada a puertas libres y compatibles, minimizando la distancia que recorren sus pasajeros hasta la salida o su siguiente vuelo. Compara Greedy, fuerza bruta y el método húngaro, tanto en coste como en tiempo de ejecución.

## Cómo ejecutar el programa

Con Python 3.12, abre la terminal en la carpeta del proyecto. La primera vez, instala las dependencias:

```bash
python -m pip install streamlit==1.68.0 pandas==3.1.2 altair==6.4.0
```

Para abrir la web:

```bash
python -m streamlit run app.py
```

Si no se abre automáticamente, entra en http://localhost:8501.

## Ejemplos, comparación y pruebas

```bash
python main.py
python comparacion.py
python pruebas.py
```

Estos comandos ejecutan, respectivamente, los ejemplos, la comparación de eficiencia y las pruebas. La fuerza bruta se limita a matrices de hasta orden 8.

El desarrollo y la revisión contaron con apoyo de Codex y otras herramientas de IA. El plano y dos escenarios se adaptaron a partir del código de referencia de la práctica.
