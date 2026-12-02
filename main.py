#!/usr/bin/env python3
import random
import json
import sys
from pathlib import Path
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List, Optional, Set, Tuple
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from pyfiglet import figlet_format
from rich.align import Align

# Constantes
EQUIPOS_FILE = 'all_random.json'
DIFERENCIA_RATING_MAX = 2
PARTIDOS_SIN_REPETIR = 3
JUGADORES_DEFAULT = ["Kevin", "Allan"]
RATING_ELITE_MIN = 80
PREFIJOS_LIGAS = (
    "Premier League", "La Liga", "Serie A", "Bundesliga",
    "Ligue 1", "Liga Argentina", "MLS",
)
# Aproximación de las estrellas de EA FC según el rating general: (rating mínimo, estrellas).
ESCALA_ESTRELLAS = ((82, 5.0), (78, 4.5), (74, 4.0), (70, 3.5), (66, 3.0), (0, 2.5))
ESTRELLAS_DISPONIBLES = tuple(sorted(e for _, e in ESCALA_ESTRELLAS))

console = Console()


def ruta_datos(nombre: str = EQUIPOS_FILE) -> Path:
    """
    Ubica el archivo de datos tanto en desarrollo como en el ejecutable de PyInstaller.

    En el ejecutable se prioriza un JSON junto al binario (para poder actualizarlo
    sin recompilar) y, si no existe, se usa la copia empaquetada.
    """
    if getattr(sys, "frozen", False):
        candidatos = [Path(sys.executable).resolve().parent / nombre]
        if hasattr(sys, "_MEIPASS"):
            candidatos.append(Path(sys._MEIPASS) / nombre)
    else:
        candidatos = [Path(__file__).resolve().parent / nombre]

    for candidato in candidatos:
        if candidato.exists():
            return candidato
    return candidatos[0]


def calcular_estrellas(rating: int) -> float:
    """Convierte un rating general en estrellas (de 2.5 a 5, en medias estrellas)."""
    for minimo, estrellas in ESCALA_ESTRELLAS:
        if rating >= minimo:
            return estrellas
    return ESCALA_ESTRELLAS[-1][1]


def formatear_estrellas(estrellas: float) -> str:
    """Representa las estrellas como texto, p. ej. 4.5 -> '★★★★½'."""
    completas = int(estrellas)
    return "★" * completas + ("½" if estrellas - completas else "")


def separar_liga(nombre: str) -> Tuple[str, str]:
    """Separa 'Premier League Arsenal' en ('Premier League', 'Arsenal'); las selecciones no tienen liga."""
    for prefijo in PREFIJOS_LIGAS:
        if nombre.startswith(prefijo + " "):
            return prefijo, nombre[len(prefijo) + 1:]
    return "Selección", nombre


def es_seleccion(nombre: str) -> bool:
    return separar_liga(nombre)[0] == "Selección"


@dataclass
class Partido:
    """Partido sorteado: equipos[i] (nombre, rating) corresponde a jugadores[i]."""
    jugadores: List[str]
    equipos: List[Tuple[str, int]]


