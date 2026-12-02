#!/usr/bin/env python3
"""
Actualiza all_random.json con los ratings de páginas de equipos de SoFIFA guardadas desde el navegador.

1. Abre en el navegador las listas de equipos de SoFIFA (versión FC 26), por ejemplo
   https://sofifa.com/teams?lg=13 (ver urls.json), y guarda cada página con Cmd+S
   ("Página web, solo HTML") dentro de la carpeta sofifa_html/.
   Las páginas de clasificación (https://sofifa.com/league/13) no traen ratings.
   Guarda las páginas de selecciones con "selecciones" en el nombre del archivo.
2. Ejecuta:
    python importar_sofifa.py            # vista previa, no cambia nada
    python importar_sofifa.py --aplicar  # guarda los cambios (crea una copia .bak antes)
"""
import argparse
import json
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table

from actualizar_selecciones import ALIAS_FIFA
from main import es_seleccion, ruta_datos, separar_liga

CARPETA_HTML = Path(__file__).resolve().parent / "sofifa_html"

# ID de liga en SoFIFA -> prefijo usado en el archivo de equipos (los mismos IDs que urls.json).
LIGAS_SOFIFA = {
    13: "Premier League",
    53: "La Liga",
    31: "Serie A",
    19: "Bundesliga",
    16: "Ligue 1",
    353: "Liga Argentina",
    39: "MLS",
}

# Nombre en SoFIFA -> nombre usado en el archivo de equipos.
ALIAS_SELECCIONES = {
    **ALIAS_FIFA,
    "Czech Republic": "Czechia",
    "Korea DPR": "North Korea",
    "Ireland": "Republic of Ireland",
}

PATRON_SELECCION = re.compile(r"international|national|selecci", re.I)

console = Console()


@dataclass
class EquipoSofifa:
    nombre: str
    liga: str  # prefijo de liga o "Selección"
    ovr: int
    att: Optional[int] = None
    mid: Optional[int] = None
    defensa: Optional[int] = None

    @property
    def clave(self) -> str:
        if self.liga == "Selección":
            return ALIAS_SELECCIONES.get(self.nombre, self.nombre)
        return f"{self.liga} {self.nombre}"


def _entero(celda) -> Optional[int]:
    if celda is None:
        return None
    coincidencia = re.search(r"\d+", celda.get_text(" ", strip=True))
    return int(coincidencia.group()) if coincidencia else None


def _url_de_origen(html: str) -> str:
    """URL desde la que el navegador guardó la página, o '' si no se encuentra."""
    origen = re.search(
        r'(?:saved from url=\(\d+\)|rel="canonical"[^>]*href=|property="og:url"[^>]*content=)"?([^"\s>]+)',
        html,
    )
    return origen.group(1) if origen else ""


def _es_pagina_de_selecciones(html: str, archivo: Path) -> bool:
    """Detecta páginas de selecciones por su URL de origen o por el nombre del archivo."""
    if re.search(r"selecci|nacional|national", archivo.name, re.I):
        return True
    return "type=national" in _url_de_origen(html)


def _aviso_sin_equipos(html: str, archivo: Path) -> str:
    """Explica por qué una página no tiene equipos; la causa típica es guardar la clasificación de la liga."""
    clasificacion = re.search(r"/league/(\d+)", _url_de_origen(html))
    if clasificacion:
        return (f"{archivo.name}: es la clasificación de la liga y no trae ratings; "
                f"guarda https://sofifa.com/teams?lg={clasificacion.group(1)} en su lugar")
    return f"{archivo.name}: no se encontró ninguna tabla de equipos"


def _liga_de_fila(fila) -> Tuple[Optional[int], str]:
    for enlace in fila.find_all("a", href=True):
        coincidencia = re.search(r"(?:[?&]lg(?:%5B%5D|\[\])?=|/league/)(\d+)", enlace["href"])
        if coincidencia:
            return int(coincidencia.group(1)), enlace.get_text(" ", strip=True)
    return None, ""


