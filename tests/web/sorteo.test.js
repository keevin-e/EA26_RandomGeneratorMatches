// Mismos casos que tests/test_main.py, sobre la versión web. Ejecutar: node --test tests/web/
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  Sorteador, SinEquiposError, calcularEstrellas, separarLiga, generadorConSemilla, AJUSTES_INICIALES,
  SELECCIONES, nombreVisible,
} from "../../web/sorteo.js";
import { readFileSync } from "node:fs";

const crear = (equipos, ajustes = {}, semilla = 1234) =>
  new Sorteador(equipos, { partidosSinRepetir: 0, ...ajustes }, generadorConSemilla(semilla));

const JUGADORES = ["Kevin", "Allan"];

test("estrellas en los límites", () => {
  assert.equal(calcularEstrellas(82), 5);
  assert.equal(calcularEstrellas(81), 4.5);
  assert.equal(calcularEstrellas(70), 3.5);
  assert.equal(calcularEstrellas(67), 3);
  assert.equal(calcularEstrellas(50), 2.5);
});

test("separar liga", () => {
  assert.deepEqual(separarLiga("Premier League Arsenal"), ["Premier League", "Arsenal"]);
  assert.deepEqual(separarLiga("Liga Argentina Boca Juniors"), ["Liga Argentina", "Boca Juniors"]);
  assert.deepEqual(separarLiga("Mexico"), ["Selección", "Mexico"]);
});

const medios = () => {
  const equipos = { "Serie A Top": 85, "Serie A Top 2": 84 };
  for (let i = 0; i < 20; i++) equipos[`Serie A Medio ${i}`] = 76;
  return equipos;
};

test("el sorteo por nivel equilibra los niveles", () => {
  const frecuenciaTop = (sorteoPorNivel) => {
    const s = crear(medios(), { sorteoPorNivel });
    let top = 0;
    for (let i = 0; i < 4000; i++) if (s.elegirPrimerEquipo(s.nombres).startsWith("Serie A Top")) top++;
    return top / 4000;
  };
  assert.ok(Math.abs(frecuenciaTop(true) - 0.5) < 0.05);
  assert.ok(Math.abs(frecuenciaTop(false) - 2 / 22) < 0.03);
});

test("los rivales respetan la diferencia y el Modo Elite", () => {
  const s = crear(medios());
  for (let i = 0; i < 200; i++) {
    const { equipos: [a, b], jugadores } = s.sortearPartido(JUGADORES);
    assert.notEqual(a.id, b.id);
    assert.ok(Math.abs(a.rating - b.rating) <= AJUSTES_INICIALES.maxDiferencia);
    assert.deepEqual([...jugadores].sort(), [...JUGADORES].sort());
  }
  s.ajustes.modoElite = true;
  const { equipos } = s.sortearPartido(JUGADORES);
  assert.deepEqual(equipos.map((e) => e.id).sort(), ["Serie A Top", "Serie A Top 2"]);
});

test("la diferencia máxima es configurable", () => {
  const s = crear({ "Serie A A": 76, "Serie A B": 77, "Serie A C": 76, "Serie A D": 77 }, { maxDiferencia: 0 });
  for (let i = 0; i < 100; i++) {
    const { equipos: [a, b], ajustado } = s.sortearPartido(JUGADORES);
    assert.equal(a.rating, b.rating);
    assert.equal(ajustado, false);
  }
});

test("avisa cuando no hay rival dentro de la diferencia máxima", () => {
  const s = crear({ "MLS A": 70, "MLS B": 80 }, { sorteoPorNivel: false });
  const { equipos: [a, b], ajustado } = s.sortearPartido(JUGADORES);
  assert.equal(ajustado, true);
  assert.notEqual(a.id, b.id);
});

const ochoIguales = () => {
  const equipos = {};
  for (let i = 0; i < 8; i++) equipos[`La Liga Equipo ${i}`] = 76;
  return equipos;
};

test("no repite equipos de los últimos partidos", () => {
  const s = crear(ochoIguales(), { partidosSinRepetir: 3 }, 99);
  const usados = [];
  for (let i = 0; i < 4; i++) usados.push(...s.sortearPartido(JUGADORES).equipos.map((e) => e.id));
  assert.equal(new Set(usados).size, 8);
});

test("si no quedan equipos nuevos permite repetir", () => {
  const s = crear({ "La Liga A": 76, "La Liga B": 76 }, { partidosSinRepetir: 5 });
  for (let i = 0; i < 3; i++) {
    const ids = s.sortearPartido(JUGADORES).equipos.map((e) => e.id).sort();
    assert.deepEqual(ids, ["La Liga A", "La Liga B"]);
  }
});

