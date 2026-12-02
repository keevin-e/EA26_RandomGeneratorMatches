// Escudo genérico (SVG) para los equipos sin imagen: selecciones con su bandera y clubes con
// un diseño propio derivado de su nombre. Sin DOM: devuelve texto SVG.

const ANCHO = 72;
const ALTO = 84;
const SILUETA = "M36 2 68 12v28c0 22-14 36-32 42C18 76 4 62 4 40V12Z";
const ESTRELLA = "M0-7l1.65 5.08h5.34l-4.32 3.14 1.65 5.08L0 3.16-4.32 6.3l1.65-5.08-4.32-3.14h5.34Z";

// Bandera de cada selección (nombre en all_random.json): [diseño, colores].
export const BANDERAS = {
  "Algeria": ["v2", ["#006233", "#ffffff"]],
  "Argentina": ["h3", ["#74acdf", "#ffffff", "#74acdf"]],
  "Australia": ["liso", ["#012169", "#ffffff"]],
  "Austria": ["h3", ["#c8102e", "#ffffff", "#c8102e"]],
  "Belgium": ["v3", ["#1a1a1a", "#fdda24", "#ef3340"]],
  "Bosnia and Herzegovina": ["diag", ["#002395", "#fecb00"]],
  "Brazil": ["rombo", ["#009c3b", "#ffdf00", "#002776"]],
  "Canada": ["v3", ["#d80621", "#ffffff", "#d80621"]],
  "Cape Verde": ["banda", ["#003893", "#ffffff", "#cf2027"]],
  "Colombia": ["h3", ["#fcd116", "#003893", "#ce1126"]],
  "Croatia": ["h3", ["#ff0000", "#ffffff", "#171796"]],
  "Curaçao": ["banda", ["#002b7f", "#f9e814"]],
  "Czechia": ["triangulo", ["#ffffff", "#d7141a", "#11457e"]],
  "DR Congo": ["diag", ["#007fff", "#f7d618", "#ce1021"]],
  "Denmark": ["cruz", ["#c8102e", "#ffffff"]],
  "Ecuador": ["h3", ["#ffdd00", "#034ea2", "#ed1c24"]],
  "Egypt": ["h3", ["#ce1126", "#ffffff", "#1a1a1a"]],
  "England": ["cruzc", ["#ffffff", "#ce1124"]],
  "Finland": ["cruz", ["#ffffff", "#002f6c"]],
  "France": ["v3", ["#002654", "#ffffff", "#ce1126"]],
  "Germany": ["h3", ["#1a1a1a", "#dd0000", "#ffce00"]],
  "Ghana": ["h3", ["#ce1126", "#fcd116", "#006b3f"]],
  "Haiti": ["h2", ["#00209f", "#d21034"]],
  "Hungary": ["h3", ["#ce2939", "#ffffff", "#477050"]],
  "Iceland": ["cruz", ["#02529c", "#ffffff", "#dc1e35"]],
  "Iran": ["h3", ["#239f40", "#ffffff", "#da0000"]],
  "Iraq": ["h3", ["#ce1126", "#ffffff", "#1a1a1a"]],
  "Italy": ["v3", ["#009246", "#ffffff", "#ce2b37"]],
  "Ivory Coast": ["v3", ["#f77f00", "#ffffff", "#009e60"]],
  "Japan": ["disco", ["#ffffff", "#bc002d"]],
  "Jordan": ["triangulo", ["#1a1a1a", "#ffffff", "#007a3d", "#ce1126"]],
  "Mexico": ["v3", ["#006847", "#ffffff", "#ce1126"]],
  "Morocco": ["liso", ["#c1272d", "#006233"]],
  "Netherlands": ["h3", ["#ae1c28", "#ffffff", "#21468b"]],
  "New Zealand": ["liso", ["#012169", "#c8102e"]],
  "Northern Ireland": ["cruzc", ["#ffffff", "#cc0000"]],
  "Norway": ["cruz", ["#ba0c2f", "#ffffff", "#00205b"]],
  "Panama": ["cuartos", ["#ffffff", "#d21034", "#005293"]],
  "Paraguay": ["h3", ["#d52b1e", "#ffffff", "#0038a8"]],
  "Poland": ["h2", ["#ffffff", "#dc143c"]],
  "Portugal": ["v2", ["#006600", "#ff0000"]],
  "Qatar": ["v2", ["#ffffff", "#8a1538"]],
  "Republic of Ireland": ["v3", ["#169b62", "#ffffff", "#ff883e"]],
  "Romania": ["v3", ["#002b7f", "#fcd116", "#ce1126"]],
  "Saudi Arabia": ["liso", ["#006c35", "#ffffff"]],
  "Scotland": ["aspa", ["#005eb8", "#ffffff"]],
  "Senegal": ["v3", ["#00853f", "#fdef42", "#e31b23"]],
  "South Africa": ["triangulo", ["#e03c31", "#007749", "#001489", "#1a1a1a"]],
  "South Korea": ["disco", ["#ffffff", "#cd2e3a", "#0047a0"]],
  "Spain": ["h3", ["#aa151b", "#f1bf00", "#aa151b"]],
  "Sweden": ["cruz", ["#006aa7", "#fecc00"]],
  "Switzerland": ["griega", ["#da291c", "#ffffff"]],
  "Tunisia": ["disco", ["#e70013", "#ffffff"]],
  "Turkey": ["liso", ["#e30a17", "#ffffff"]],
  "Ukraine": ["h2", ["#0057b7", "#ffd700"]],
  "United States": ["franjas", ["#b22234", "#ffffff", "#3c3b6e"]],
  "Uruguay": ["franjas", ["#ffffff", "#0038a8", "#ffffff"]],
  "Uzbekistan": ["h3", ["#0099b5", "#ffffff", "#1eb53a"]],
  "Wales": ["h2", ["#ffffff", "#00b140"]],
};

