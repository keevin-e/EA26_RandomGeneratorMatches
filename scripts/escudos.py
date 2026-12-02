#!/usr/bin/env python3
"""
Escudos y colores de los equipos a partir de las páginas de SoFIFA guardadas en sofifa_html/.

- web/colores.json   {"equipo": ["#color principal", "#color secundario"]}, sacados de cada escudo.
                     Se versiona y se publica: la web pinta con ellos el escudo genérico de iniciales.
- web/escudos/       los escudos en PNG (160 px) y su índice. Solo para uso personal en tu
                     computadora: git los ignora y no se publican en el artefacto ni en Pages.

Las imágenes salen de la carpeta *_files que el navegador crea al guardar cada página con
"Página web, completa" (Cmd+S). El script no descarga nada de SoFIFA: su CDN bloquea las
descargas directas.

Uso:
    python scripts/escudos.py             # vista previa: qué equipos tienen escudo guardado
    python scripts/escudos.py --aplicar   # redimensiona los escudos y calcula los colores
    python scripts/escudos.py --manual mapa.json --aplicar
        # además asigna imágenes a mano: mapa.json = {"ruta/a/imagen.png": "Premier League Arsenal"}

Los escudos y colores nuevos se suman a los que ya existen; no se borra ninguno.
"""
import argparse
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote

from bs4 import BeautifulSoup
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from importar_sofifa import ALIAS_SELECCIONES, LIGAS_SOFIFA, _liga_de_fila  # noqa: E402
from main import separar_liga  # noqa: E402

CARPETA_HTML = RAIZ / "sofifa_html"
CARPETA_ESCUDOS = RAIZ / "web" / "escudos"
COLORES = RAIZ / "web" / "colores.json"
TAMANO = 120  # lado del lienzo cuadrado de cada escudo, en px
SIMILITUD_MINIMA = 0.85

# Palabra en el nombre del archivo guardado -> liga en all_random.json.
LIGA_POR_ARCHIVO = (
    ("selecciones", "Selección"), ("premier", "Premier League"), ("laliga", "La Liga"),
    ("spain", "La Liga"), ("serie", "Serie A"), ("italy", "Serie A"), ("bundesliga", "Bundesliga"),
    ("ligue", "Ligue 1"), ("argentina", "Liga Argentina"), ("major league", "MLS"),
)
# Sufijos y prefijos de club que SoFIFA agrega y all_random.json no (o al revés).
RUIDO = re.compile(r"\b(fc|cf|afc|ac|as|sc|ssc|ss|us|ca|cd|rc|rcd|ud|sd|ogc|club|de|del|futbol|football)\b")
# Emparejamientos que el parecido de nombres no resuelve: nombre en all_random -> nombre en SoFIFA.
ALIAS_CLUBES: Dict[str, str] = {}


def normalizar(texto: str, quitar_ruido: bool = True) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    if quitar_ruido:
        texto = RUIDO.sub(" ", texto)
    return re.sub(r"[^a-z0-9]", "", texto)


def liga_de_archivo(archivo: Path) -> Optional[str]:
    nombre = archivo.stem.lower()
    for palabra, liga in LIGA_POR_ARCHIVO:
        if palabra in nombre:
            return liga
    return None


def escudos_en_pagina(archivo: Path, liga_archivo: Optional[str] = None) -> Dict[str, Dict[str, Path]]:
    """
    {liga: {nombre en SoFIFA: imagen local}} de cada escudo guardado junto a la página.

    La liga sale de la fila del equipo (las listas de clubes mezclan ligas) o, si la fila no la
    indica, del nombre del archivo. Los equipos de ligas que el programa no usa se ignoran.
    """
    soup = BeautifulSoup(archivo.read_text(encoding="utf-8", errors="replace"), "html.parser")
    encontrados: Dict[str, Dict[str, Path]] = {}
    for imagen in soup.find_all("img", attrs={"data-type": "team"}):
        src = imagen.get("src") or ""
        enlace = imagen.find_next("a", href=re.compile(r"/team/\d+"))
        if not enlace or not src or src.startswith(("http", "data:")):
            continue
        fila = imagen.find_parent("tr")
        id_liga = _liga_de_fila(fila)[0] if fila else None
        liga = LIGAS_SOFIFA.get(id_liga) or liga_archivo
        local = (archivo.parent / unquote(src)).resolve()
        if liga and local.is_file() and local.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg"):
            encontrados.setdefault(liga, {}).setdefault(enlace.get_text(" ", strip=True), local)
    return encontrados