def leer_html(html: str, archivo: Path = Path("pagina.html")) -> Tuple[List[EquipoSofifa], List[str]]:
    """
    Extrae los equipos de una página de SoFIFA.

    Returns:
        (equipos reconocidos, avisos de filas que no se pudieron clasificar)
    """
    soup = BeautifulSoup(html, "html.parser")
    pagina_selecciones = _es_pagina_de_selecciones(html, archivo)
    equipos, avisos = [], []

    for fila in soup.find_all("tr"):
        enlace_equipo = fila.find("a", href=re.compile(r"/team/\d+"))
        ovr = _entero(fila.find("td", attrs={"data-col": "oa"}))
        if not enlace_equipo or ovr is None:
            continue
        nombre = enlace_equipo.get_text(" ", strip=True)
        id_liga, nombre_liga = _liga_de_fila(fila)

        if id_liga in LIGAS_SOFIFA:
            liga = LIGAS_SOFIFA[id_liga]
        elif pagina_selecciones or PATRON_SELECCION.search(nombre_liga):
            liga = "Selección"
        elif id_liga is None:
            avisos.append(f"{archivo.name}: '{nombre}' no tiene liga (si es una selección, pon 'selecciones' en el nombre del archivo)")
            continue
        else:
            continue  # liga que el programa no usa

        equipos.append(EquipoSofifa(
            nombre=nombre,
            liga=liga,
            ovr=ovr,
            att=_entero(fila.find("td", attrs={"data-col": "at"})),
            mid=_entero(fila.find("td", attrs={"data-col": "md"})),
            defensa=_entero(fila.find("td", attrs={"data-col": "df"})),
        ))
    return equipos, avisos


def leer_archivos(rutas: Iterable[Path]) -> Tuple[Dict[str, EquipoSofifa], List[str]]:
    equipos, avisos = {}, []
    for ruta in rutas:
        html = ruta.read_text(encoding="utf-8", errors="replace")
        encontrados, avisos_archivo = leer_html(html, ruta)
        avisos += avisos_archivo
        if not encontrados and not avisos_archivo:
            avisos.append(_aviso_sin_equipos(html, ruta))
        for equipo in encontrados:
            equipos[equipo.clave] = equipo
    return equipos, avisos


def _normalizar(texto: str) -> str:
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", sin_acentos.lower())


@dataclass
class Cambios:
    actualizados: Dict[str, Tuple[int, int]]
    nuevos: Dict[str, int]
    ausentes: List[str]
    renombrados: Dict[str, str]


def calcular_cambios(
    actuales: Dict[str, int],
    sofifa: Dict[str, EquipoSofifa],
    agregar_selecciones: bool = False,
) -> Cambios:
    """
    Compara el archivo de equipos con los datos de SoFIFA.

    - Los equipos existentes se emparejan por nombre exacto o, si no, ignorando acentos y signos.
    - Los clubes nuevos de las ligas importadas se agregan; las selecciones nuevas solo con agregar_selecciones.
    - 'ausentes' son equipos de las ligas importadas que no aparecen en SoFIFA (no se borran solos).
    """
    por_normalizado = {_normalizar(clave): clave for clave in actuales}
    actualizados, nuevos, renombrados = {}, {}, {}
    emparejados = set()

    for clave, equipo in sofifa.items():
        existente = clave if clave in actuales else por_normalizado.get(_normalizar(clave))
        if existente:
            emparejados.add(existente)
            if existente != clave:
                renombrados[existente] = clave
            if actuales[existente] != equipo.ovr:
                actualizados[existente] = (actuales[existente], equipo.ovr)
        elif equipo.liga != "Selección" or agregar_selecciones:
            nuevos[clave] = equipo.ovr

    ligas_importadas = {equipo.liga for equipo in sofifa.values()}
    ausentes = [
        clave for clave in actuales
        if clave not in emparejados and separar_liga(clave)[0] in ligas_importadas
    ]
    return Cambios(actualizados, nuevos, ausentes, renombrados)


def aplicar_cambios(actuales: Dict[str, int], cambios: Cambios, eliminar_ausentes: bool) -> Dict[str, int]:
    resultado = dict(actuales)
    for clave, (_, nuevo) in cambios.actualizados.items():
        resultado[clave] = nuevo
    resultado.update(cambios.nuevos)
    if eliminar_ausentes:
        for clave in cambios.ausentes:
            if not es_seleccion(clave):
                resultado.pop(clave, None)
    return resultado