// Colores de los clubes sin imagen (los demás salen de su escudo, en colores.json):
// [diseño o null para elegirlo por nombre, colores].
export const CLUBES = {
  "Bundesliga 1. FC Heidenheim 1846": [null, ["#e2001a", "#003f8a"]],
  "Bundesliga 1. FC Union Berlin": [null, ["#d4011d", "#ffffff"]],
  "Bundesliga 1. FSV Mainz 05": [null, ["#c3141e", "#ffffff"]],
  "Bundesliga FC Augsburg": [null, ["#ba3733", "#46714d"]],
  "Bundesliga FC St. Pauli": [null, ["#5c3a21", "#ffffff"]],
  "Bundesliga Holstein Kiel": [null, ["#004a99", "#ffffff"]],
  "Bundesliga VfL Bochum 1848": [null, ["#005ca9", "#ffffff"]],
  "La Liga CD Leganés": ["rayas", ["#ffffff", "#0047ab"]],
  "La Liga Deportivo Alavés": ["rayas", ["#ffffff", "#0761af"]],
  "La Liga RCD Espanyol": ["rayas", ["#ffffff", "#007fc8"]],
  "La Liga Real Valladolid CF": ["rayas", ["#ffffff", "#5c2d91"]],
  "La Liga Sevilla FC": [null, ["#ffffff", "#d70f21"]],
  "La Liga UD Las Palmas": [null, ["#ffe400", "#0066b3"]],
  "Liga Argentina Boca Juniors": ["banda", ["#0a2f6b", "#fcb514"]],
  "Liga Argentina River Plate": ["diag", ["#ffffff", "#e30613"]],
  "Ligue 1 AJ Auxerre": [null, ["#ffffff", "#0055a4"]],
  "Ligue 1 AS Saint-Étienne": [null, ["#009245", "#ffffff"]],
  "Ligue 1 Angers SCO": ["rayas", ["#ffffff", "#1a1a1a"]],
  "Ligue 1 FC Nantes": [null, ["#fcd405", "#00843d"]],
  "Ligue 1 Le Havre AC": [null, ["#5aa6dc", "#0a1e3f"]],
  "Ligue 1 Montpellier HSC": [null, ["#003e7e", "#f58220"]],
  "Ligue 1 OGC Nice": ["rayas", ["#1a1a1a", "#c8102e"]],
  "Ligue 1 RC Strasbourg Alsace": [null, ["#0065b1", "#ffffff"]],
  "Ligue 1 Stade Brestois 29": [null, ["#e2001a", "#ffffff"]],
  "Ligue 1 Stade de Reims": [null, ["#e1001a", "#ffffff"]],
  "Ligue 1 Toulouse FC": [null, ["#5b2a86", "#ffffff"]],
  "MLS Inter Miami": [null, ["#f7b5cd", "#231f20"]],
  "MLS LA Galaxy": [null, ["#00245d", "#ffd200"]],
  "Premier League Ipswich Town": [null, ["#0044a9", "#ffffff"]],
  "Premier League Leicester City": [null, ["#003090", "#ffffff"]],
  "Premier League Southampton": ["rayas", ["#ffffff", "#d71920"]],
  "Premier League Wolverhampton Wanderers": [null, ["#fdb913", "#231f20"]],
  "Serie A Cagliari": ["v2", ["#a6192e", "#002350"]],
  "Serie A Empoli": [null, ["#005baa", "#ffffff"]],
  "Serie A Genoa": ["v2", ["#a51d2d", "#002855"]],
  "Serie A Hellas Verona FC": [null, ["#ffd200", "#002f6c"]],
  "Serie A Lecce": ["rayas", ["#ffed00", "#e4002b"]],
  "Serie A Monza": [null, ["#e30613", "#ffffff"]],
  "Serie A Parma": ["cruzc", ["#ffffff", "#1a1a1a"]],
  "Serie A Torino": [null, ["#8a1e03", "#ffffff"]],
  "Serie A Udinese": ["rayas", ["#ffffff", "#1a1a1a"]],
  "Serie A Venezia": ["banda", ["#1a1a1a", "#f26522", "#00843d"]],
};

