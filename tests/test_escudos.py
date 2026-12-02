import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PIL import Image

from escudos import TAMANO, ajustar, colores_de, emparejar, escudos_en_pagina

PAGINA = """
<table><tr><td>
  <img class="team" data-type="team" data-src="https://cdn.sofifa.net/meta/team/19/60.png"
       src="./Premier%20League_files/60.png">
  <a href="https://sofifa.com/team/1/arsenal-fc/">Arsenal FC</a>
</td></tr><tr><td>
  <img class="team" data-type="team" src="https://cdn.sofifa.net/meta/team/8/60.png">
  <a href="https://sofifa.com/team/9/liverpool/">Liverpool</a>
</td></tr></table>
"""


class TestEscudos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _escudo(self, ruta, tamano=(60, 80)):
        # Mitad roja y mitad blanca sobre fondo transparente, con margen vacío alrededor.
        imagen = Image.new("RGBA", (tamano[0] + 20, tamano[1] + 20), (0, 0, 0, 0))
        for x in range(10, 10 + tamano[0]):
            for y in range(10, 10 + tamano[1]):
                imagen.putpixel((x, y), (220, 20, 30, 255) if x < 10 + tamano[0] * 0.6 else (255, 255, 255, 255))
        ruta.parent.mkdir(parents=True, exist_ok=True)
        imagen.save(ruta)

    def test_solo_usa_imagenes_guardadas_junto_a_la_pagina(self):
        self._escudo(self.dir / "Premier League_files" / "60.png")
        pagina = self.dir / "Premier League.html"
        pagina.write_text(PAGINA, encoding="utf-8")
        encontrados = escudos_en_pagina(pagina, "Premier League")["Premier League"]
        self.assertEqual(list(encontrados), ["Arsenal FC"])
        self.assertTrue(encontrados["Arsenal FC"].is_file())

    def test_la_liga_de_la_fila_manda_sobre_la_del_archivo(self):
        self._escudo(self.dir / "Premier League_files" / "60.png")
        pagina = self.dir / "clubes.html"
        pagina.write_text(PAGINA.replace(
            '<a href="https://sofifa.com/team/1/arsenal-fc/">Arsenal FC</a>',
            '<a href="https://sofifa.com/team/1/arsenal-fc/">Arsenal FC</a> <a href="/teams?lg=13">Premier League</a>'),
            encoding="utf-8")
        self.assertEqual(list(escudos_en_pagina(pagina)), ["Premier League"])

    def test_ajusta_a_un_lienzo_cuadrado_y_saca_los_colores(self):
        origen, destino = self.dir / "a.png", self.dir / "b.png"
        self._escudo(origen)
        ajustar(origen, destino)
        resultado = Image.open(destino)
        self.assertEqual(resultado.size, (TAMANO, TAMANO))
        self.assertEqual(resultado.getbbox()[2] - resultado.getbbox()[0], 90)  # 60x80 x1.5: el lado mayor llega a 120
        self.assertEqual(resultado.getpixel((0, 0))[3], 0)
        colores = colores_de(resultado)
        self.assertEqual(len(colores), 2)
        rojo = colores[0]
        self.assertGreater(int(rojo[1:3], 16), 180)
        self.assertLess(int(rojo[3:5], 16), 80)

    def test_empareja_nombres_parecidos_y_descarta_los_lejanos(self):
        escudos = {"Arsenal FC": Path("a"), "Manchester City": Path("b"), "Werder Bremen": Path("c")}
        asignados, sin_escudo = emparejar(
            ["Premier League Arsenal", "Premier League Leicester City", "Bundesliga SV Werder Bremen"], escudos)
        self.assertEqual(asignados["Premier League Arsenal"][0], "Arsenal FC")
        self.assertEqual(asignados["Bundesliga SV Werder Bremen"][0], "Werder Bremen")
        self.assertEqual(sin_escudo, ["Premier League Leicester City"])


if __name__ == "__main__":
    unittest.main()
