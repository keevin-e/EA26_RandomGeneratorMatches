import random
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import main
from actualizar_selecciones import calcular_cambios, rating_por_ranking
from main import GestorEquipos, calcular_estrellas, formatear_estrellas, ruta_datos, separar_liga


def crear_gestor(equipos):
    gestor = GestorEquipos(equipos=equipos)
    gestor.configurar_partidos_sin_repetir(0)
    return gestor


class TestUtilidades(unittest.TestCase):
    def test_estrellas_en_los_limites(self):
        self.assertEqual(calcular_estrellas(82), 5.0)
        self.assertEqual(calcular_estrellas(81), 4.5)
        self.assertEqual(calcular_estrellas(70), 3.5)
        self.assertEqual(calcular_estrellas(67), 3.0)
        self.assertEqual(formatear_estrellas(4.5), "★★★★½")
        self.assertEqual(formatear_estrellas(5.0), "★★★★★")

    def test_separar_liga(self):
        self.assertEqual(separar_liga("Premier League Arsenal"), ("Premier League", "Arsenal"))
        self.assertEqual(separar_liga("Liga Argentina Boca Juniors"), ("Liga Argentina", "Boca Juniors"))
        self.assertEqual(separar_liga("Mexico"), ("Selección", "Mexico"))


class TestSeleccion(unittest.TestCase):
    def setUp(self):
        random.seed(1234)
        self.equipos = {f"Serie A Medio {i}": 76 for i in range(20)}
        self.equipos.update({"Serie A Top": 85, "Serie A Top 2": 84})

    def _frecuencia_top(self, por_nivel):
        gestor = crear_gestor(self.equipos)
        gestor.sorteo_por_nivel = por_nivel
        primeros = Counter(gestor._elegir_primer_equipo(gestor.equipos_keys) for _ in range(4000))
        return (primeros["Serie A Top"] + primeros["Serie A Top 2"]) / 4000

    def test_sorteo_por_nivel_equilibra_los_niveles(self):
        self.assertAlmostEqual(self._frecuencia_top(True), 0.5, delta=0.05)
        self.assertAlmostEqual(self._frecuencia_top(False), 2 / 22, delta=0.03)

    def test_rivales_respetan_diferencia_y_modo_elite(self):
        gestor = crear_gestor(self.equipos)
        for _ in range(200):
            (e1, r1), (e2, r2) = gestor.seleccionar_equipos_balanceados()
            self.assertNotEqual(e1, e2)
            self.assertLessEqual(abs(r1 - r2), main.DIFERENCIA_RATING_MAX)

        gestor.alternar_modo_elite()
        (e1, _), (e2, _) = gestor.seleccionar_equipos_balanceados()
        self.assertEqual({e1, e2}, {"Serie A Top", "Serie A Top 2"})

    def test_diferencia_maxima_configurable(self):
        gestor = crear_gestor({"Serie A A": 76, "Serie A B": 77, "Serie A C": 76, "Serie A D": 77})
        gestor.max_diferencia = 0
        for _ in range(100):
            (_, r1), (_, r2) = gestor.seleccionar_equipos_balanceados()
            self.assertEqual(r1, r2)


class TestHistorialYResorteo(unittest.TestCase):
    def setUp(self):
        random.seed(99)
        self.equipos = {f"La Liga Equipo {i}": 76 for i in range(8)}

    def test_no_repite_equipos_de_los_ultimos_partidos(self):
        gestor = crear_gestor(self.equipos)
        gestor.configurar_partidos_sin_repetir(3)
        usados = []
        for _ in range(4):
            (e1, _), (e2, _) = gestor.seleccionar_equipos_balanceados()
            usados += [e1, e2]
        self.assertEqual(len(set(usados)), 8)

    def test_si_no_quedan_equipos_nuevos_permite_repetir(self):
        gestor = crear_gestor({"La Liga A": 76, "La Liga B": 76})
        gestor.configurar_partidos_sin_repetir(5)
        for _ in range(3):
            (e1, _), (e2, _) = gestor.seleccionar_equipos_balanceados()
            self.assertEqual({e1, e2}, {"La Liga A", "La Liga B"})

    def test_resortear_mantiene_al_rival_y_el_equilibrio(self):
        equipos = dict(self.equipos, **{"La Liga Top": 85})
        gestor = crear_gestor(equipos)
        for _ in range(50):
            nuevo, rating = gestor.resortear_equipo("La Liga Equipo 0", "La Liga Equipo 1")
            self.assertNotIn(nuevo, ("La Liga Equipo 0", "La Liga Equipo 1", "La Liga Top"))
            self.assertEqual(rating, 76)

    def test_resortear_sin_alternativas_lanza_error(self):
        gestor = crear_gestor({"La Liga A": 76, "La Liga B": 76})
        with self.assertRaises(ValueError):
            gestor.resortear_equipo("La Liga A", "La Liga B")


