import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from importar_sofifa import aplicar_cambios, calcular_cambios, leer_archivos, leer_html


def fila(id_equipo, nombre, ovr, liga_href=None, liga="", att=80, mid=79, df=78):
    enlace_liga = f'<div class="sub"><a href="{liga_href}">{liga}</a></div>' if liga_href else ""
    return (
        f'<tr><td><a href="/team/{id_equipo}/x/"><em>{nombre}</em></a>{enlace_liga}</td>'
        f'<td data-col="oa"><em>{ovr}</em></td><td data-col="at"><em>{att}</em></td>'
        f'<td data-col="md"><em>{mid}</em></td><td data-col="df"><em>{df}</em></td></tr>'
    )


CLUBES = "<table>" + "".join([
    "<tr><th>Name</th><th>OVR</th></tr>",
    fila(1, "Arsenal", 84, "/teams?lg=13", "Premier League (1)"),
    fila(2, "Sunderland", 74, "/teams?lg=13", "Premier League (1)"),
    fila(3, "Real Madrid", 86, "/league/53/", "La Liga"),
    fila(4, "Ajax", 77, "/teams?lg=10", "Eredivisie"),
]) + "</table>"

SELECCIONES = "<table>" + "".join([
    fila(10, "Türkiye", 80),
    fila(11, "Korea Republic", 78),
    fila(12, "Mexico", 77),
    fila(13, "Gibraltar", 55),
]) + "</table>"


class TestLeerHtml(unittest.TestCase):
    def test_clubes_por_id_de_liga_e_ignora_ligas_no_usadas(self):
        equipos, avisos = leer_html(CLUBES)
        claves = {e.clave: (e.ovr, e.att, e.mid, e.defensa) for e in equipos}
        self.assertEqual(claves, {
            "Premier League Arsenal": (84, 80, 79, 78),
            "Premier League Sunderland": (74, 80, 79, 78),
            "La Liga Real Madrid": (86, 80, 79, 78),
        })
        self.assertEqual(avisos, [])

    def test_selecciones_por_nombre_de_archivo_y_alias(self):
        equipos, _ = leer_html(SELECCIONES, Path("selecciones_1.html"))
        self.assertEqual({e.clave for e in equipos}, {"Turkey", "South Korea", "Mexico", "Gibraltar"})

    def test_selecciones_por_url_de_origen_guardada(self):
        html = "<!-- saved from url=(0040)https://sofifa.com/teams?type=national -->" + SELECCIONES
        equipos, _ = leer_html(html, Path("pagina.html"))
        self.assertTrue(all(e.liga == "Selección" for e in equipos))

    def test_filas_sin_liga_en_pagina_desconocida_generan_aviso(self):
        equipos, avisos = leer_html(SELECCIONES, Path("pagina.html"))
        self.assertEqual(equipos, [])
        self.assertEqual(len(avisos), 4)


class TestLeerArchivos(unittest.TestCase):
    def test_pagina_de_clasificacion_indica_la_url_correcta(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "Premier League.html"
            ruta.write_text("<!-- saved from url=(0028)https://sofifa.com/league/13 -->"
                            "<table><tr><td>Arsenal</td><td>30</td></tr></table>", encoding="utf-8")
            equipos, avisos = leer_archivos([ruta])
        self.assertEqual(equipos, {})
        self.assertEqual(len(avisos), 1)
        self.assertIn("https://sofifa.com/teams?lg=13", avisos[0])


class TestCambios(unittest.TestCase):
    def setUp(self):
        clubes, _ = leer_html(CLUBES)
        selecciones, _ = leer_html(SELECCIONES, Path("selecciones.html"))
        self.sofifa = {e.clave: e for e in clubes + selecciones}
        self.actuales = {
            "Premier League Arsenal": 83,
            "Premier League Southampton": 74,
            "La Liga Real Madrid": 86,
            "Serie A Juventus": 80,
            "Turkey": 80,
            "South Korea": 80,
            "México": 76,
            "Haiti": 70,
        }

    def test_actualiza_agrega_y_detecta_ausentes(self):
        cambios = calcular_cambios(self.actuales, self.sofifa)
        self.assertEqual(cambios.actualizados, {
            "Premier League Arsenal": (83, 84), "South Korea": (80, 78), "México": (76, 77),
        })
        self.assertEqual(cambios.nuevos, {"Premier League Sunderland": 74})
        self.assertEqual(cambios.renombrados, {"México": "Mexico"})
        self.assertEqual(sorted(cambios.ausentes), ["Haiti", "Premier League Southampton"])

    def test_agregar_selecciones_es_opcional(self):
        cambios = calcular_cambios(self.actuales, self.sofifa, agregar_selecciones=True)
        self.assertEqual(cambios.nuevos["Gibraltar"], 55)

    def test_eliminar_ausentes_nunca_quita_selecciones(self):
        cambios = calcular_cambios(self.actuales, self.sofifa)
        conservando = aplicar_cambios(self.actuales, cambios, eliminar_ausentes=False)
        self.assertIn("Premier League Southampton", conservando)
        eliminando = aplicar_cambios(self.actuales, cambios, eliminar_ausentes=True)
        self.assertNotIn("Premier League Southampton", eliminando)
        self.assertIn("Haiti", eliminando)
        self.assertIn("Serie A Juventus", eliminando)
        self.assertEqual(eliminando["México"], 77)


if __name__ == "__main__":
    unittest.main()
