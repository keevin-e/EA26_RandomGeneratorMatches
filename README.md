# FC 26 Random Club ⚽️

Programa de terminal que sortea partidos equilibrados de EA Sports FC entre dos jugadores. Elige dos equipos (clubes o selecciones) con un rating parecido y se los asigna al azar a cada jugador.

## Características

- **Partidos equilibrados**: la diferencia de rating entre ambos equipos no pasa de un máximo configurable (2 por defecto).
- **Clubes y selecciones**: Premier League, La Liga, Serie A, Bundesliga, Ligue 1, Liga Argentina, MLS y las selecciones nacionales, incluidas las 48 del Mundial 2026.
- **Estrellas**: el rating se convierte en estrellas al estilo de EA FC (de 2.5★ a 5★).
- **Filtros**: por liga (o solo clubes / solo selecciones) y por rango de estrellas.
- **Modo Elite**: solo equipos con rating 80 o más.
- **Sorteo por nivel**: cada nivel de estrellas tiene la misma probabilidad, para que no dominen los niveles con más equipos.
- **Sin repeticiones**: evita repetir equipos usados en los últimos partidos (3 por defecto).
- **Re-sorteo**: cambia el equipo de un jugador sin tocar el del rival.

## Requisitos

- Python 3.9 o superior
- Dependencias de [requirements.txt](requirements.txt): `requests`, `beautifulsoup4`, `rich`, `pyfiglet`

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
python main.py
```

Al iniciar, el programa pregunta los nombres de los jugadores (por defecto, Kevin y Allan), genera el primer partido y muestra este menú:

| Opción | Acción |
|---|---|
| 1 | Generar nuevo partido con los mismos jugadores |
| 2 | Volver a sortear el equipo de un jugador |
| 3 | Cambiar jugadores |
| 4 | Filtros de equipos (ligas y estrellas) |
| 5 | Activar o desactivar el Modo Elite |
| 6 | Activar o desactivar el sorteo por nivel de estrellas |
| 7 | Cambiar la diferencia máxima de rating |
| 8 | Cambiar cuántos partidos recientes se recuerdan (0 = desactivado) |
| 0 | Salir |

### Escala de estrellas

| Rating | Estrellas |
|---|---|
| 82 o más | 5★ |
| 78 – 81 | 4.5★ |
| 74 – 77 | 4★ |
| 70 – 73 | 3.5★ |
| 66 – 69 | 3★ |
| Menos de 66 | 2.5★ |

## Datos de equipos

Los equipos están en [all_random.json](all_random.json) con el formato `{"nombre": rating}`:

```json
{
    "Premier League Arsenal": 84,
    "La Liga Real Madrid": 85,
    "Argentina": 85
}
```

- Los clubes llevan delante el nombre de su liga (`Premier League`, `La Liga`, `Serie A`, `Bundesliga`, `Ligue 1`, `Liga Argentina`, `MLS`).
- Las selecciones se escriben sin prefijo.

Puedes editar el archivo a mano para agregar, quitar o ajustar equipos.

## Actualizar ratings

### Clubes y selecciones desde SoFIFA

[importar_sofifa.py](importar_sofifa.py) lee páginas de SoFIFA guardadas desde el navegador:

1. Abre en el navegador las listas de equipos de SoFIFA de [urls.json](urls.json) (por ejemplo `https://sofifa.com/teams?lg=13` para la Premier League) y guarda cada página con **Cmd+S** ("Página web, solo HTML") en la carpeta [sofifa_html/](sofifa_html). Las páginas de selecciones deben llevar `selecciones` en el nombre del archivo.

   > Usa las páginas `/teams?lg=…`, no las de la liga (`/league/13`): esas muestran la clasificación y no traen ratings. El importador avisa si guardaste una de esas.
2. Ejecuta:

```bash
python importar_sofifa.py                         # vista previa, no cambia nada
python importar_sofifa.py --aplicar               # guarda los cambios (crea all_random.json.bak)
python importar_sofifa.py --agregar-selecciones   # agrega también selecciones nuevas
python importar_sofifa.py --eliminar-ausentes     # quita clubes que ya no están en su liga
```

### Selecciones según el ranking FIFA

[actualizar_selecciones.py](actualizar_selecciones.py) descarga el ranking FIFA oficial y asigna el rating por tramos: puestos 1–5 → 85, 6–10 → 84, y así sucesivamente, con un mínimo de 70.

```bash
python actualizar_selecciones.py            # vista previa
python actualizar_selecciones.py --aplicar  # guarda los cambios (crea all_random.json.bak)
```

> `importar_sofifa.py` también actualiza las selecciones, con su rating de FC 26. Usa solo uno de los dos scripts para las selecciones: cada uno sobrescribe los cambios del otro.

> Si una selección no coincide con el nombre de la FIFA, agrega el alias en `ALIAS_FIFA`.

## Pruebas

```bash
python -m unittest discover -s tests
```

## Crear el ejecutable

```bash
pip install pyinstaller
pyinstaller main.spec
```

El ejecutable queda en `dist/main`. Si junto al ejecutable hay un archivo `all_random.json`, se usa ese; así puedes actualizar los equipos sin volver a compilar. Si no existe, se usa la copia incluida al compilar.

## Estructura del proyecto

| Archivo | Descripción |
|---|---|
| [main.py](main.py) | Programa principal (menú y sorteo de partidos) |
| [all_random.json](all_random.json) | Equipos y ratings |
| [importar_sofifa.py](importar_sofifa.py) | Importa ratings desde páginas de SoFIFA guardadas |
| [actualizar_selecciones.py](actualizar_selecciones.py) | Actualiza las selecciones con el ranking FIFA |
| [main.spec](main.spec) | Configuración de PyInstaller |
| [tests/](tests) | Pruebas unitarias |
