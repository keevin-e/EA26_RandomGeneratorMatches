// Lógica del sorteo de partidos: port de GestorEquipos (main.py), sin DOM.
// El generador aleatorio se inyecta para que las pruebas sean deterministas.

export const RATING_ELITE_MIN = 80; // valor inicial del rating mínimo del Modo Elite
export const PREFIJOS_LIGAS = [
  "Premier League", "La Liga", "Serie A", "Bundesliga",
  "Ligue 1", "Liga Argentina", "MLS",
];
export const SELECCION = "Selección";
// Aproximación de las estrellas de EA FC según el rating general: [rating mínimo, estrellas].
export const ESCALA_ESTRELLAS = [[82, 5], [78, 4.5], [74, 4], [70, 3.5], [66, 3], [0, 2.5]];
export const ESTRELLAS_DISPONIBLES = ESCALA_ESTRELLAS.map(([, e]) => e).sort((a, b) => a - b);

// Selecciones: nombre en all_random.json -> [nombre en español, código FIFA]. Las que falten se muestran tal cual.
export const SELECCIONES = {
  "Algeria": ["Argelia", "ALG"], "Argentina": ["Argentina", "ARG"], "Australia": ["Australia", "AUS"],
  "Austria": ["Austria", "AUT"], "Belgium": ["Bélgica", "BEL"], "Bosnia and Herzegovina": ["Bosnia y Herzegovina", "BIH"],
  "Brazil": ["Brasil", "BRA"], "Canada": ["Canadá", "CAN"], "Cape Verde": ["Cabo Verde", "CPV"],
  "Colombia": ["Colombia", "COL"], "Croatia": ["Croacia", "CRO"], "Curaçao": ["Curazao", "CUW"],
  "Czechia": ["Chequia", "CZE"], "DR Congo": ["RD del Congo", "COD"], "Denmark": ["Dinamarca", "DEN"],
  "Ecuador": ["Ecuador", "ECU"], "Egypt": ["Egipto", "EGY"], "England": ["Inglaterra", "ENG"],
  "Finland": ["Finlandia", "FIN"], "France": ["Francia", "FRA"], "Germany": ["Alemania", "GER"],
  "Ghana": ["Ghana", "GHA"], "Haiti": ["Haití", "HAI"], "Hungary": ["Hungría", "HUN"],
  "Iceland": ["Islandia", "ISL"], "Iran": ["Irán", "IRN"], "Iraq": ["Irak", "IRQ"], "Italy": ["Italia", "ITA"],
  "Ivory Coast": ["Costa de Marfil", "CIV"], "Japan": ["Japón", "JPN"], "Jordan": ["Jordania", "JOR"],
  "Mexico": ["México", "MEX"], "Morocco": ["Marruecos", "MAR"], "Netherlands": ["Países Bajos", "NED"],
  "New Zealand": ["Nueva Zelanda", "NZL"], "Northern Ireland": ["Irlanda del Norte", "NIR"],
  "Norway": ["Noruega", "NOR"], "Panama": ["Panamá", "PAN"], "Paraguay": ["Paraguay", "PAR"],
  "Poland": ["Polonia", "POL"], "Portugal": ["Portugal", "POR"], "Qatar": ["Catar", "QAT"],
  "Republic of Ireland": ["Irlanda", "IRL"], "Romania": ["Rumania", "ROU"], "Saudi Arabia": ["Arabia Saudita", "KSA"],
  "Scotland": ["Escocia", "SCO"], "Senegal": ["Senegal", "SEN"], "South Africa": ["Sudáfrica", "RSA"],
  "South Korea": ["Corea del Sur", "KOR"], "Spain": ["España", "ESP"], "Sweden": ["Suecia", "SWE"],
  "Switzerland": ["Suiza", "SUI"], "Tunisia": ["Túnez", "TUN"], "Turkey": ["Turquía", "TUR"],
  "Ukraine": ["Ucrania", "UKR"], "United States": ["Estados Unidos", "USA"], "Uruguay": ["Uruguay", "URU"],
  "Uzbekistan": ["Uzbekistán", "UZB"], "Wales": ["Gales", "WAL"],
};

/** Nombre para mostrar: sin prefijo de liga y, en las selecciones, en español. */
export function nombreVisible(nombre) {
  const [liga, corto] = separarLiga(nombre);
  return liga === SELECCION ? SELECCIONES[corto]?.[0] ?? corto : corto;
}

export const AJUSTES_INICIALES = Object.freeze({
  ligas: [],                 // vacío = todas
  estrellasMin: ESTRELLAS_DISPONIBLES[0],
  estrellasMax: ESTRELLAS_DISPONIBLES[ESTRELLAS_DISPONIBLES.length - 1],
  modoElite: false,
  ratingElite: RATING_ELITE_MIN, // rating mínimo que cuenta como elite
  sorteoPorNivel: true,
  maxDiferencia: 2,
  partidosSinRepetir: 3,
});

export function calcularEstrellas(rating) {
  for (const [minimo, estrellas] of ESCALA_ESTRELLAS) {
    if (rating >= minimo) return estrellas;
  }
  return ESCALA_ESTRELLAS[ESCALA_ESTRELLAS.length - 1][1];
}

/** 'Premier League Arsenal' -> ['Premier League', 'Arsenal']; las selecciones no tienen liga. */
export function separarLiga(nombre) {
  for (const prefijo of PREFIJOS_LIGAS) {
    if (nombre.startsWith(prefijo + " ")) return [prefijo, nombre.slice(prefijo.length + 1)];
  }
  return [SELECCION, nombre];
}

