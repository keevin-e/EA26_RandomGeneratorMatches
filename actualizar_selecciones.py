#!/usr/bin/env python3
"""
Actualiza el rating de las selecciones de all_random.json usando el ranking FIFA oficial.

Uso:
    python actualizar_selecciones.py            # muestra los cambios sin guardar
    python actualizar_selecciones.py --aplicar  # guarda los cambios en el JSON (crea una copia .bak antes)

Ojo: importar_sofifa.py también actualiza las selecciones (con el rating de FC 26).
Usa solo uno de los dos para las selecciones, porque cada uno sobrescribe al otro.
"""
import argparse
import json
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

import requests
from rich.console import Console
from rich.table import Table

from main import ruta_datos, es_seleccion

URL_RANKING_FIFA = "https://api.fifa.com/api/v3/rankings/?gender=1&count=300&language=en"
RATING_MAXIMO = 85
RATING_MINIMO = 70
PUESTOS_POR_PUNTO = 5

# Nombre en la API de la FIFA -> nombre usado en el archivo de equipos.
ALIAS_FIFA = {
    "USA": "United States",
    "IR Iran": "Iran",
    "Korea Republic": "South Korea",
    "Cabo Verde": "Cape Verde",
    "Congo DR": "DR Congo",
    "Côte d'Ivoire": "Ivory Coast",
    "Türkiye": "Turkey",
}

console = Console()


def rating_por_ranking(puesto: int) -> int:
    """Puestos 1-5 -> 85, 6-10 -> 84, ... con un mínimo de 70."""
    return max(RATING_MINIMO, RATING_MAXIMO - (puesto - 1) // PUESTOS_POR_PUNTO)


def descargar_ranking() -> Tuple[Dict[str, int], str]:
    """Devuelve ({selección: puesto}, fecha de publicación) desde la API de la FIFA."""
    respuesta = requests.get(URL_RANKING_FIFA, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    respuesta.raise_for_status()
    resultados = respuesta.json()["Results"]
    ranking = {}
    for fila in resultados:
        nombre = fila["TeamName"][0]["Description"]
        ranking[ALIAS_FIFA.get(nombre, nombre)] = fila["Rank"]
    fecha = resultados[0]["PubDate"][:10] if resultados else "desconocida"
    return ranking, fecha


def calcular_cambios(
    equipos: Dict[str, int], ranking: Dict[str, int]
) -> Tuple[Dict[str, Tuple[int, int, int]], List[str]]:
    """
    Compara los ratings actuales de las selecciones con los del ranking.

    Returns:
        ({selección: (rating_actual, rating_nuevo, puesto)}, [selecciones sin ranking])
    """
    cambios = {}
    sin_ranking = []
    for nombre, rating in equipos.items():
        if not es_seleccion(nombre):
            continue
        if nombre not in ranking:
            sin_ranking.append(nombre)
            continue
        nuevo = rating_por_ranking(ranking[nombre])
        if nuevo != rating:
            cambios[nombre] = (rating, nuevo, ranking[nombre])
    return cambios, sin_ranking


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--aplicar", action="store_true", help="guardar los cambios en el archivo")
    parser.add_argument("--archivo", type=Path, default=ruta_datos(), help="archivo JSON de equipos")
    args = parser.parse_args()

    with open(args.archivo, encoding="utf-8") as f:
        equipos = json.load(f)

    try:
        ranking, fecha = descargar_ranking()
    except (requests.RequestException, KeyError, ValueError) as e:
        console.print(f"[bold red]No se pudo obtener el ranking FIFA: {e}[/bold red]")
        raise SystemExit(1)

    cambios, sin_ranking = calcular_cambios(equipos, ranking)
    console.print(f"Ranking FIFA publicado el [bold]{fecha}[/bold] ({len(ranking)} selecciones)")

    if cambios:
        tabla = Table(title="Cambios de rating")
        tabla.add_column("Selección")
        tabla.add_column("Puesto FIFA", justify="right")
        tabla.add_column("Actual", justify="right")
        tabla.add_column("Nuevo", justify="right")
        for nombre, (actual, nuevo, puesto) in sorted(cambios.items(), key=lambda x: x[1][2]):
            color = "green" if nuevo > actual else "red"
            tabla.add_row(nombre, str(puesto), str(actual), f"[{color}]{nuevo}[/{color}]")
        console.print(tabla)
    else:
        console.print("[green]Todas las selecciones ya están al día.[/green]")

    if sin_ranking:
        console.print(f"[yellow]Sin coincidencia en el ranking (revisa ALIAS_FIFA): {', '.join(sin_ranking)}[/yellow]")

    if not cambios:
        return
    if args.aplicar:
        for nombre, (_, nuevo, _) in cambios.items():
            equipos[nombre] = nuevo
        copia = args.archivo.with_suffix(args.archivo.suffix + ".bak")
        shutil.copy2(args.archivo, copia)
        with open(args.archivo, "w", encoding="utf-8") as f:
            json.dump(equipos, f, ensure_ascii=False, indent=4)
        console.print(f"[bold green]{len(cambios)} selecciones actualizadas en {args.archivo} "
                      f"(copia anterior en {copia.name})[/bold green]")
    else:
        console.print("[dim]Vista previa: ejecuta con --aplicar para guardar los cambios.[/dim]")


if __name__ == "__main__":
    main()