def ajustar(origen: Path, destino: Path) -> None:
    """Recorta el margen vacío y centra el escudo en un lienzo cuadrado transparente de TAMANO px."""
    imagen = Image.open(origen).convert("RGBA")
    caja = imagen.getbbox()
    if caja:
        imagen = imagen.crop(caja)
    escala = min(TAMANO / max(imagen.size), 2.0)  # agrandar más del doble solo emborrona
    imagen = imagen.resize((max(1, round(imagen.width * escala)), max(1, round(imagen.height * escala))), Image.Resampling.LANCZOS)
    lienzo = Image.new("RGBA", (TAMANO, TAMANO), (0, 0, 0, 0))
    lienzo.paste(imagen, ((TAMANO - imagen.width) // 2, (TAMANO - imagen.height) // 2), imagen)
    lienzo.save(destino, optimize=True)


def emparejar(equipos: List[str], escudos: Dict[str, Path]) -> Tuple[Dict[str, Tuple[str, Path, float]], List[str]]:
    """Asigna a cada equipo el escudo de nombre más parecido. Devuelve ({equipo: (nombre SoFIFA, imagen, similitud)}, sin escudo)."""
    por_nombre = {normalizar(n): n for n in escudos}
    asignados, sin_escudo = {}, []
    for clave in equipos:
        liga, nombre = separar_liga(clave)
        candidatos = [ALIAS_CLUBES.get(clave), nombre] + [
            sofifa for sofifa, propio in ALIAS_SELECCIONES.items() if propio == nombre]
        exacto = next((c for c in candidatos if c and c in escudos), None)
        if exacto:
            asignados[clave] = (exacto, escudos[exacto], 1.0)
            continue
        objetivo = normalizar(nombre)
        mejor, puntaje = None, 0.0
        for norm, original in por_nombre.items():
            p = difflib.SequenceMatcher(None, objetivo, norm).ratio()
            if objetivo and norm and (objetivo in norm or norm in objetivo):
                p = max(p, 0.9)
            if p > puntaje:
                mejor, puntaje = original, p
        if mejor and puntaje >= SIMILITUD_MINIMA:
            asignados[clave] = (mejor, escudos[mejor], puntaje)
        else:
            sin_escudo.append(clave)
    return asignados, sin_escudo


def a_hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb[:3])


def colores_de(imagen: Image.Image) -> List[str]:
    """Los dos colores que más ocupan el escudo, ignorando lo transparente y tonos casi iguales."""
    rgba = imagen.convert("RGBA")
    rgba.thumbnail((64, 64))
    pixeles = [p[:3] for p in rgba.getdata() if p[3] > 200]
    if not pixeles:
        return []
    muestra = Image.new("RGB", (len(pixeles), 1))
    muestra.putdata(pixeles)
    paleta = muestra.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    rgb_paleta = paleta.getpalette()[:24]
    conteos = sorted(paleta.getcolors(), reverse=True)
    elegidos = []
    for _, indice in conteos:
        color = tuple(rgb_paleta[indice * 3:indice * 3 + 3])
        if all(sum((a - b) ** 2 for a, b in zip(color, otro)) > 90 ** 2 for otro in elegidos):
            elegidos.append(color)
        if len(elegidos) == 2:
            break
    return [a_hex(c) for c in elegidos]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--aplicar", action="store_true", help="redimensiona los escudos y calcula los colores")
    parser.add_argument("--manual", type=Path,
                        help='JSON {"ruta de imagen": "equipo"} para escudos sin página que los identifique')
    parser.add_argument("paginas", nargs="*", type=Path,
                        help="páginas .html guardadas fuera de sofifa_html/ (por defecto, solo las de esa carpeta)")
    args = parser.parse_args()

    equipos = json.loads((RAIZ / "all_random.json").read_text(encoding="utf-8"))
    por_liga: Dict[str, Dict[str, Path]] = {}
    for archivo in sorted(CARPETA_HTML.glob("*.html")) + args.paginas:
        for liga, escudos in escudos_en_pagina(archivo, liga_de_archivo(archivo)).items():
            por_liga.setdefault(liga, {}).update(escudos)

    asignados, sin_escudo = {}, []
    for liga, escudos in por_liga.items():
        de_la_liga = [e for e in equipos if separar_liga(e)[0] == liga]
        a, s = emparejar(de_la_liga, escudos)
        asignados.update(a)
        sin_escudo += s
    sin_escudo += [e for e in equipos if separar_liga(e)[0] not in por_liga]

    if args.manual:
        base = args.manual.resolve().parent
        for ruta, clave in json.loads(args.manual.read_text(encoding="utf-8")).items():
            imagen = (base / ruta).resolve()
            if clave not in equipos:
                print(f"  manual: {clave} no está en all_random.json")
            elif not imagen.is_file():
                print(f"  manual: no existe {imagen}")
            else:
                asignados[clave] = ("manual", imagen, 1.0)
                if clave in sin_escudo:
                    sin_escudo.remove(clave)

    dudosos = {k: v for k, v in asignados.items() if v[2] < 0.9}
    print(f"{len(asignados)} de {len(equipos)} equipos con escudo")
    for clave, (sofifa, _, p) in sorted(dudosos.items()):
        print(f"  revisar  {clave}  ->  {sofifa}  ({p:.2f})")
    for clave in sorted(sin_escudo):
        print(f"  sin escudo  {clave}")
    if not asignados:
        print("\nNo hay escudos nuevos. Guarda las páginas de SoFIFA con \"Página web, completa\" "
              "en sofifa_html/ para que el navegador guarde también las imágenes.")
        return 1
    if not args.aplicar:
        print("\nVista previa: usa --aplicar para redimensionar los escudos y calcular los colores")
        return 0

    CARPETA_ESCUDOS.mkdir(parents=True, exist_ok=True)
    leer = lambda ruta: json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}  # noqa: E731
    indice, colores = leer(CARPETA_ESCUDOS / "indice.json"), leer(COLORES)
    nuevos = 0
    for clave, (_, origen, _) in sorted(asignados.items()):
        archivo = f"{normalizar(clave, quitar_ruido=False)}.png"
        try:
            ajustar(origen, CARPETA_ESCUDOS / archivo)
            colores[clave] = colores_de(Image.open(CARPETA_ESCUDOS / archivo))
            indice[clave] = archivo
            nuevos += 1
        except OSError as e:
            print(f"  error  {clave}: {e}")

    (CARPETA_ESCUDOS / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    COLORES.write_text(json.dumps(colores, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{nuevos} escudos procesados; {len(indice)} en total en {CARPETA_ESCUDOS.relative_to(RAIZ)} "
          f"y colores en {COLORES.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
