# Plan: versión web con interfaz visual

Rama: `UI`. Objetivo: que el sorteo de partidos se use desde una página web con interfaz visual, en lugar de la consola, y publicarla como artefacto.

## 1. Arquitectura

La página es estática (HTML, CSS y JavaScript sin servidor ni compilación). Se reescribe en JavaScript solo la lógica de sorteo de `main.py`; los datos siguen saliendo de Python.

```
all_random.json  ──(importar_sofifa.py / actualizar_selecciones.py)──►  se actualiza igual que hoy
       │
       └──► web/equipos.json   (copia generada por scripts/construir_web.py)

web/
├── index.html      estructura de la página
├── estilos.css     visual
├── sorteo.js       lógica pura (port de GestorEquipos), sin DOM
├── app.js          interfaz: eventos, render, localStorage
└── equipos.json    datos
tests/web/sorteo.test.js   pruebas con node:test
```

- **Por qué JavaScript y no Python en el navegador**: un artefacto no ejecuta Python. Pyodide funcionaría, pero pesa unos 10 MB y tarda en cargar; la lógica a portar son unas 150 líneas.
- **La consola se conserva**: `main.py` sigue funcionando igual, con su ejecutable. La web es una segunda interfaz.
- **Una sola fuente de datos**: `all_random.json`. `scripts/construir_web.py` lo copia a `web/equipos.json` y valida el formato. Los importadores no cambian.

## 2. Lógica a portar (`sorteo.js`)

Mismo comportamiento que `GestorEquipos`:

| Python | JavaScript |
|---|---|
| `calcular_estrellas`, `ESCALA_ESTRELLAS` | `calcularEstrellas(rating)` |
| `separar_liga`, `PREFIJOS_LIGAS` | `separarLiga(nombre)` |
| `obtener_equipos_disponibles` (ligas, estrellas, Modo Elite) | `equiposDisponibles(estado)` |
| `_elegir_primer_equipo` (sorteo por nivel) | `elegirPrimerEquipo()` |
| `_elegir_rival` (diferencia máxima, preferir no recientes) | `elegirRival()` |
| `seleccionar_equipos_balanceados` | `sortearPartido()` |
| `resortear_equipo` | `resortearEquipo()` |
| `historial` (deque) | arreglo con tope `partidosSinRepetir * 2` |

El generador de números aleatorios se inyecta como parámetro para que las pruebas sean deterministas. Las pruebas en `tests/web/` replican los casos de `tests/test_main.py`.

## 3. Interfaz

Una sola pantalla, pensada para usarse en el celular junto a la consola de juego y también en una pantalla grande.

1. **Encabezado**: título y número de equipos disponibles con los filtros actuales.
2. **Jugadores**: dos campos de nombre (por defecto Kevin y Allan), con botón para intercambiarlos.
3. **Partido** (zona principal): dos tarjetas enfrentadas con VS en el centro. Cada tarjeta muestra jugador, equipo, liga, estrellas y rating, más un botón **Re-sortear** que cambia solo ese equipo.
   - Indicador de diferencia de rating: verde hasta la diferencia máxima, amarillo hasta +3 y rojo por encima.
   - Animación corta al sortear (los nombres giran como ruleta y se detienen en el resultado).
4. **Botón principal**: "Sortear partido".
5. **Ajustes** (panel desplegable):
   - Ligas como chips seleccionables, con atajos "Todas", "Solo clubes" y "Solo selecciones".
   - Rango de estrellas (mínimo y máximo, de 2.5★ a 5★).
   - Interruptores para Modo Elite (80+) y Sorteo por nivel.
   - Controles numéricos para la diferencia máxima (0 a 20) y los partidos sin repetir (0 a 20).
   - Restablecer valores.
6. **Historial**: los últimos partidos sorteados en la sesión, en una lista compacta.

Avisos en la propia página, no en ventanas emergentes: "los filtros dejan menos de 2 equipos" o "no hubo rival dentro de la diferencia máxima; se eligió el más cercano".

Nombres, ajustes e historial se guardan en `localStorage`, así que se mantienen al recargar.

**Visual**: sigue las reglas de [unslop](https://github.com/heydamir/unslop): rampa neutra ink (tema claro y oscuro), un solo acento musgo de césped, Space Grotesk con JetBrains Mono para las cifras, iconos de línea y nada de emoji, degradados ni brillos. El color fuerte se reserva para el momento principal: los cromos, con estrellas doradas y un escudo del color de su liga. No se usan logos ni escudos reales de EA o de los clubes: cada equipo lleva sus iniciales. La firma es la línea de medio campo con el círculo central detrás del vs.

## 4. Publicación

### Artefacto de Claude
- Se publica la carpeta `web/` con `publish_files` (index.html, CSS, JS y JSON). El artefacto nace privado; compartirlo queda a tu criterio.
- Cada cambio relevante se publica como una versión nueva con etiqueta (`v0.1`, `v0.2`, …), que coincide con el commit.

### GitHub Pages
- Un workflow `.github/workflows/pages.yml` publica `web/` en cada push a `main` (sin compilación: sube la carpeta tal cual).
- El repositorio es `keevin-e/EA26_RandomGeneratorMatches`: el dueño debe activar Pages en *Settings → Pages → Source: GitHub Actions*. La URL quedaría en `https://keevin-e.github.io/EA26_RandomGeneratorMatches/`.
- Mientras la rama `UI` no se fusione con `main`, Pages no publica nada.

### Al actualizar ratings
Correr el importador y `scripts/construir_web.py`. Pages se actualiza solo con el push a `main`; el artefacto se republica con `equipos.json`.

## 5. Fases y commits

| Fase | Contenido | Estado |
|---|---|---|
| 0 | Este plan | Hecho |
| 1 | `sorteo.js` + pruebas con node:test + `construir_web.py` | Hecho |
| 2 y 3 | Interfaz completa: cromos, ajustes, historial, animación de ruleta y diseño adaptable | Hecho, artefacto v0.1 |
| 4 | Workflow de GitHub Pages y README actualizado | Hecho |

Cada fase es un commit (o varios pequeños) en la rama `UI`; al terminar se abre un PR hacia `main`.

## 6. Decisiones tomadas

- **Publicación**: artefacto de Claude y GitHub Pages.
- **Consola**: se mantiene; `main.py` y su ejecutable siguen funcionando junto a la web.
- **Datos del usuario**: nombres, ajustes e historial se guardan en el navegador (`localStorage`), por dispositivo.
