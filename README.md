# RuFaS Visualizer

Visualizador interactivo estilo videojuego para el simulador de granjas lecheras [RuFaS](https://github.com/MtCougar/RuFaS) (Ruminant Farm Systems).

## Demo

Abre `rufas_sim.html` directamente en el navegador — no requiere servidor ni instalación.

## Características

- **Pantalla de arranque** con secuencia de boot tipo terminal
- **Configurador de escenario**: nº de vacas, raza, alojamiento, sistema de ordeño, alimentación y duración
- **Simulación animada** en tiempo real con 4 gráficas rolling y HUD de variables clave
- **Pantalla de resultados** con resumen por año y logros desbloqueados

## Archivos

| Archivo | Descripción |
|---|---|
| `rufas_sim.html` | Visualizador principal estilo juego (precompilado) |
| `rufas_viz.html` | Dashboard estático con gráficas completas |
| `build_sim.py` | Genera `rufas_sim.html` desde un CSV de RuFaS |
| `build_visualizer.py` | Genera `rufas_viz.html` desde un CSV de RuFaS |

## Regenerar con tus propios datos

```bash
python3 build_sim.py ruta/al/output.csv
```

El CSV debe ser el archivo `*_all_variables.csv` generado por RuFaS en `output/CSVs/`.

## Stack

- Chart.js 4.4 (gráficas rolling)
- JavaScript vanilla (animación con `requestAnimationFrame`)
- HTML/CSS estático — sin dependencias de servidor