export class SinEquiposError extends Error {}

export class Sorteador {
  /**
   * @param {Record<string, number>} equipos {nombre: rating}
   * @param {object} [ajustes] valores de AJUSTES_INICIALES a sobrescribir
   * @param {() => number} [aleatorio] generador en [0, 1)
   */
  constructor(equipos, ajustes = {}, aleatorio = Math.random) {
    this.equipos = equipos;
    this.nombres = Object.keys(equipos);
    this.ajustes = { ...AJUSTES_INICIALES, ...ajustes };
    this.aleatorio = aleatorio;
    this.historial = [];
  }

  _elegir(lista) {
    return lista[Math.floor(this.aleatorio() * lista.length)];
  }

  ligasDisponibles() {
    return [...new Set(this.nombres.map((n) => separarLiga(n)[0]))].sort((a, b) => a.localeCompare(b));
  }

  cumpleFiltros(nombre) {
    const { modoElite, ratingElite, ligas, estrellasMin, estrellasMax } = this.ajustes;
    const rating = this.equipos[nombre];
    if (modoElite && rating < ratingElite) return false;
    if (ligas.length && !ligas.includes(separarLiga(nombre)[0])) return false;
    const estrellas = calcularEstrellas(rating);
    return estrellasMin <= estrellas && estrellas <= estrellasMax;
  }

  equiposDisponibles() {
    return this.nombres.filter((n) => this.cumpleFiltros(n));
  }

  _noRecientes(lista) {
    return lista.filter((n) => !this.historial.includes(n));
  }

  /** Con el sorteo por nivel, primero se elige un nivel de estrellas y luego un equipo de ese nivel. */
  elegirPrimerEquipo(lista) {
    if (!this.ajustes.sorteoPorNivel) return this._elegir(lista);
    const niveles = new Map();
    for (const nombre of lista) {
      const nivel = calcularEstrellas(this.equipos[nombre]);
      if (!niveles.has(nivel)) niveles.set(nivel, []);
      niveles.get(nivel).push(nombre);
    }
    return this._elegir(this._elegir([...niveles.values()]));
  }

  /**
   * Elige un equipo con rating cercano. Prioriza los no usados recientemente, pero el
   * equilibrio de rating pesa más que evitar una repetición.
   * @returns {{nombre: string, ajustado: boolean}} ajustado = no hubo rival dentro de la diferencia máxima
   */
  elegirRival(rating, preferidos, todos) {
    const max = this.ajustes.maxDiferencia;
    for (const grupo of [preferidos, todos]) {
      const candidatos = grupo.filter((n) => Math.abs(this.equipos[n] - rating) <= max);
      if (candidatos.length) return { nombre: this._elegir(candidatos), ajustado: false };
    }
    const base = preferidos.length ? preferidos : todos;
    const masCercano = base.reduce((mejor, n) =>
      Math.abs(this.equipos[n] - rating) < Math.abs(this.equipos[mejor] - rating) ? n : mejor);
    return { nombre: masCercano, ajustado: true };
  }

  _registrar(...nombres) {
    const tope = this.ajustes.partidosSinRepetir * 2;
    this.historial = tope ? [...this.historial, ...nombres].slice(-tope) : [];
  }

  ficha(nombre) {
    const [liga, corto] = separarLiga(nombre);
    const rating = this.equipos[nombre];
    const codigo = liga === SELECCION ? SELECCIONES[corto]?.[1] : undefined;
    return { id: nombre, nombre: nombreVisible(nombre), codigo, liga, rating, estrellas: calcularEstrellas(rating) };
  }

  /**
   * Sortea dos equipos equilibrados y los asigna al azar a los jugadores.
   * @param {string[]} jugadores dos nombres
   * @returns {{jugadores: string[], equipos: object[], ajustado: boolean}}
   */
  sortearPartido(jugadores) {
    const disponibles = this.equiposDisponibles();
    if (disponibles.length < 2) {
      throw new SinEquiposError("Los filtros actuales dejan menos de 2 equipos disponibles");
    }
    let noRecientes = this._noRecientes(disponibles);
    if (noRecientes.length < 2) noRecientes = disponibles;

    const primero = this.elegirPrimerEquipo(noRecientes);
    const rival = this.elegirRival(
      this.equipos[primero],
      noRecientes.filter((n) => n !== primero),
      disponibles.filter((n) => n !== primero),
    );
    this._registrar(primero, rival.nombre);

    const orden = this.aleatorio() < 0.5 ? [0, 1] : [1, 0];
    return {
      jugadores: orden.map((i) => jugadores[i]),
      equipos: [this.ficha(primero), this.ficha(rival.nombre)],
      ajustado: rival.ajustado,
    };
  }

  /** Sustituye 'actual' por otro equipo con rating cercano al del rival, que se mantiene. */
  resortearEquipo(actual, rival) {
    const disponibles = this.equiposDisponibles().filter((n) => n !== actual && n !== rival);
    if (!disponibles.length) {
      throw new SinEquiposError("No hay otro equipo disponible con los filtros actuales");
    }
    const elegido = this.elegirRival(this.equipos[rival], this._noRecientes(disponibles), disponibles);
    this._registrar(elegido.nombre);
    return { equipo: this.ficha(elegido.nombre), ajustado: elegido.ajustado };
  }
}

/** Generador determinista (mulberry32) para pruebas y repeticiones. */
export function generadorConSemilla(semilla) {
  let a = semilla >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