class GestorEquipos:
    """Clase para gestionar la selección y validación de equipos."""
    
    def __init__(self, archivo_equipos: str = None, equipos: Optional[Dict[str, int]] = None):
        """
        Inicializa el gestor de equipos.
        
        Args:
            archivo_equipos: Ruta al archivo JSON con los equipos (por defecto se busca junto al programa)
            equipos: Diccionario {equipo: rating} para usar en lugar del archivo
        """
        if equipos is None:
            equipos = self._cargar_equipos(archivo_equipos or ruta_datos())
        self.equipos = equipos
        self.equipos_keys = list(self.equipos.keys())
        self.modo_elite = False
        self.sorteo_por_nivel = True
        self.max_diferencia = DIFERENCIA_RATING_MAX
        self.ligas: Set[str] = set()
        self.estrellas_min = ESTRELLAS_DISPONIBLES[0]
        self.estrellas_max = ESTRELLAS_DISPONIBLES[-1]
        self.historial: Deque[str] = deque(maxlen=PARTIDOS_SIN_REPETIR * 2)
    
    def _cargar_equipos(self, archivo) -> Dict[str, int]:
        """Carga los equipos desde el archivo JSON."""
        try:
            with open(archivo, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            console.print(f"[bold red]Error al cargar equipos: {e}[/bold red]")
            return {}
    
    def alternar_modo_elite(self) -> bool:
        """Alterna el modo elite y retorna el estado actual."""
        self.modo_elite = not self.modo_elite
        return self.modo_elite
    
    def alternar_sorteo_por_nivel(self) -> bool:
        """Alterna el sorteo por nivel de estrellas y retorna el estado actual."""
        self.sorteo_por_nivel = not self.sorteo_por_nivel
        return self.sorteo_por_nivel
    
    @property
    def partidos_sin_repetir(self) -> int:
        return self.historial.maxlen // 2
    
    def configurar_partidos_sin_repetir(self, partidos: int) -> None:
        """Cambia cuántos partidos recientes se recuerdan para no repetir equipos (0 = desactivado)."""
        self.historial = deque(self.historial, maxlen=partidos * 2)
    
    def ligas_disponibles(self) -> List[str]:
        """Ligas presentes en los datos; las selecciones aparecen como 'Selección'."""
        return sorted({separar_liga(eq)[0] for eq in self.equipos_keys})
    
    def restablecer_filtros(self) -> None:
        self.ligas = set()
        self.estrellas_min = ESTRELLAS_DISPONIBLES[0]
        self.estrellas_max = ESTRELLAS_DISPONIBLES[-1]
    
    def describir_filtros(self) -> str:
        """Resumen corto de los filtros activos."""
        if not self.ligas:
            ligas = "Todas las ligas"
        elif self.ligas == {"Selección"}:
            ligas = "Solo selecciones"
        elif self.ligas == set(self.ligas_disponibles()) - {"Selección"}:
            ligas = "Solo clubes"
        else:
            ligas = ", ".join(sorted(self.ligas))
        return f"{ligas} · {self.estrellas_min:g}★ a {self.estrellas_max:g}★"
    
    def _cumple_filtros(self, equipo: str) -> bool:
        rating = self.equipos[equipo]
        if self.modo_elite and rating < RATING_ELITE_MIN:
            return False
        if self.ligas and separar_liga(equipo)[0] not in self.ligas:
            return False
        return self.estrellas_min <= calcular_estrellas(rating) <= self.estrellas_max
    
    def obtener_equipos_disponibles(self) -> List[str]:
        """Retorna la lista de equipos disponibles según los filtros y el modo activo."""
        return [eq for eq in self.equipos_keys if self._cumple_filtros(eq)]
    
    def _elegir_primer_equipo(self, equipos_disponibles: List[str]) -> str:
        """
        Elige el primer equipo.

        Con el sorteo por nivel se elige primero un nivel de estrellas al azar y después
        un equipo de ese nivel, para que los niveles con muchos equipos no dominen.
        """
        if not self.sorteo_por_nivel:
            return random.choice(equipos_disponibles)
        
        niveles: Dict[float, List[str]] = {}
        for equipo in equipos_disponibles:
            niveles.setdefault(calcular_estrellas(self.equipos[equipo]), []).append(equipo)
        nivel = random.choice(list(niveles))
        return random.choice(niveles[nivel])
    
    def _elegir_rival(self, rating: int, preferidos: List[str], todos: List[str]) -> str:
        """
        Elige un equipo con rating cercano. Prioriza los equipos no usados recientemente,
        pero el equilibrio de rating pesa más que evitar una repetición.
        """
        for grupo in (preferidos, todos):
            candidatos = [eq for eq in grupo if abs(self.equipos[eq] - rating) <= self.max_diferencia]
            if candidatos:
                return random.choice(candidatos)
        
        console.print(f"[yellow]No se encontró equipo con diferencia ≤{self.max_diferencia}. Buscando alternativa...[/yellow]")
        return min(preferidos or todos, key=lambda eq: abs(self.equipos[eq] - rating))
    
    def _registrar(self, *equipos: str) -> None:
        self.historial.extend(equipos)
    
    def seleccionar_equipos_balanceados(self) -> Tuple[Tuple[str, int], Tuple[str, int]]:
        """
        Selecciona dos equipos con ratings similares.
            
        Returns:
            Tupla con ((equipo1, rating1), (equipo2, rating2))
        """
        equipos_disponibles = self.obtener_equipos_disponibles()
        
        if len(equipos_disponibles) < 2:
            raise ValueError("Los filtros actuales dejan menos de 2 equipos disponibles")
        
        no_recientes = [eq for eq in equipos_disponibles if eq not in self.historial]
        if len(no_recientes) < 2:
            no_recientes = equipos_disponibles
        
        equipo_1 = self._elegir_primer_equipo(no_recientes)
        equipo_2 = self._elegir_rival(
            self.equipos[equipo_1],
            [eq for eq in no_recientes if eq != equipo_1],
            [eq for eq in equipos_disponibles if eq != equipo_1],
        )
        self._registrar(equipo_1, equipo_2)
        return (equipo_1, self.equipos[equipo_1]), (equipo_2, self.equipos[equipo_2])
    
    def resortear_equipo(self, actual: str, rival: str) -> Tuple[str, int]:
        """
        Sustituye 'actual' por otro equipo con rating cercano al del rival, que se mantiene.

        Returns:
            (equipo nuevo, rating)
        """
        equipos_disponibles = [
            eq for eq in self.obtener_equipos_disponibles() if eq not in (actual, rival)
        ]
        if not equipos_disponibles:
            raise ValueError("No hay otro equipo disponible con los filtros actuales")
        
        no_recientes = [eq for eq in equipos_disponibles if eq not in self.historial]
        nuevo = self._elegir_rival(self.equipos[rival], no_recientes, equipos_disponibles)
        self._registrar(nuevo)
        return nuevo, self.equipos[nuevo]


class InterfazPartido:
    """Clase para manejar la interfaz visual del partido."""
    
    @staticmethod
    def mostrar_contrincantes(jugador1: str, jugador2: str) -> None:
        """Muestra los jugadores que se enfrentarán."""
        console.print("\n" * 2)
        console.rule("[bold red]🔥 SELECCIÓN DE CONTRINCANTES 🔥")
        
        texto_jugadores = f"{jugador1.upper()} vs {jugador2.upper()}"
        ascii_text = figlet_format(texto_jugadores, font="slant", width=console.width)
        styled_text = Text(ascii_text, style="bold green")
        console.print(Align.center(styled_text))
    
    @staticmethod
    def _tarjeta_equipo(equipo: str, rating: int, jugador: str, color: str) -> Panel:
        """Crea la tarjeta visual de un equipo."""
        liga, nombre = separar_liga(equipo)
        contenido = Text(justify="center")
        contenido.append(f"{nombre.upper()}\n", style="bold white")
        contenido.append(f"{liga}\n\n", style="dim italic")
        contenido.append(f"{formatear_estrellas(calcular_estrellas(rating))}\n", style="bold yellow")
        contenido.append(f"Rating {rating}", style="bold cyan")
        return Panel(
            contenido,
            title=f"[bold]{jugador}[/bold]",
            border_style=color,
            width=34,
            padding=(1, 2),
        )
    
    @staticmethod
    def mostrar_equipos(
        equipo1: str, 
        rating1: int, 
        equipo2: str, 
        rating2: int,
        jugador1: str = "",
        jugador2: str = "",
        max_diferencia: int = DIFERENCIA_RATING_MAX,
    ) -> None:
        """Muestra los equipos, su liga, estrellas y ratings."""
        console.rule("[bold green]🏟️  EQUIPOS A JUGAR  🏟️")
        console.print()
        
        duelo = Table.grid(padding=(0, 2))
        duelo.add_column(vertical="middle")
        duelo.add_column(vertical="middle", justify="center")
        duelo.add_column(vertical="middle")
        duelo.add_row(
            InterfazPartido._tarjeta_equipo(equipo1, rating1, jugador1, "green"),
            Text("VS", style="bold red"),
            InterfazPartido._tarjeta_equipo(equipo2, rating2, jugador2, "blue"),
        )
        console.print(Align.center(duelo))
        console.print()
        
        # Mostrar diferencia de rating
        diferencia = abs(rating1 - rating2)
        color = "green" if diferencia <= max_diferencia else "yellow" if diferencia <= max_diferencia + 3 else "red"
        console.print(
            Align.center(f"[{color}]Diferencia de rating: {diferencia}[/{color}]")
        )
        
        console.rule("[bold cyan]⚽️  ¡PARTIDO ESTELAR DEL DÍA! ⚽️")
        console.print("\n" * 2)


class GestorJugadores:
    """Clase para gestionar la selección de jugadores."""
    
    def __init__(self):
        self.jugadores_actuales: List[str] = []
    
    def solicitar_jugadores(self) -> List[str]:
        """
        Solicita los nombres de los jugadores.
        
        Returns:
            Lista con los nombres de los jugadores
        """
        console.print("\n[bold cyan]Configuración de Jugadores[/bold cyan]")
        
        usar_default = console.input(
            f"¿Usar jugadores por defecto ({', '.join(JUGADORES_DEFAULT)})? \\[y/n]: "
        ).strip().lower()
        
        if usar_default == 'y':
            self.jugadores_actuales = JUGADORES_DEFAULT.copy()
        else:
            usar_genericos = console.input(
                "¿Usar nombres genéricos (Player 1, Player 2)? \\[y/n]: "
            ).strip().lower()
            
            if usar_genericos == 'y':
                self.jugadores_actuales = ["Player 1", "Player 2"]
            else:
                self.jugadores_actuales = self._solicitar_nombres_personalizados()
        
        return self.jugadores_actuales
    
    def _solicitar_nombres_personalizados(self) -> List[str]:
        """Solicita nombres personalizados para los jugadores."""
        jugadores = []
        for i in range(1, 3):
            while True:
                nombre = console.input(f"Nombre del Jugador {i}: ").strip()
                if nombre:
                    jugadores.append(nombre)
                    break
                console.print("[red]El nombre no puede estar vacío[/red]")
        return jugadores
    
    def obtener_jugadores(self) -> List[str]:
        """Retorna los jugadores actuales o solicita nuevos si no hay."""
        if not self.jugadores_actuales:
            return self.solicitar_jugadores()
        return self.jugadores_actuales


def generar_partido(gestor_equipos: GestorEquipos, jugadores: List[str]) -> Optional[Partido]:
    """
    Genera y muestra un partido entre dos jugadores.
    
    Args:
        gestor_equipos: Gestor de equipos
        jugadores: Lista con los nombres de los jugadores

    Returns:
        El partido generado, o None si no se pudo generar
    """
    try:
        # Mostrar modo activo
        if gestor_equipos.modo_elite:
            console.print(f"\n[bold magenta]🏆 MODO ELITE ACTIVADO - Solo equipos {RATING_ELITE_MIN}+ 🏆[/bold magenta]\n")
        
        # Seleccionar equipos balanceados
        equipo_a, equipo_b = gestor_equipos.seleccionar_equipos_balanceados()
        
        # Asignar equipos aleatoriamente a los jugadores
        partido = Partido(jugadores=random.sample(jugadores, 2), equipos=[equipo_a, equipo_b])
        
        # Mostrar interfaz
        InterfazPartido.mostrar_contrincantes(*partido.jugadores)
        mostrar_equipos_partido(partido, gestor_equipos.max_diferencia)
        return partido

    except ValueError as e:
        console.print(f"[bold red]Error al generar partido: {e}[/bold red]")
        return None


def mostrar_equipos_partido(partido: Partido, max_diferencia: int = DIFERENCIA_RATING_MAX) -> None:
    (equipo1, rating1), (equipo2, rating2) = partido.equipos
    InterfazPartido.mostrar_equipos(
        equipo1, rating1, equipo2, rating2, partido.jugadores[0], partido.jugadores[1], max_diferencia
    )


def resortear_un_equipo(gestor_equipos: GestorEquipos, partido: Optional[Partido]) -> None:
    """Pregunta qué equipo cambiar y lo sustituye manteniendo el del rival."""
    if partido is None:
        console.print("[yellow]Primero genera un partido.[/yellow]")
        return
    
    console.print("\n[bold cyan]¿Qué equipo quieres cambiar?[/bold cyan]")
    for i, (jugador, (equipo, rating)) in enumerate(zip(partido.jugadores, partido.equipos), start=1):
        console.print(f"  [bold cyan]{i}[/bold cyan]  {jugador}: {separar_liga(equipo)[1]} ({rating})")
    eleccion = console.input("Jugador \\[1-2]: ").strip()
    if eleccion not in ('1', '2'):
        console.print("[red]Opción inválida.[/red]")
        return
    
    indice = int(eleccion) - 1
    actual = partido.equipos[indice][0]
    rival = partido.equipos[1 - indice][0]
    try:
        partido.equipos[indice] = gestor_equipos.resortear_equipo(actual, rival)
    except ValueError as e:
        console.print(f"[bold red]{e}[/bold red]")
        return
    
    console.print(f"\n🔄 Nuevo equipo para [bold]{partido.jugadores[indice]}[/bold]")
    mostrar_equipos_partido(partido, gestor_equipos.max_diferencia)


def pedir_entero(mensaje: str, minimo: int, maximo: int) -> Optional[int]:
    """Pide un entero en [minimo, maximo]; devuelve None si la entrada es inválida."""
    valor = console.input(f"{mensaje} \\[{minimo}-{maximo}]: ").strip()
    if valor.isdigit() and minimo <= int(valor) <= maximo:
        return int(valor)
    console.print("[red]Valor inválido, no se aplicaron cambios.[/red]")
    return None


def _nombre_liga(liga: str) -> str:
    return "Selecciones" if liga == "Selección" else liga


def configurar_ligas(gestor_equipos: GestorEquipos) -> None:
    ligas = gestor_equipos.ligas_disponibles()
    console.print("\n[bold cyan]Ligas disponibles[/bold cyan]")
    for i, liga in enumerate(ligas, start=1):
        marca = "[green]✔[/green]" if liga in gestor_equipos.ligas else " "
        console.print(f"  {marca} [bold cyan]{i}[/bold cyan]  {_nombre_liga(liga)}")
    console.print("[dim]Escribe los números separados por comas (p. ej. 1,3), "
                  "'c' = solo clubes, 's' = solo selecciones, Enter = todas[/dim]")
    
    entrada = console.input("Ligas: ").strip().lower()
    if not entrada:
        gestor_equipos.ligas = set()
    elif entrada == 'c':
        gestor_equipos.ligas = set(ligas) - {"Selección"}
    elif entrada == 's':
        gestor_equipos.ligas = {"Selección"}
    else:
        partes = [p.strip() for p in entrada.split(',')]
        if not all(p.isdigit() and 1 <= int(p) <= len(ligas) for p in partes):
            console.print("[red]Selección inválida, no se aplicaron cambios.[/red]")
            return
        gestor_equipos.ligas = {ligas[int(p) - 1] for p in partes}


def configurar_estrellas(gestor_equipos: GestorEquipos) -> None:
    opciones = ", ".join(f"{e:g}" for e in ESTRELLAS_DISPONIBLES)
    console.print(f"\n[dim]Valores posibles: {opciones}[/dim]")
    try:
        minimo = float(console.input("Estrellas mínimas: ").strip().replace(',', '.'))
        maximo = float(console.input("Estrellas máximas: ").strip().replace(',', '.'))
    except ValueError:
        console.print("[red]Valor inválido, no se aplicaron cambios.[/red]")
        return
    if minimo not in ESTRELLAS_DISPONIBLES or maximo not in ESTRELLAS_DISPONIBLES or minimo > maximo:
        console.print("[red]Rango inválido, no se aplicaron cambios.[/red]")
        return
    gestor_equipos.estrellas_min, gestor_equipos.estrellas_max = minimo, maximo


def menu_filtros(gestor_equipos: GestorEquipos) -> None:
    """Submenú para filtrar los equipos por liga y estrellas."""
    while True:
        disponibles = len(gestor_equipos.obtener_equipos_disponibles())
        color = "green" if disponibles >= 2 else "red"
        tabla = Table.grid(padding=(0, 2))
        tabla.add_column(style="bold cyan", justify="right")
        tabla.add_column()
        tabla.add_column(style="yellow")
        ligas = ", ".join(_nombre_liga(l) for l in sorted(gestor_equipos.ligas)) or "Todas"
        tabla.add_row("1", "Ligas", ligas)
        tabla.add_row("2", "Estrellas", f"{gestor_equipos.estrellas_min:g}★ a {gestor_equipos.estrellas_max:g}★")
        tabla.add_row("3", "Restablecer filtros", "")
        tabla.add_row("0", "Volver", "")
        console.print()
        console.print(Panel(
            tabla,
            title="[bold]Filtros de equipos[/bold]",
            subtitle=f"[{color}]{disponibles} equipos disponibles[/{color}]",
            border_style="magenta",
            expand=False,
        ))
        
        opcion = console.input("Seleccione una opción: ").strip().lower()
        if opcion == '1':
            configurar_ligas(gestor_equipos)
        elif opcion == '2':
            configurar_estrellas(gestor_equipos)
        elif opcion == '3':
            gestor_equipos.restablecer_filtros()
        elif opcion in ('0', 'q', ''):
            if disponibles < 2:
                console.print("[yellow]⚠ Con estos filtros no se puede generar un partido (menos de 2 equipos).[/yellow]")
            return
        else:
            console.print("[red]Opción inválida. Intente de nuevo.[/red]")


def _estado(activo: bool) -> str:
    return "[bold green]ON[/bold green]" if activo else "[dim]OFF[/dim]"


def mostrar_menu(gestor_equipos: GestorEquipos) -> None:
    """Muestra el menú de opciones con el estado de cada modo."""
    sin_repetir = gestor_equipos.partidos_sin_repetir
    tabla = Table.grid(padding=(0, 2))
    tabla.add_column(style="bold cyan", justify="right")
    tabla.add_column()
    tabla.add_column(justify="right")
    tabla.add_row("1", "Generar nuevo partido (mismos jugadores)", "")
    tabla.add_row("2", "Volver a sortear el equipo de un jugador", "")
    tabla.add_row("3", "Cambiar jugadores", "")
    tabla.add_row("4", "Filtros de equipos", f"[yellow]{gestor_equipos.describir_filtros()}[/yellow]")
    tabla.add_row("5", f"Modo Elite (solo equipos {RATING_ELITE_MIN}+)", _estado(gestor_equipos.modo_elite))
    tabla.add_row("6", "Sorteo por nivel de estrellas", _estado(gestor_equipos.sorteo_por_nivel))
    tabla.add_row("7", "Diferencia máxima de rating", f"[yellow]{gestor_equipos.max_diferencia}[/yellow]")
    tabla.add_row(
        "8", "No repetir equipos recientes",
        f"[yellow]{sin_repetir} partidos[/yellow]" if sin_repetir else _estado(False),
    )
    tabla.add_row("0", "Salir", "")
    console.print()
    console.print(Panel(
        tabla,
        title="[bold]Opciones[/bold]",
        subtitle=f"[dim]{len(gestor_equipos.obtener_equipos_disponibles())} equipos disponibles[/dim]",
        border_style="cyan",
        expand=False,
    ))


def menu_principal() -> None:
    """Función principal que maneja el menú del programa."""
    console.print(Panel(
        Align.center("[bold green]⚽️  GENERADOR DE PARTIDOS FC 26  ⚽️[/bold green]"),
        border_style="green",
    ))
    
    # Inicializar gestores
    gestor_equipos = GestorEquipos()
    gestor_jugadores = GestorJugadores()
    
    if not gestor_equipos.equipos:
        console.print("[bold red]No se pudieron cargar los equipos. Saliendo...[/bold red]")
        return
    
    total = len(gestor_equipos.equipos)
    selecciones = sum(1 for eq in gestor_equipos.equipos if es_seleccion(eq))
    console.print(
        f"[dim]{total} equipos cargados: {total - selecciones} clubes y {selecciones} selecciones[/dim]"
    )
    
    # Primera configuración de jugadores
    jugadores = gestor_jugadores.solicitar_jugadores()
    
    # Generar primer partido
    partido = generar_partido(gestor_equipos, jugadores)
    
    # Bucle principal
    while True:
        mostrar_menu(gestor_equipos)
        
        opcion = console.input("\nSeleccione una opción [0-8]: ").strip().lower()
        
        if opcion == '1':
            partido = generar_partido(gestor_equipos, gestor_jugadores.obtener_jugadores()) or partido
        elif opcion == '2':
            resortear_un_equipo(gestor_equipos, partido)
        elif opcion == '3':
            jugadores = gestor_jugadores.solicitar_jugadores()
            partido = generar_partido(gestor_equipos, jugadores) or partido
        elif opcion == '4':
            menu_filtros(gestor_equipos)
        elif opcion == '5':
            nuevo_estado = gestor_equipos.alternar_modo_elite()
            estado_texto = "[bold magenta]ACTIVADO[/bold magenta]" if nuevo_estado else "[bold white]DESACTIVADO[/bold white]"
            console.print(f"\n🏆 Modo Elite {estado_texto}")
            if nuevo_estado:
                equipos_elite = gestor_equipos.obtener_equipos_disponibles()
                console.print(f"[cyan]Equipos disponibles en modo elite: {len(equipos_elite)}[/cyan]")
        elif opcion == '6':
            nuevo_estado = gestor_equipos.alternar_sorteo_por_nivel()
            if nuevo_estado:
                console.print("\n⭐ Sorteo por nivel [bold green]ACTIVADO[/bold green]: todos los niveles de estrellas tienen la misma probabilidad")
            else:
                console.print("\n🎲 Sorteo por nivel [bold white]DESACTIVADO[/bold white]: todos los equipos tienen la misma probabilidad")
        elif opcion == '7':
            valor = pedir_entero("Diferencia máxima de rating entre equipos", 0, 20)
            if valor is not None:
                gestor_equipos.max_diferencia = valor
        elif opcion == '8':
            valor = pedir_entero("¿Cuántos partidos recientes recordar? (0 = desactivado)", 0, 20)
            if valor is not None:
                gestor_equipos.configurar_partidos_sin_repetir(valor)
        elif opcion in ('0', 'q'):
            console.print("\n[bold green]¡Hasta luego! ⚽️[/bold green]\n")
            break
        else:
            console.print("[red]Opción inválida. Intente de nuevo.[/red]")


if __name__ == "__main__":
    menu_principal()