test("re-sortear mantiene al rival y el equilibrio", () => {
  const s = crear({ ...ochoIguales(), "La Liga Top": 85 });
  for (let i = 0; i < 50; i++) {
    const { equipo } = s.resortearEquipo("La Liga Equipo 0", "La Liga Equipo 1");
    assert.ok(!["La Liga Equipo 0", "La Liga Equipo 1", "La Liga Top"].includes(equipo.id));
    assert.equal(equipo.rating, 76);
  }
});

test("re-sortear sin alternativas lanza error", () => {
  const s = crear({ "La Liga A": 76, "La Liga B": 76 });
  assert.throws(() => s.resortearEquipo("La Liga A", "La Liga B"), SinEquiposError);
});

test("filtros por liga, estrellas y Modo Elite", () => {
  const s = crear({
    "Premier League Arsenal": 83, "Premier League Fulham": 76,
    "La Liga Getafe": 74, "Spain": 85, "Haiti": 70,
  });
  s.ajustes.ligas = ["Selección"];
  assert.deepEqual(s.equiposDisponibles().sort(), ["Haiti", "Spain"]);
  s.ajustes.ligas = s.ligasDisponibles().filter((l) => l !== "Selección");
  assert.ok(!s.equiposDisponibles().includes("Spain"));

  s.ajustes.ligas = [];
  s.ajustes.estrellasMin = 4;
  s.ajustes.estrellasMax = 4.5;
  assert.deepEqual(s.equiposDisponibles().sort(), ["La Liga Getafe", "Premier League Fulham"]);
  s.ajustes.modoElite = true;
  assert.throws(() => s.sortearPartido(JUGADORES), SinEquiposError);
});

test("el rating del Modo Elite es configurable", () => {
  const s = crear({ "Serie A A": 76, "Serie A B": 78, "Serie A C": 82, "Serie A D": 84 }, { modoElite: true });
  assert.equal(s.ajustes.ratingElite, 80);
  assert.deepEqual(s.equiposDisponibles().sort(), ["Serie A C", "Serie A D"]);
  s.ajustes.ratingElite = 77;
  assert.deepEqual(s.equiposDisponibles().sort(), ["Serie A B", "Serie A C", "Serie A D"]);
  s.ajustes.ratingElite = 84;
  assert.deepEqual(s.equiposDisponibles(), ["Serie A D"]);
});

test("el historial se vacía al desactivarlo", () => {
  const s = crear(ochoIguales(), { partidosSinRepetir: 2 });
  s.sortearPartido(JUGADORES);
  s.sortearPartido(JUGADORES);
  s.sortearPartido(JUGADORES);
  assert.equal(s.historial.length, 4);
  s.ajustes.partidosSinRepetir = 0;
  s.sortearPartido(JUGADORES);
  assert.equal(s.historial.length, 0);
});

test("las selecciones se muestran en español con su código FIFA", () => {
  assert.equal(nombreVisible("Germany"), "Alemania");
  assert.equal(nombreVisible("Premier League Arsenal"), "Arsenal");
  assert.equal(nombreVisible("Atlantis"), "Atlantis");
  const s = crear({ "Spain": 85, "La Liga Real Madrid": 85 });
  assert.deepEqual([s.ficha("Spain").nombre, s.ficha("Spain").codigo], ["España", "ESP"]);
  assert.equal(s.ficha("La Liga Real Madrid").codigo, undefined);
});

test("todas las selecciones de los datos tienen traducción", () => {
  const equipos = JSON.parse(readFileSync(new URL("../../web/equipos.json", import.meta.url), "utf-8"));
  const faltan = Object.keys(equipos).filter((n) => separarLiga(n)[0] === "Selección" && !SELECCIONES[n]);
  assert.deepEqual(faltan, []);
});

test("cada selección tiene bandera y cada club su escudo propio", async () => {
  const { BANDERAS, CLUBES, disenoEscudo, svgEscudo } = await import("../../web/escudo.js");
  const equipos = JSON.parse(readFileSync(new URL("../../web/equipos.json", import.meta.url), "utf-8"));
  const sinBandera = Object.keys(equipos).filter((n) => separarLiga(n)[0] === "Selección" && !BANDERAS[n]);
  const sinColores = Object.keys(equipos).filter((n) => separarLiga(n)[0] !== "Selección" && !CLUBES[n]);
  assert.deepEqual(sinBandera, []);
  assert.deepEqual(sinColores, []);

  const espana = disenoEscudo({ id: "Spain", liga: "Selección" }, null, "#000000");
  assert.deepEqual(espana, { diseno: "h3", colores: ["#aa151b", "#f1bf00", "#aa151b"] });
  const club = { id: "Serie A Inventado", liga: "Serie A" };
  assert.deepEqual(disenoEscudo(club, null, "#1f9e8f"), disenoEscudo(club, null, "#1f9e8f"));
  assert.match(svgEscudo(espana, "ESP"), /<svg[\s\S]*ESP<\/text>/);
});
