// Interfaz del sorteo: render, eventos y localStorage. La lógica vive en sorteo.js.
import {
  Sorteador, SinEquiposError, AJUSTES_INICIALES, ESTRELLAS_DISPONIBLES, SELECCION, separarLiga, nombreVisible,
} from "./sorteo.js";

const CLAVE = "fc26-sorteo-v1";
const JUGADORES_DEFAULT = ["Kevin", "Allan"];
const MAX_PARTIDOS_GUARDADOS = 10;
const COLOR_LIGA = {
  "Premier League": "#4f63d2", "La Liga": "#e2673a", "Serie A": "#1f9e8f", "Bundesliga": "#d13d4b",
  "Ligue 1": "#6f8a1f", "Liga Argentina": "#3487c4", "MLS": "#5e6b80", [SELECCION]: "#9a7414",
};
const SIN_INICIAL = new Set(["fc", "cf", "ac", "as", "sc", "ss", "sl", "cd", "rc", "rcd", "ud", "sd", "ca", "ogc",
  "afc", "vfl", "vfb", "tsg", "fsv", "bsc", "de", "del", "la", "of", "and", "&", "1.", "1899", "05", "04", "1846"]);
const ESTRELLA = "M12 2.5l2.94 5.96 6.58.96-4.76 4.64 1.12 6.55L12 17.52l-5.88 3.09 1.12-6.55L2.48 9.42l6.58-.96z";
const ESCUDO = "M36 2 68 12v28c0 22-14 36-32 42C18 76 4 62 4 40V12Z";
const sinMovimiento = matchMedia("(prefers-reduced-motion: reduce)");

const $ = (sel) => document.querySelector(sel);
const esc = (v) => String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const decimal = (n) => String(n).replace(".", ",");
const nombreLiga = (liga) => (liga === SELECCION ? "Selecciones" : liga);
const ligaEquipo = (liga) => (liga === SELECCION ? "Selección nacional" : liga);