// Diseños para clubes sin uno propio; se elige por nombre para que siempre salga el mismo.
const DISENOS_CLUB = ["rayas", "v2", "h2", "diag", "banda", "liso", "cuartos", "cruzc"];

const rect = (x, y, w, h, c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`;

/** Las figuras de cada diseño, dibujadas sobre todo el lienzo; luego se recortan con la silueta. */
function figuras(diseno, [c0, c1, c2, c3]) {
  const fondo = rect(0, 0, ANCHO, ALTO, c0);
  switch (diseno) {
    case "v2": return fondo + rect(29, 0, ANCHO - 29, ALTO, c1);
    case "v3": return rect(0, 0, 26, ALTO, c0) + rect(26, 0, 20, ALTO, c1) + rect(46, 0, 26, ALTO, c2);
    case "h2": return fondo + rect(0, 42, ANCHO, ALTO - 42, c1);
    case "h3": return rect(0, 0, ANCHO, 29, c0) + rect(0, 29, ANCHO, 26, c1) + rect(0, 55, ANCHO, 29, c2);
    case "rayas": return fondo + [12, 32, 52].map((x) => rect(x, 0, 10, ALTO, c1)).join("");
    case "franjas": {
      let s = fondo;
      for (let y = 0, i = 0; y < ALTO; y += 12, i++) if (i % 2) s += rect(0, y, ANCHO, 12, c1);
      return s + rect(0, 0, 32, 36, c2);
    }
    case "cruz": // cruz nórdica, desplazada hacia el asta
      return fondo + rect(20, 0, 14, ALTO, c1) + rect(0, 33, ANCHO, 14, c1)
        + (c2 ? rect(23, 0, 8, ALTO, c2) + rect(0, 36, ANCHO, 8, c2) : "");
    case "cruzc": return fondo + rect(29, 0, 14, ALTO, c1) + rect(0, 33, ANCHO, 14, c1);
    case "griega": return fondo + rect(30, 18, 12, 44, c1) + rect(14, 34, 44, 12, c1);
    case "aspa":
      return fondo + `<path d="M0 0 72 84M72 0 0 84" stroke="${c1}" stroke-width="12"/>`;
    case "diag":
      return fondo + `<path d="M-6 90 78-6" stroke="${c1}" stroke-width="${c2 ? 22 : 16}"/>`
        + (c2 ? `<path d="M-6 90 78-6" stroke="${c2}" stroke-width="12"/>` : "");
    case "banda": return fondo + rect(0, 54, ANCHO, 12, c1) + (c2 ? rect(0, 58, ANCHO, 4, c2) : "");
    case "disco":
      return fondo + `<circle cx="36" cy="30" r="13" fill="${c1}"/>`
        + (c2 ? `<path d="M23 30a13 13 0 0 0 26 0Z" fill="${c2}"/>` : "");
    case "rombo":
      return fondo + `<path d="M36 10 66 44 36 78 6 44Z" fill="${c1}"/><circle cx="36" cy="44" r="13" fill="${c2}"/>`;
    case "triangulo": {
      const bandas = c3
        ? rect(0, 0, ANCHO, 28, c0) + rect(0, 28, ANCHO, 28, c1) + rect(0, 56, ANCHO, 28, c2)
        : rect(0, 0, ANCHO, 42, c0) + rect(0, 42, ANCHO, 42, c1);
      return bandas + `<path d="M0 0 34 42 0 84Z" fill="${c3 || c2}"/>`;
    }
    case "cuartos":
      return rect(0, 0, 36, 42, c0) + rect(36, 0, 36, 42, c1) + rect(0, 42, 36, 42, c2 || c1) + rect(36, 42, 36, 42, c0);
    default: // liso, con una estrella pequeña
      return fondo + `<path d="${ESTRELLA}" transform="translate(36 22) scale(1.1)" fill="${c1}"/>`;
  }
}

/** Hash estable de un texto (djb2). */
function hash(texto) {
  let h = 5381;
  for (const ch of texto) h = ((h << 5) + h + ch.codePointAt(0)) >>> 0;
  return h;
}

const valido = (c) => typeof c === "string" && /^#[0-9a-f]{6}$/i.test(c);

/** Luminancia aproximada, para elegir texto claro u oscuro. */
function esClaro(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.6;
}

/**
 * Diseño y colores del escudo genérico de un equipo.
 * @param {{id: string, liga: string}} equipo
 * @param {string[]} [coloresClub] colores sacados de su escudo, si los hay
 * @param {string} colorLiga color de respaldo
 */
export function disenoEscudo(equipo, coloresClub, colorLiga) {
  const bandera = BANDERAS[equipo.id];
  if (bandera) return { diseno: bandera[0], colores: bandera[1] };
  const h = hash(equipo.id);
  const club = CLUBES[equipo.id];
  if (club) return { diseno: club[0] || DISENOS_CLUB[h % DISENOS_CLUB.length], colores: club[1] };
  const propios = (coloresClub || []).filter(valido);
  let colores = propios.length >= 2 ? propios.slice(0, 2) : [propios[0] || colorLiga, "#ffffff"];
  if (h & 8) colores = [colores[1], colores[0]];
  return { diseno: DISENOS_CLUB[h % DISENOS_CLUB.length], colores };
}

let contador = 0;

/** SVG del escudo genérico con las iniciales encima. */
export function svgEscudo({ diseno, colores }, iniciales) {
  const id = `silueta-${++contador}`;
  const centro = ["v3", "h3"].includes(diseno) ? colores[1] : colores[0];
  const claro = esClaro(centro);
  const tinta = claro ? "#111827" : "#ffffff";
  const contorno = claro ? "rgba(255,255,255,0.7)" : "rgba(0,0,0,0.45)";
  return `<svg class="escudo" viewBox="0 0 ${ANCHO} ${ALTO}" aria-hidden="true">
    <defs><clipPath id="${id}"><path d="${SILUETA}"/></clipPath></defs>
    <g clip-path="url(#${id})">${figuras(diseno, colores)}
      <path d="M36 0H72V84H36Z" fill="#000" opacity="0.12"/></g>
    <path d="${SILUETA}" fill="none" stroke="#fff" stroke-opacity="0.28" stroke-width="1.5" transform="translate(36 42) scale(0.86) translate(-36 -42)"/>
    <path d="${SILUETA}" fill="none" stroke="#000" stroke-opacity="0.18" stroke-width="1"/>
    <text x="36" y="51" text-anchor="middle" fill="${tinta}" stroke="${contorno}" stroke-width="3" paint-order="stroke">${iniciales}</text>
  </svg>`;
}