def _mostrar(cambios: Cambios, sofifa: Dict[str, EquipoSofifa], eliminar_ausentes: bool) -> None:
    if cambios.actualizados:
        tabla = Table(title="Ratings que cambian")
        for columna, alineacion in (("Equipo", "left"), ("Actual", "right"), ("FC 26", "right"),
                                    ("ATT/MED/DEF", "center")):
            tabla.add_column(columna, justify=alineacion)
        for clave, (actual, nuevo) in sorted(cambios.actualizados.items()):
            equipo = sofifa[cambios.renombrados.get(clave, clave)]
            color = "green" if nuevo > actual else "red"
            detalle = "/".join(str(v) if v is not None else "-" for v in (equipo.att, equipo.mid, equipo.defensa))
            tabla.add_row(clave, str(actual), f"[{color}]{nuevo}[/{color}]", detalle)
        console.print(tabla)

    if cambios.nuevos:
        console.print(f"\n[bold green]Equipos nuevos ({len(cambios.nuevos)}):[/bold green]")
        for clave, rating in sorted(cambios.nuevos.items()):
            console.print(f"  + {clave} ({rating})")

    if cambios.ausentes:
        accion = "se eliminarán los clubes" if eliminar_ausentes else "se conservan; usa --eliminar-ausentes para quitar los clubes"
        console.print(f"\n[yellow]En tu archivo pero no en las páginas guardadas ({len(cambios.ausentes)}, {accion}):[/yellow]")
        console.print("  " + ", ".join(sorted(cambios.ausentes)))

    if cambios.renombrados:
        console.print("\n[dim]Emparejados ignorando acentos/signos (se conserva tu nombre):[/dim]")
        for actual, sofifa_nombre in sorted(cambios.renombrados.items()):
            console.print(f"[dim]  {actual} ≈ {sofifa_nombre}[/dim]")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("html", nargs="*", type=Path, help=f"archivos HTML (por defecto todos los de {CARPETA_HTML.name}/)")
    parser.add_argument("--aplicar", action="store_true", help="guardar los cambios en el archivo de equipos")
    parser.add_argument("--agregar-selecciones", action="store_true", help="agregar también selecciones que no están en tu archivo")
    parser.add_argument("--eliminar-ausentes", action="store_true", help="quitar clubes que ya no aparecen en sus ligas")
    parser.add_argument("--archivo", type=Path, default=ruta_datos(), help="archivo JSON de equipos")
    args = parser.parse_args()

    rutas = args.html or sorted(CARPETA_HTML.glob("*.htm*"))
    if not rutas:
        console.print(f"[bold red]No hay páginas HTML. Guárdalas en {CARPETA_HTML}/ o pásalas como argumento.[/bold red]")
        raise SystemExit(1)

    sofifa, avisos = leer_archivos(rutas)
    for aviso in avisos:
        console.print(f"[yellow]⚠ {aviso}[/yellow]")
    if not sofifa:
        console.print("[bold red]No se reconoció ningún equipo en las páginas.[/bold red]")
        raise SystemExit(1)

    clubes = sum(1 for e in sofifa.values() if e.liga != "Selección")
    console.print(f"Leídas {len(rutas)} páginas: {clubes} clubes y {len(sofifa) - clubes} selecciones\n")

    with open(args.archivo, encoding="utf-8") as f:
        actuales = json.load(f)
    cambios = calcular_cambios(actuales, sofifa, args.agregar_selecciones)
    _mostrar(cambios, sofifa, args.eliminar_ausentes)

    hay_cambios = cambios.actualizados or cambios.nuevos or (args.eliminar_ausentes and cambios.ausentes)
    if not hay_cambios:
        console.print("\n[green]Tu archivo ya está al día.[/green]")
    elif args.aplicar:
        copia = args.archivo.with_suffix(args.archivo.suffix + ".bak")
        shutil.copy2(args.archivo, copia)
        with open(args.archivo, "w", encoding="utf-8") as f:
            json.dump(aplicar_cambios(actuales, cambios, args.eliminar_ausentes), f, ensure_ascii=False, indent=4)
        console.print(f"\n[bold green]Guardado en {args.archivo} (copia anterior en {copia.name})[/bold green]")
    else:
        console.print("\n[dim]Vista previa: ejecuta con --aplicar para guardar los cambios.[/dim]")


if __name__ == "__main__":
    main()