{
  let sorteador = null;
  let estado = cargarEstado();
  let girando = false;
  let coloresEquipos = {};   // colores.json: {equipo: [principal, secundario]}
  let escudosLocales = {};   // escudos/indice.json: solo existe en la copia local (ver scripts/escudos.py)

  function cargarEstado() {
    const base = { jugadores: [...JUGADORES_DEFAULT], ajustes: {}, recientes: [], partido: null, partidos: [] };
    try {
      const guardado = JSON.parse(localStorage.getItem(CLAVE));
      return guardado && typeof guardado === "object" ? { ...base, ...guardado } : base;
    } catch {
      return base;
    }
  }

  function guardar() {
    estado.ajustes = sorteador.ajustes;
    estado.recientes = sorteador.historial;
    try { localStorage.setItem(CLAVE, JSON.stringify(estado)); } catch { /* sin almacenamiento: se pierde al recargar */ }
  }

  const nombreJugador = (i) => estado.jugadores[i]?.trim() || `Jugador ${i + 1}`;

  function iniciales({ nombre, liga, codigo }) {
    if (codigo) return codigo;
    if (liga === SELECCION) return nombre.replace(/[^A-Za-zÀ-ÿ]/g, "").slice(0, 3).toUpperCase();
    const palabras = nombre.split(/[\s-]+/).filter((p) => p && !SIN_INICIAL.has(p.toLowerCase()) && !/^\d/.test(p));
    if (palabras.length <= 1) return (palabras[0] || nombre).slice(0, 3).toUpperCase();
    return palabras.slice(0, 3).map((p) => p[0]).join("").toUpperCase();
  }

  // Luminancia relativa aproximada de un color #rrggbb, para elegir texto claro u oscuro.
  function esClaro(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.6;
  }

  function escudo(equipo) {
    const archivo = escudosLocales[equipo.id];
    if (archivo) {
      return `<img class="escudo" src="escudos/${encodeURIComponent(archivo)}" alt="" width="72" height="84" decoding="async">`;
    }
    // Sin escudo guardado: escudo genérico con los colores del club, o el color de su liga.
    const propios = coloresEquipos[equipo.id] || [];
    const valido = (c) => typeof c === "string" && /^#[0-9a-f]{6}$/i.test(c);
    const fondo = valido(propios[0]) ? propios[0] : COLOR_LIGA[equipo.liga] || "#5e6b80";
    const borde = valido(propios[1]) ? propios[1] : "#ffffff";
    const tinta = esClaro(fondo) ? "#111827" : "#ffffff";
    return `<svg class="escudo" viewBox="0 0 72 84" aria-hidden="true">
      <path d="${ESCUDO}" fill="${fondo}"/>
      <path d="M36 2 68 12v28c0 22-14 36-32 42Z" fill="#000" opacity="0.14"/>
      <path d="${ESCUDO}" fill="none" stroke="${borde}" stroke-opacity="${valido(propios[1]) ? 0.9 : 0.22}" stroke-width="${valido(propios[1]) ? 3 : 1.5}" transform="translate(36 42) scale(0.86) translate(-36 -42)"/>
      <text x="36" y="49" text-anchor="middle" fill="${tinta}">${esc(iniciales(equipo))}</text>
    </svg>`;
  }

  function estrellas(valor) {
    let html = "";
    for (let i = 1; i <= 5; i++) {
      const relleno = valor >= i ? "" : valor >= i - 0.5 ? ' style="clip-path:inset(0 50% 0 0)"' : null;
      html += `<svg viewBox="0 0 24 24"><path d="${ESTRELLA}" fill="var(--estrella-vacia)"/>${
        relleno === null ? "" : `<path d="${ESTRELLA}" fill="var(--estrella)"${relleno}/>`}</svg>`;
    }
    return `<div class="estrellas" role="img" aria-label="${decimal(valor)} estrellas">${html}</div>`;
  }

  function htmlCromo(lado, equipo) {
    return `
      <div class="jugador">${esc(nombreJugador(estado.partido.orden[lado]))}</div>
      ${escudo(equipo)}
      <h3 class="equipo">${esc(equipo.nombre)}</h3>
      <div class="liga">${esc(ligaEquipo(equipo.liga))}</div>
      ${estrellas(equipo.estrellas)}
      <div class="rating"><b>${equipo.rating}</b><small>rating</small></div>
      <button class="btn cambiar" type="button" data-cambiar="${lado}"><svg class="ic"><use href="#i-refresh"/></svg><span class="txt">Cambiar equipo</span></button>`;
  }

  function renderPartido() {
    const cromos = document.querySelectorAll(".cromo");
    const p = estado.partido;
    if (!p) {
      cromos.forEach((c) => { c.innerHTML = '<p class="vacio">Sin partido</p>'; });
      $("#diferencia").textContent = "";
      return;
    }
    const equipos = p.equipos.map((id) => sorteador.ficha(id));
    cromos.forEach((c, lado) => { c.innerHTML = htmlCromo(lado, equipos[lado]); });

    const dif = Math.abs(equipos[0].rating - equipos[1].rating);
    const max = sorteador.ajustes.maxDiferencia;
    const el = $("#diferencia");
    el.style.setProperty("--punto", dif <= max ? "var(--acento)" : dif <= max + 3 ? "var(--alerta)" : "var(--negativo)");
    el.innerHTML = dif <= max
      ? `Diferencia de rating <b>${dif}</b> de un máximo de ${max}`
      : `Diferencia de rating <b>${dif}</b>, por encima del máximo de ${max}`;
  }

  function avisar(texto) {
    const el = $("#aviso");
    el.hidden = !texto;
    el.querySelector("span").textContent = texto || "";
  }

  const avisoAjustado = () =>
    `Ningún rival quedaba a ${sorteador.ajustes.maxDiferencia} puntos o menos; se eligió el más cercano`;

  function renderHistorial() {
    const lista = $("#lista-historial");
    lista.innerHTML = estado.partidos.map((p) => {
      const lado = (i) => {
        const liga = separarLiga(p.equipos[i][0])[0];
        const nombre = nombreVisible(p.equipos[i][0]);
        return `<span class="lado"><span class="quien">${esc(p.jugadores[i])}</span>
          <span class="que" title="${esc(ligaEquipo(liga))}">${esc(nombre)}</span><span class="num">${p.equipos[i][1]}</span></span>`;
      };
      return `<li>${lado(0)}<span class="vs">vs</span>${lado(1)}</li>`;
    }).join("");
    $("#historial-vacio").hidden = estado.partidos.length > 0;
    $("#borrar-historial").hidden = estado.partidos.length === 0;
  }

  function registrarPartido() {
    const p = estado.partido;
    estado.partidos = [{
      jugadores: p.orden.map(nombreJugador),
      equipos: p.equipos.map((id) => [id, sorteador.equipos[id]]),
    }, ...estado.partidos].slice(0, MAX_PARTIDOS_GUARDADOS);
  }

  function renderAjustes() {
    const a = sorteador.ajustes;
    const todas = sorteador.ligasDisponibles();
    const activas = a.ligas.length ? a.ligas : todas;
    $("#ligas").innerHTML = todas.map((liga) => {
      const n = sorteador.nombres.filter((x) => separarLiga(x)[0] === liga).length;
      return `<button type="button" class="chip" data-liga="${esc(liga)}" aria-pressed="${activas.includes(liga)}"
        style="--color:${COLOR_LIGA[liga] || "#5e6b80"}"><i></i>${esc(nombreLiga(liga))}<span class="n">${n}</span></button>`;
    }).join("");

    const clubes = todas.filter((l) => l !== SELECCION);
    const mismo = (x, y) => x.length === y.length && x.every((v) => y.includes(v));
    const atajo = !a.ligas.length ? "todas" : mismo(a.ligas, [SELECCION]) ? "selecciones" : mismo(a.ligas, clubes) ? "clubes" : "";
    document.querySelectorAll("[data-atajo]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.atajo === atajo));

    $("#estrellas-min").value = a.estrellasMin;
    $("#estrellas-max").value = a.estrellasMax;
    $("#modo-elite").checked = a.modoElite;
    $("#por-nivel").checked = a.sorteoPorNivel;
    document.querySelectorAll(".contador").forEach((c) => {
      const valor = a[c.dataset.ajuste];
      c.querySelector("output").textContent = valor;
      c.querySelector('[data-delta="-1"]').disabled = valor <= +c.dataset.min;
      c.querySelector('[data-delta="1"]').disabled = valor >= +c.dataset.max;
    });
    renderConteo();
  }

  function renderConteo() {
    const disponibles = sorteador.equiposDisponibles().length;
    const total = sorteador.nombres.length;
    $("#conteo").textContent = `${total} equipos, ${disponibles} disponibles`;
    const faltan = disponibles < 2;
    $("#sortear").disabled = faltan || girando;
    document.querySelectorAll("[data-cambiar]").forEach((b) => { b.disabled = disponibles < 3 || girando; });
    if (faltan) avisar("Con estos ajustes quedan menos de 2 equipos; amplía las ligas o las estrellas");
    return disponibles;
  }

  // Ruleta: los nombres giran unos instantes antes de mostrar el resultado.
  function girar(lados, alTerminar) {
    const cromos = lados.map((l) => document.querySelector(`.cromo[data-lado="${l}"]`));
    if (sinMovimiento.matches) { alTerminar(); return; }
    girando = true;
    renderConteo();
    const pool = sorteador.equiposDisponibles();
    cromos.forEach((c) => c.classList.add("girando"));
    let vueltas = 0;
    const tic = setInterval(() => {
      cromos.forEach((c) => {
        const f = sorteador.ficha(pool[Math.floor(Math.random() * pool.length)]);
        c.querySelector(".equipo").textContent = f.nombre;
        c.querySelector(".liga").textContent = ligaEquipo(f.liga);
        c.querySelector(".rating b").textContent = f.rating;
      });
      if (++vueltas >= 9) {
        clearInterval(tic);
        girando = false;
        alTerminar();
        lados.forEach((l) => {
          const c = document.querySelector(`.cromo[data-lado="${l}"]`);
          c.classList.remove("revelado");
          void c.offsetWidth;
          c.classList.add("revelado");
        });
        renderConteo();
      }
    }, 70);
  }

  function sortear() {
    if (girando) return;
    let resultado;
    try {
      resultado = sorteador.sortearPartido([0, 1]);
    } catch (e) {
      if (e instanceof SinEquiposError) { avisar(e.message); return; }
      throw e;
    }
    const aplicar = () => {
      // Cada jugador conserva su lado (Jugador 1 a la izquierda); lo que se reparte al azar son los equipos.
      const equipos = [];
      resultado.jugadores.forEach((jugador, i) => { equipos[jugador] = resultado.equipos[i].id; });
      estado.partido = { orden: [0, 1], equipos };
      registrarPartido();
      guardar();
      renderPartido();
      renderHistorial();
      avisar(resultado.ajustado ? avisoAjustado() : "");
    };
    if (estado.partido) girar([0, 1], aplicar); else aplicar();
  }

  function cambiarEquipo(lado) {
    if (girando || !estado.partido) return;
    const p = estado.partido;
    let resultado;
    try {
      resultado = sorteador.resortearEquipo(p.equipos[lado], p.equipos[1 - lado]);
    } catch (e) {
      if (e instanceof SinEquiposError) { avisar(e.message); return; }
      throw e;
    }
    girar([lado], () => {
      p.equipos[lado] = resultado.equipo.id;
      registrarPartido();
      guardar();
      renderPartido();
      renderHistorial();
      avisar(resultado.ajustado ? avisoAjustado() : "");
    });
  }

  function cambiarAjustes(cambios) {
    Object.assign(sorteador.ajustes, cambios);
    if ("partidosSinRepetir" in cambios) {
      const tope = cambios.partidosSinRepetir * 2;
      sorteador.historial = tope ? sorteador.historial.slice(-tope) : [];
    }
    avisar("");
    guardar();
    renderAjustes();
    renderPartido();
  }

  function enlazar() {
    $("#sortear").addEventListener("click", sortear);
    $("#cancha").addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-cambiar]");
      if (b) cambiarEquipo(+b.dataset.cambiar);
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.code !== "Space" || ev.repeat || ev.target.closest("input, select, button, a, textarea")) return;
      ev.preventDefault();
      if (!$("#sortear").disabled) sortear();
    });

    [0, 1].forEach((i) => {
      const input = $(`#jugador-${i + 1}`);
      input.value = estado.jugadores[i] ?? "";
      input.placeholder = `Jugador ${i + 1}`;
      input.addEventListener("input", () => {
        estado.jugadores[i] = input.value;
        guardar();
        document.querySelectorAll(".cromo").forEach((c, lado) => {
          const el = c.querySelector(".jugador");
          if (el && estado.partido?.orden[lado] === i) el.textContent = nombreJugador(i);
        });
      });
    });

    $("#borrar-historial").addEventListener("click", () => {
      estado.partidos = [];
      guardar();
      renderHistorial();
    });

    const opciones = ESTRELLAS_DISPONIBLES.map((e) => `<option value="${e}">${decimal(e)}</option>`).join("");
    $("#estrellas-min").innerHTML = opciones;
    $("#estrellas-max").innerHTML = opciones;
    $("#estrellas-min").addEventListener("change", (ev) => {
      const v = +ev.target.value;
      cambiarAjustes({ estrellasMin: v, estrellasMax: Math.max(v, sorteador.ajustes.estrellasMax) });
    });
    $("#estrellas-max").addEventListener("change", (ev) => {
      const v = +ev.target.value;
      cambiarAjustes({ estrellasMax: v, estrellasMin: Math.min(v, sorteador.ajustes.estrellasMin) });
    });
    $("#modo-elite").addEventListener("change", (ev) => cambiarAjustes({ modoElite: ev.target.checked }));
    $("#por-nivel").addEventListener("change", (ev) => cambiarAjustes({ sorteoPorNivel: ev.target.checked }));

    document.querySelectorAll(".contador").forEach((c) => c.addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-delta]");
      if (!b) return;
      const clave = c.dataset.ajuste;
      const v = Math.min(+c.dataset.max, Math.max(+c.dataset.min, sorteador.ajustes[clave] + +b.dataset.delta));
      cambiarAjustes({ [clave]: v });
    }));

    $("#ligas").addEventListener("click", (ev) => {
      const b = ev.target.closest("[data-liga]");
      if (!b) return;
      const todas = sorteador.ligasDisponibles();
      const activas = new Set(sorteador.ajustes.ligas.length ? sorteador.ajustes.ligas : todas);
      if (activas.has(b.dataset.liga)) activas.delete(b.dataset.liga); else activas.add(b.dataset.liga);
      if (!activas.size) return;
      cambiarAjustes({ ligas: activas.size === todas.length ? [] : todas.filter((l) => activas.has(l)) });
    });
    document.querySelectorAll("[data-atajo]").forEach((b) => b.addEventListener("click", () => {
      const todas = sorteador.ligasDisponibles();
      const ligas = { todas: [], clubes: todas.filter((l) => l !== SELECCION), selecciones: [SELECCION] }[b.dataset.atajo];
      cambiarAjustes({ ligas });
    }));
    $("#restablecer").addEventListener("click", () =>
      cambiarAjustes({ ...AJUSTES_INICIALES, ligas: [] }));
  }

  async function iniciar() {
    let equipos;
    try {
      const r = await fetch("equipos.json");
      if (!r.ok) throw new Error(r.status);
      equipos = await r.json();
    } catch {
      $("#conteo").textContent = "No se pudieron cargar los equipos";
      $("#cancha").innerHTML = '<p class="vacio">No se pudo leer equipos.json. Abre la página desde un servidor (python3 -m http.server -d web)</p>';
      return;
    }
    // Opcionales: si faltan, se usan los escudos genéricos con el color de cada liga.
    const opcional = (ruta) => fetch(ruta).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
    [coloresEquipos, escudosLocales] = await Promise.all([opcional("colores.json"), opcional("escudos/indice.json")]);
    sorteador = new Sorteador(equipos, estado.ajustes);
    sorteador.historial = Array.isArray(estado.recientes) ? estado.recientes.filter((n) => n in equipos) : [];
    // Descarta un partido guardado si sus equipos ya no existen en los datos.
    if (estado.partido && !estado.partido.equipos?.every((id) => id in equipos)) estado.partido = null;
    estado.partidos = (estado.partidos || []).filter((p) => p.equipos?.every(([id]) => typeof id === "string"));

    enlazar();
    renderAjustes();
    renderHistorial();
    if (estado.partido) renderPartido(); else if (sorteador.equiposDisponibles().length >= 2) sortear(); else renderPartido();
  }

  iniciar();
}
