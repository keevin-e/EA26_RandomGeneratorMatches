import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PIL import Image

from escudos import TAMANO, ajustar, buscar_escudos, colores_de, nombre_archivo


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

    def test_solo_toma_imagenes_con_nombre_de_equipo(self):
        for nombre in ("Premier League Arsenal.png", "Spain.png", "Galatasaray.png", "notas.txt"):
            (self.dir / nombre).write_bytes(b"")
        self._escudo(self.dir / "otros" / "Premier League Chelsea.png")
        equipos = {"Premier League Arsenal": 84, "Spain": 86, "Premier League Chelsea": 82}
        self.assertEqual(set(buscar_escudos(self.dir, equipos)), {"Premier League Arsenal", "Spain"})

    def test_nombre_de_archivo_seguro(self):
        self.assertEqual(nombre_archivo("Bundesliga Borussia Mönchengladbach"), "bundesligaborussiamonchengladbach.png")
        self.assertEqual(nombre_archivo("Premier League Brighton & Hove Albion"), "premierleaguebrightonhovealbion.png")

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


if __name__ == "__main__":
    unittest.main()