class TestFiltros(unittest.TestCase):
    def setUp(self):
        self.gestor = crear_gestor({
            "Premier League Arsenal": 83, "Premier League Fulham": 76,
            "La Liga Getafe": 74, "Spain": 85, "Haiti": 70,
        })

    def test_filtro_por_liga_y_atajos(self):
        self.gestor.ligas = {"Selección"}
        self.assertEqual(set(self.gestor.obtener_equipos_disponibles()), {"Spain", "Haiti"})
        self.assertEqual(self.gestor.describir_filtros(), "Solo selecciones · 2.5★ a 5★")

        self.gestor.ligas = set(self.gestor.ligas_disponibles()) - {"Selección"}
        self.assertNotIn("Spain", self.gestor.obtener_equipos_disponibles())
        self.assertTrue(self.gestor.describir_filtros().startswith("Solo clubes"))

    def test_filtro_por_estrellas_combinado_con_elite(self):
        self.gestor.estrellas_min, self.gestor.estrellas_max = 4.0, 4.5
        self.assertEqual(set(self.gestor.obtener_equipos_disponibles()),
                         {"Premier League Fulham", "La Liga Getafe"})
        self.gestor.alternar_modo_elite()
        with self.assertRaises(ValueError):
            self.gestor.seleccionar_equipos_balanceados()
        self.gestor.restablecer_filtros()
        self.assertEqual(set(self.gestor.obtener_equipos_disponibles()),
                         {"Premier League Arsenal", "Spain"})


class TestRutaDatos(unittest.TestCase):
    def test_ejecutable_prioriza_json_externo_y_usa_el_empaquetado_si_no_existe(self):
        with tempfile.TemporaryDirectory() as externo, tempfile.TemporaryDirectory() as empaquetado:
            (Path(empaquetado) / "all_random.json").write_text("{}")
            with mock.patch.object(sys, "frozen", True, create=True), \
                 mock.patch.object(sys, "_MEIPASS", empaquetado, create=True), \
                 mock.patch.object(sys, "executable", str(Path(externo) / "main")):
                self.assertEqual(ruta_datos(), Path(empaquetado) / "all_random.json")
                (Path(externo) / "all_random.json").write_text("{}")
                self.assertEqual(ruta_datos(), Path(externo).resolve() / "all_random.json")

    def test_desarrollo_no_depende_del_directorio_actual(self):
        self.assertEqual(ruta_datos(), Path(main.__file__).resolve().parent / "all_random.json")


class TestActualizarSelecciones(unittest.TestCase):
    def test_rating_por_ranking(self):
        self.assertEqual(rating_por_ranking(1), 85)
        self.assertEqual(rating_por_ranking(5), 85)
        self.assertEqual(rating_por_ranking(6), 84)
        self.assertEqual(rating_por_ranking(200), 70)

    def test_solo_cambia_selecciones_con_ranking(self):
        equipos = {"Premier League Arsenal": 83, "Spain": 84, "Mexico": 76, "Atlantis": 70}
        ranking = {"Spain": 1, "Mexico": 15, "Arsenal": 1}
        cambios, sin_ranking = calcular_cambios(equipos, ranking)
        self.assertEqual(cambios, {"Spain": (84, 85, 1), "Mexico": (76, 83, 15)})
        self.assertEqual(sin_ranking, ["Atlantis"])


if __name__ == "__main__":
    unittest.main()
