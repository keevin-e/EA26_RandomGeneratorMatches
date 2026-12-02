#!/usr/bin/env python3
"""
Prepara los escudos de la web a partir de escudos_originales/.

En escudos_originales/ va una imagen por equipo, con el mismo nombre que en all_random.json:
"Premier League Arsenal.png", "Spain.png"… (PNG, WebP o JPG). Las subcarpetas se ignoran.

Genera:
- web/escudos/      cada escudo recortado y centrado en un lienzo de 120 px, más su indice.json.
- web/colores.json  los dos colores principales de cada escudo; el escudo genérico de
                    iniciales se pinta con ellos cuando falta la imagen.

Uso:
    python scripts/escudos.py            # vista previa: qué equipos tienen escudo
    python scripts/escudos.py --aplicar  # genera web/escudos/ y web/colores.json
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Dict, List

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "escudos_originales"
CARPETA_ESCUDOS = RAIZ / "web" / "escudos"
COLORES = RAIZ / "web" / "colores.json"
TAMANO = 120  # lado del lienzo cuadrado de cada escudo, en px
EXTENSIONES = (".png", ".webp", ".jpg", ".jpeg")


def nombre_archivo(clave: str) -> str:
    """'Premier League Arsenal' -> 'premierleaguearsenal.png' (seguro para URLs)."""
    texto = unicodedata.normalize("NFKD", clave).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", texto) + ".png"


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
    elegidos = []
    for _, indice in sorted(paleta.getcolors(), reverse=True):
        color = tuple(rgb_paleta[indice * 3:indice * 3 + 3])
        if all(sum((a - b) ** 2 for a, b in zip(color, otro)) > 90 ** 2 for otro in elegidos):
            elegidos.append(color)
        if len(elegidos) == 2:
            break
    return ["#{:02x}{:02x}{:02x}".format(*c) for c in elegidos]


def buscar_escudos(origen: Path, equipos: Dict[str, int]) -> Dict[str, Path]:
    """{equipo: imagen} de las imágenes de origen cuyo nombre es un equipo de all_random.json."""
    return {f.stem: f for f in sorted(origen.iterdir())
            if f.is_file() and f.suffix.lower() in EXTENSIONES and f.stem in equipos}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--aplicar", action="store_true", help="genera web/escudos/ y web/colores.json")
    args = parser.parse_args()

    equipos = json.loads((RAIZ / "all_random.json").read_text(encoding="utf-8"))
    if not ORIGEN.is_dir():
        print(f"No existe {ORIGEN.relative_to(RAIZ)}/: crea la carpeta con un escudo por equipo")
        return 1
    escudos = buscar_escudos(ORIGEN, equipos)
    sueltos = [f.name for f in ORIGEN.iterdir()
               if f.is_file() and f.suffix.lower() in EXTENSIONES and f.stem not in equipos]

    print(f"{len(escudos)} de {len(equipos)} equipos con escudo")
    for nombre in sorted(sueltos):
        print(f"  no coincide con ningún equipo: {nombre}")
    for clave in sorted(set(equipos) - set(escudos)):
        print(f"  sin escudo  {clave}")
    if not args.aplicar:
        print("\nVista previa: usa --aplicar para generar los escudos de la web")
        return 0

    CARPETA_ESCUDOS.mkdir(parents=True, exist_ok=True)
    indice, colores = {}, {}
    for clave, origen in escudos.items():
        archivo = nombre_archivo(clave)
        try:
            ajustar(origen, CARPETA_ESCUDOS / archivo)
        except OSError as e:
            print(f"  error  {clave}: {e}")
            continue
        indice[clave] = archivo
        colores[clave] = colores_de(Image.open(CARPETA_ESCUDOS / archivo))

    def escribir(ruta: Path, datos: dict) -> None:
        ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    escribir(CARPETA_ESCUDOS / "indice.json", indice)
    escribir(COLORES, colores)
    print(f"{len(indice)} escudos en {CARPETA_ESCUDOS.relative_to(RAIZ)} y colores en {COLORES.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
