#!/usr/bin/env python3
"""Copia all_random.json a web/equipos.json, validando el formato {"nombre": rating}."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "all_random.json"
DESTINO = RAIZ / "web" / "equipos.json"


def validar(equipos) -> list:
    errores = []
    if not isinstance(equipos, dict) or not equipos:
        return ["all_random.json debe ser un objeto {\"nombre\": rating} con al menos un equipo"]
    for nombre, rating in equipos.items():
        if not isinstance(nombre, str) or not nombre.strip():
            errores.append(f"Nombre vacío o inválido: {nombre!r}")
        if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 99:
            errores.append(f"Rating inválido para {nombre}: {rating!r}")
    return errores


def main() -> int:
    equipos = json.loads(ORIGEN.read_text(encoding="utf-8"))
    errores = validar(equipos)
    if errores:
        print("\n".join(errores), file=sys.stderr)
        return 1
    ordenados = dict(sorted(equipos.items()))
    DESTINO.write_text(json.dumps(ordenados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(ordenados)} equipos copiados a {DESTINO.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
