import pygame
import os
import sys
import heapq
import random
import time
import math
import homescreen
import button
from collections import deque
from enum import Enum
from typing import List, Tuple, Set, Optional, Dict

# Import mode-specific modules
import mode_explore
import mode_dynamic
import mode_multi_goal
import mode_ai_duel
import mode_level

skip_main_menu = False

# Initialize Pygame
pygame.init()

# ============================================================================
# CONSTANTS & CONFIGURATION
# ============================================================================

WINDOW_WIDTH = 1380
WINDOW_HEIGHT = 800
GRID_ROWS = 24  # Number of rows (24 * 32 = 768px, leaves 32px for padding)
GRID_COLS = 30  # Number of columns (30 * 32 = 960px = 70% of width)
CELL_SIZE = 32
GRID_TOP_PADDING = 8  # Top padding for game board
GRID_LEFT_PADDING = 10  # Left padding for game board
SIDEBAR_SPACING = 0  # No spacing needed with new layout
SIDEBAR_RIGHT_PADDING = 10  # Right padding for side panel
GAME_BOARD_WIDTH = GRID_COLS * CELL_SIZE + GRID_LEFT_PADDING * 2  # 960px + padding
INFO_PANEL_WIDTH = WINDOW_WIDTH - GAME_BOARD_WIDTH  # Remaining space for side panel

# Enhanced Color Palette
DARK_BG = (15, 15, 25)
LIGHT_BG = (28, 30, 45)
CARD_BG = (40, 43, 62)
ACCENT = (34, 197, 94)
ACCENT_LIGHT = (102, 255, 153)
ACCENT_DARK = (16, 137, 64)
SUCCESS = (34, 197, 94)
WARNING = (251, 191, 36)
DANGER = (239, 68, 68)
INFO = (59, 130, 246)
TEXT_WHITE = (241, 245, 249)
TEXT_GRAY = (148, 163, 184)
TEXT_DARK = (100, 116, 139)

# ============================================================================
# GLOBAL LOADERS
# ============================================================================

def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and PyInstaller exe."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # Running as script, use current directory
        base_path = os.path.abspath(os.path.dirname(__file__))
    return os.path.join(base_path, relative_path)


_loading_font_cache: Dict[int, pygame.font.Font] = {}


def _get_loading_font(size: int) -> pygame.font.Font:
    """Retrieve cached font for loading overlay."""
    if size not in _loading_font_cache:
        try:
            font_path = resource_path(os.path.join('assets', 'font.ttf'))
            _loading_font_cache[size] = pygame.font.Font(font_path, size)
        except Exception:
            _loading_font_cache[size] = pygame.font.SysFont("freesansbold", size)
    return _loading_font_cache[size]


def render_loading_overlay(screen: pygame.Surface, anim_time: float, label_text: str = "MazeRunner X"):
    """Draw dotted circle loader with MazeRunner branding."""
    screen.fill((0, 0, 0))
    center_x = screen.get_width() // 2
    center_y = screen.get_height() // 2
    dot_count = 12
    radius = int(min(screen.get_width(), screen.get_height()) * 0.18)
    base_size = max(8, radius // 7)
    time_offset = anim_time * 4.0
    palette = [
        ACCENT,
        ACCENT_LIGHT,
        ACCENT_DARK,
        INFO,
        WARNING,
        (80, 90, 140)
    ]

    for i in range(dot_count):
        angle = (2 * math.pi / dot_count) * i + time_offset
        x = center_x + math.cos(angle) * radius
        y = center_y + math.sin(angle) * radius
        intensity = (math.sin(angle + time_offset) + 1) / 2
        size = base_size + int(base_size * 0.6 * intensity)
        color = palette[i % len(palette)]
        alpha = int(140 + 115 * intensity)

        dot_surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        pygame.draw.circle(dot_surface, (*color, alpha), (size, size), size)
        pygame.draw.circle(dot_surface, (255, 255, 255, int(alpha * 0.4)), (size, size), max(2, size // 2))
        screen.blit(dot_surface, (x - size, y - size), special_flags=pygame.BLEND_PREMULTIPLIED)

    label_font = _get_loading_font(44)
    label = label_font.render(label_text, True, ACCENT_LIGHT)
    label_rect = label.get_rect(center=(center_x, center_y + radius + 70))
    screen.blit(label, label_rect)


def play_loading_transition(screen: pygame.Surface, duration: float = 1.0, label_text: str = "MazeRunner X"):
    """Block execution briefly while showing animated loader."""
    clock = pygame.time.Clock()
    anim_time = 0.0
    end_time = time.time() + max(0.2, duration)

    while time.time() < end_time:
        dt = clock.tick(60) / 1000.0
        anim_time += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        render_loading_overlay(screen, anim_time, label_text)
        pygame.display.flip()

current_fullscreen = False
current_window_size = (WINDOW_WIDTH, WINDOW_HEIGHT)

# Terrain colors with better contrast
TERRAIN_COLORS = {
    "GRASS": (34, 197, 94),
    "GRASS_DARK": (22, 163, 74),
    "WATER": (59, 130, 246),
    "WATER_DARK": (37, 99, 235),
    "MUD": (180, 83, 9),
    "MUD_DARK": (154, 52, 18),
    "LAVA": (239, 68, 68),
    "LAVA_DARK": (220, 38, 38),
    "START": (251, 191, 36),
    "GOAL": (236, 72, 153),
    "CHECKPOINT": (168, 85, 247),
    "PATH": (99, 102, 241),
    "EXPLORED": (59, 130, 246),
    "FRONTIER": (139, 92, 246),
}

# ============================================================================
# ENUMS & DATA STRUCTURES
# ============================================================================

class TerrainType(Enum):
    GRASS = 1
    WATER = 3
    MUD = 5
    LAVA = float('inf')
    START = 0
    GOAL = 0
    CHECKPOINT = 0

class GameMode(Enum):
    EXPLORE = "explore"
    DYNAMIC = "dynamic"
    MULTI_GOAL = "multi_goal"
    AI_DUEL = "ai_duel"
    LEVEL = "level"

class Algorithm(Enum):
    DIJKSTRA = "dijkstra"
    ASTAR_MANHATTAN = "astar_manhattan"
    ASTAR_EUCLIDEAN = "astar_euclidean"
    BIDIRECTIONAL = "bidirectional"
    MULTI_GOAL = "multi_goal"

# ============================================================================
# UTILITY CLASSES
# ============================================================================

class PathfindingResult:
    """Container for pathfinding algorithm results"""
    def __init__(self, path: List[Tuple[int, int]], cost: float, nodes_explored: int, 
                 computation_time: float, heuristic_values: Optional[Dict] = None):
        self.path = path
        self.cost = cost
        self.nodes_explored = nodes_explored
        self.computation_time = computation_time
        self.heuristic_values = heuristic_values or {}

class AnimationManager:
    """Manages smooth animations and transitions"""
    def __init__(self):
        self.time = 0
        self.pulse_phase = 0
        
    def update(self, dt: float):
        self.time += dt
        self.pulse_phase = (math.sin(self.time * 2) + 1) / 2
        
    def pulse(self, min_val: float = 0.8, max_val: float = 1.0) -> float:
        return min_val + (max_val - min_val) * self.pulse_phase
        
    def wave(self, frequency: float = 1.0) -> float:
        return (math.sin(self.time * frequency) + 1) / 2

# ============================================================================
# MAIN GAME CLASS
# ============================================================================



class MazeRunner:
    def __init__(self, selected_mode: str = "explore", duel_variant: str = "normal"):
        global current_fullscreen, current_window_size
        desired_width, desired_height = current_window_size
        desired_width = max(WINDOW_WIDTH, desired_width)
        desired_height = max(WINDOW_HEIGHT, desired_height)
        if current_fullscreen:
            self.display_surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.display_surface = pygame.display.set_mode((desired_width, desired_height), pygame.RESIZABLE)
        self.screen = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT)).convert()
        self.fullscreen = current_fullscreen
        self.windowed_size = (desired_width, desired_height)
        current_window_size = self.windowed_size
        current_fullscreen = self.fullscreen
        pygame.display.set_caption("MazeRunner X - Intelligent Pathfinding")
        self.clock = pygame.time.Clock()
        self.homescreen = homescreen.HomeScreen(self.display_surface)
        normalized_mode = selected_mode or "explore"
        variant = duel_variant or "normal"
        if isinstance(normalized_mode, str) and normalized_mode.startswith("ai_duel"):
            if normalized_mode.endswith("_blind"):
                variant = "blind"
            elif normalized_mode.endswith("_normal"):
                variant = "normal"
            normalized_mode = "ai_duel"

        if normalized_mode == "explore":
            self.mode = GameMode.EXPLORE
        elif normalized_mode == "dynamic":
            self.mode = GameMode.DYNAMIC
        elif normalized_mode == "multi_goal":
            self.mode = GameMode.MULTI_GOAL
        elif normalized_mode == "ai_duel":
            self.mode = GameMode.AI_DUEL
        elif normalized_mode == "level":
            self.mode = GameMode.LEVEL
        else:
            self.mode = GameMode.EXPLORE
        
        # Level Mode specific variables
        self.current_level = 1  # 1=Easy, 2=Medium, 3=Hard
        self.level_completed = False
        self.level_grid_size = 25  # Start with Easy (25x25)
        self.level_cell_size = 32  # Will be calculated based on grid size
        
        # Level-specific token requirements
        self.level_token_counts = {1: 0, 2: 10, 3: 15}  # Easy: 0, Medium: 10, Hard: 15
        
        # Level instruction message system
        self.level_instruction_active = False
        self.level_instruction_text = ""
        self.level_instruction_subtext = ""
        
        # Hard mode dynamic terrain
        self.hard_mode_terrain_timer = 0
        self.hard_mode_terrain_interval = 90  # frames (1.5 seconds at 60fps)
        self.hard_mode_wall_timer = 0
        self.hard_mode_wall_interval = 30  # frames (0.5 seconds at 60fps)
        
        # Level announcement system
        self.level_announcement_active = False
        self.level_announcement_start_time = None
        self.level_announcement_duration = 2.0  # 2 seconds to show level name
        self.level_announcement_text = ""
        
        # Level countdown (after announcement, before gameplay)
        self.level_countdown_active = False
        self.level_countdown_start_time = None
        self.level_countdown_duration = 4.0  # 3, 2, 1, Go
        self.level_countdown_phase = None

        # Initialize fonts
        self._init_fonts()
        # Load or generate background
        try:
            bg_path = resource_path(os.path.join('assets', 'background.png'))
            if os.path.exists(bg_path):
                bg_image = pygame.image.load(bg_path).convert()
                self.background = pygame.transform.smoothscale(bg_image, (WINDOW_WIDTH, WINDOW_HEIGHT))
            else:
                self.background = self._create_placeholder_background()
        except Exception:
            self.background = self._create_placeholder_background()
        # Return-to-menu control
        self.return_to_menu = False
        
        # Game state - use dynamic grid size for Level Mode
        if self.mode == GameMode.LEVEL:
            grid_rows = self.level_grid_size
            grid_cols = self.level_grid_size
            # Calculate cell size to fit in viewport (max 768px height)
            self.level_cell_size = min(32, 768 // self.level_grid_size)
        else:
            grid_rows = GRID_ROWS
            grid_cols = GRID_COLS
        
        self.grid = [[TerrainType.GRASS for _ in range(grid_cols)] for _ in range(grid_rows)]
        self.start = (1, 1)
        self.goal = (grid_rows - 2, grid_cols - 2)
        self.player_pos = list(self.start)
        self.ai_pos = list(self.start)
        self.checkpoints = []
        self.visited_checkpoints = set()
        self.ai_visited_checkpoints = set()  # Track AI's visited checkpoints for AI Duel mode
        
        # Path tracking
        self.player_path = [tuple(self.player_pos)]
        self.player_trail = [tuple(self.player_pos)]
        self.player_cost = 0
        self.player_direction = (0, 1)  # Track player direction for Pacman facing (dx, dy)
        self.ai_path = []
        self.ai_cost = 0
        self.ai_trail = [tuple(self.ai_pos)]
        
        # AI visualization
        self.explored_nodes = set()
        self.frontier_nodes = set()
        self.current_ai_path = []
        self.heuristic_values = {}  # Store heuristic values for visualization
        self.cost_so_far = {}  # Store g-values for visualization
        
        # Algorithm selection
        # In multigoal mode, only use MULTI_GOAL algorithm
        if self.mode == GameMode.MULTI_GOAL:
            self.algorithm = Algorithm.MULTI_GOAL
        else:
            self.algorithm = Algorithm.ASTAR_MANHATTAN
        self.pathfinding_result = None
        
        # Path animation state (for toggle path feature)
        self.path_animation_active = False
        self.path_animation_index = 0  # Current index in path being animated
        self.path_animation_timer = 0.0  # Time since last circle appeared
        self.path_animation_complete = False  # Whether animation is complete
        
        # Game mode for Explore
        self.ai_computing = False
        self.show_ai_path = False
        self.show_debug_view = False  # Toggle for AI visualization details
        self.game_over = False
        self.winner = None
        self.game_over_reason = None
        self.paused = False  # Pause state
        
        # Animation
        self.anim_manager = AnimationManager()
        
        # Dynamic obstacles
        self.obstacle_timer = 0
        self.obstacle_interval = 60  # frames - very frequent obstacles for extreme difficulty (1 second at 60fps)
        self.obstacle_history = []  # Track obstacle positions for intelligent placement
        
        # Optional Features (Extensions)
        # Fog of war only available in AI Duel mode
        self.fog_of_war = False
        if self.mode != GameMode.AI_DUEL:
            self.fog_of_war = False  # Disable for explore, dynamic, multigoal modes
        # Hint system: available in all modes except AI Duel
        self.hint_active = False
        self.hint_position = None  # Stores the next suggested move (single cell)
        # Energy system: only available in explore mode, max 50
        self.energy_system = False
        if self.mode == GameMode.EXPLORE:
            self.max_energy = 75.0
        elif self.mode == GameMode.MULTI_GOAL:
            self.max_energy = 75.0
        else:
            self.max_energy = 100.0
        self.player_energy = self.max_energy
        self.energy_drain_rate = 0.1
        self.rewards_active = False
        self.active_rewards = {}  # pos -> (time_remaining, cost_reduction)
        self.multi_agent_mode = False
        self.ai_agents = []  # Multiple AI agents for comparison
        # Algorithm comparison only available in AI Duel mode
        self.algorithm_comparison = False
        if self.mode != GameMode.AI_DUEL:
            self.algorithm_comparison = False  # Disable for explore, dynamic, multigoal modes
        self.comparison_results = {}  # algorithm -> PathfindingResult

        # AI duel variants
        if self.mode == GameMode.AI_DUEL:
            self.duel_variant = "blind" if variant == "blind" else "normal"
        else:
            self.duel_variant = "normal"
        self.blind_duel = self.mode == GameMode.AI_DUEL and self.duel_variant == "blind"
        self.blind_visibility_radius = 1 if self.blind_duel else 3
        self.trail_max_length = GRID_COLS * GRID_ROWS
        if self.blind_duel:
            self.fog_of_war = True
        
        # Player stuck detection
        self.stuck_check_timer = 0
        self.last_player_positions = deque(maxlen=10)
        
        # Restart/loading state
        self.restarting = False
        self.restart_start_time = None
        
        # Countdown system for AI Duel Mode
        self.countdown_active = False
        self.countdown_start_time = None
        self.countdown_duration = 4.0  # Total countdown: 3, 2, 1, Go (1 second each)
        self.countdown_phase = None  # Will be 3, 2, 1, or "Go"
        
        # Maze generation parameters (must be defined before init_maze())
        self.hasVisited = []
        self.EMPTY = TerrainType.GRASS  # Cells carved by visit() will be GRASS initially
        self.WALL = TerrainType.LAVA
        self.HEIGHT = 19  # Height of the maze (must be odd)
        self.WIDTH = 39  # Width of the maze (must be odd)
        self.NORTH, self.SOUTH, self.EAST, self.WEST = 'n', 's', 'e', 'w'
        
        # Dynamic wall changes (for dynamic mode)
        self.wall_change_timer = 0
        self.wall_change_interval = 30  # frames - walls change every 0.5 seconds at 60fps to challenge and redirect the player
        
        # Initialize maze
        if self.mode == GameMode.DYNAMIC:
            self.init_dynamic_maze()
        else:
            self.init_maze()
        
        # Compute initial AI path if needed
        if self.mode == GameMode.AI_DUEL:
            self.compute_ai_path()
            # Start countdown when AI Duel mode begins
            self.start_countdown()
        
        # Start Level Mode with announcement and countdown for Easy round
        if self.mode == GameMode.LEVEL:
            self.level_announcement_text = "LEVEL 1 - EASY"
            self.level_announcement_active = True
            self.level_announcement_start_time = None

    def _window_scale(self):
        disp_w, disp_h = self.display_surface.get_size()
        return disp_w / WINDOW_WIDTH, disp_h / WINDOW_HEIGHT

    def _normalize_point(self, pos: Tuple[int, int]) -> Tuple[float, float]:
        scale_x, scale_y = self._window_scale()
        return (pos[0] / scale_x, pos[1] / scale_y)

    def _handle_window_resize(self, width: int, height: int):
        global current_window_size
        width = max(WINDOW_WIDTH, width)
        height = max(WINDOW_HEIGHT, height)
        if not self.fullscreen:
            self.windowed_size = (width, height)
            current_window_size = self.windowed_size
        self.display_surface = pygame.display.set_mode((width, height), pygame.RESIZABLE)

    def _toggle_fullscreen(self):
        global current_fullscreen, current_window_size
        if self.fullscreen:
            width, height = self.windowed_size
            width = max(WINDOW_WIDTH, width)
            height = max(WINDOW_HEIGHT, height)
            self.display_surface = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            self.fullscreen = False
            current_window_size = (width, height)
        else:
            self.windowed_size = self.display_surface.get_size()
            current_window_size = (max(WINDOW_WIDTH, self.windowed_size[0]),
                                   max(WINDOW_HEIGHT, self.windowed_size[1]))
            self.display_surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.fullscreen = True
        current_fullscreen = self.fullscreen

    def _present_frame(self):
        target_size = self.display_surface.get_size()
        if target_size == (WINDOW_WIDTH, WINDOW_HEIGHT):
            self.display_surface.blit(self.screen, (0, 0))
        else:
            scaled = pygame.transform.smoothscale(self.screen, target_size)
            self.display_surface.blit(scaled, (0, 0))
        pygame.display.flip()
    
    def _init_fonts(self):
        """Initialize font system with fallbacks"""
        def load_font_candidate(filename: str, size: int, fallback: Optional[str] = None):
            if filename:
                candidate = resource_path(os.path.join('assets', 'fonts', filename))
                if os.path.exists(candidate):
                    try:
                        return pygame.font.Font(candidate, size)
                    except Exception:
                        pass
            if fallback:
                try:
                    return pygame.font.SysFont(fallback, size)
                except Exception:
                    pass
            return pygame.font.Font(None, size)

        font_path = resource_path(os.path.join('assets', 'font.ttf'))
        self.countdown_font_path_original = font_path if os.path.exists(font_path) else None
        # Use alternate system font for countdown to ensure all digits render
        self.countdown_font_name = "freesansbold"
        self.countdown_font_path = None  # Explicitly force alternate font usage
        self._countdown_font_cache = {}
        try:
            self.title_font = pygame.font.Font(None, 36)
            self.heading_font = pygame.font.Font(None, 20)
            self.body_font = pygame.font.Font(None, 15)
            self.small_font = pygame.font.Font(None, 14)
            self.tiny_font = pygame.font.Font(None, 12)
        except:
            self.title_font = pygame.font.Font(None, 36)
            self.heading_font = pygame.font.Font(None, 20)
            self.body_font = pygame.font.Font(None, 15)
            self.small_font = pygame.font.Font(None, 14)
            self.tiny_font = pygame.font.Font(None, 12)

        self.brand_font_large = load_font_candidate("Righteous-Regular.ttf", 48, "righteous")
        self.brand_font_small = load_font_candidate("Righteous-Regular.ttf", 18, "righteous")
    
    def init_maze(self):
        """Initialize maze with intelligent terrain distribution"""
        # Get dynamic grid size
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        # Step 1: Initialize all cells to WALL (LAVA)
        for i in range(grid_rows):
            for j in range(grid_cols):
                if (i, j) == self.start or (i, j) == self.goal:
                    continue
                self.grid[i][j] = self.WALL

        # Step 2: Carve out paths using visit() function - repeat 3 times from start position
        # All paths originate from start, but traverse through different vertical sections:
        # Pass 1: Bottom part (higher y values)
        # Pass 2: Mid part (medium y values)
        # Pass 3: Top part (lower y values)
        vertical_sections = [
            "bottom",  # First pass: traverse through bottom part
            "mid",     # Second pass: traverse through mid part
            "top"      # Third pass: traverse through top part
        ]
        
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        for section in vertical_sections:
            # Reset visited list for each carving pass to allow new paths
            self.hasVisited = [self.start]
            # Start all paths from the start position
            if (0 < self.start[0] < grid_rows - 1 and 0 < self.start[1] < grid_cols - 1):
                self.visit_with_section_bias(self.start[0], self.start[1], section)

        # Step 3: Assign terrain types to carved cells (cells that are not WALL)
        for i in range(grid_rows):
            for j in range(grid_cols):
                if (i, j) == self.start or (i, j) == self.goal:
                    continue
                # Only assign terrain to cells that were carved (not WALL)
                if self.grid[i][j] != self.WALL:
                    rand = random.random()
                    if rand < 0.55:
                        self.grid[i][j] = TerrainType.GRASS
                    elif rand < 0.75:
                        self.grid[i][j] = TerrainType.WATER
                    elif rand < 0.88:
                        self.grid[i][j] = TerrainType.MUD
                    else:
                        self.grid[i][j] = TerrainType.GRASS
        
        # Add checkpoints in strategic locations (not in explore mode)
        self.checkpoints = []
        if self.mode != GameMode.EXPLORE:
            if self.mode == GameMode.MULTI_GOAL:
                num_checkpoints = 5  # 5 tokens for multi-goal mode
            elif self.mode == GameMode.LEVEL:
                # Level mode: tokens based on current level
                num_checkpoints = self.level_token_counts.get(self.current_level, 0)
            else:
                num_checkpoints = 2
            
            grid_rows = len(self.grid)
            grid_cols = len(self.grid[0])
            for _ in range(num_checkpoints):
                attempts = 0
                while attempts < 100:  # More attempts to find valid positions
                    col = random.randint(3, grid_cols-4)
                    row = random.randint(3, grid_rows-4)
                    # Checkpoints stored as (row, col) to match start/goal format
                    if (row, col) != self.start and (row, col) != self.goal:
                        if self.grid[row][col] != TerrainType.LAVA and (row, col) not in self.checkpoints:
                            self.checkpoints.append((row, col))
                            break
                    attempts += 1

    def visit(self, x, y):
        """"Carve out" empty spaces in the maze at x, y and then
        recursively move to neighboring unvisited spaces. This
        function backtracks when the mark has reached a dead end.
        Can traverse already-carved cells to reach new wall areas."""
        # Get dynamic grid size
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        self.grid[y][x] = self.EMPTY  # "Carve out" the space at x, y.

        while True:
            # Check which neighboring spaces adjacent to
            # the mark have not been visited already:
            # Allow visiting already-carved cells to reach new wall areas
            unvisitedNeighbors = []
            wall_neighbors = []  # Prefer wall cells for carving new paths
            
            if y > 1 and (x, y - 2) not in self.hasVisited:
                if self.grid[y - 2][x] == self.WALL:
                    wall_neighbors.append(self.NORTH)
                elif self.grid[y - 2][x] == self.EMPTY:
                    unvisitedNeighbors.append(self.NORTH)

            if y < grid_rows - 2 and (x, y + 2) not in self.hasVisited:
                if self.grid[y + 2][x] == self.WALL:
                    wall_neighbors.append(self.SOUTH)
                elif self.grid[y + 2][x] == self.EMPTY:
                    unvisitedNeighbors.append(self.SOUTH)

            if x > 1 and (x - 2, y) not in self.hasVisited:
                if self.grid[y][x - 2] == self.WALL:
                    wall_neighbors.append(self.WEST)
                elif self.grid[y][x - 2] == self.EMPTY:
                    unvisitedNeighbors.append(self.WEST)

            if x < grid_cols - 2 and (x + 2, y) not in self.hasVisited:
                if self.grid[y][x + 2] == self.WALL:
                    wall_neighbors.append(self.EAST)
                elif self.grid[y][x + 2] == self.EMPTY:
                    unvisitedNeighbors.append(self.EAST)
            
            # Prefer wall neighbors (to carve new paths), but allow traversing carved cells if no walls available
            candidates = wall_neighbors if wall_neighbors else unvisitedNeighbors
            unvisitedNeighbors = candidates

            if len(unvisitedNeighbors) == 0:
                # BASE CASE
                # All neighboring spaces have been visited, so this is a
                # dead end. Backtrack to an earlier space:
                return
            else:
                # RECURSIVE CASE
                # Randomly pick an unvisited neighbor to visit:
                nextIntersection = random.choice(unvisitedNeighbors)

                # Move the mark to an unvisited neighboring space:

                if nextIntersection == self.NORTH:
                    nextX = x
                    nextY = y - 2
                    if 0 <= x < grid_cols and 0 <= y - 1 < grid_rows:
                        self.grid[y - 1][x] = self.EMPTY  # Connecting hallway.
                elif nextIntersection == self.SOUTH:
                    nextX = x
                    nextY = y + 2
                    if 0 <= x < grid_cols and 0 <= y + 1 < grid_rows:
                        self.grid[y + 1][x] = self.EMPTY  # Connecting hallway.
                elif nextIntersection == self.WEST:
                    nextX = x - 2
                    nextY = y
                    if 0 <= x - 1 < grid_cols and 0 <= y < grid_rows:
                        self.grid[y][x - 1] = self.EMPTY  # Connecting hallway.
                elif nextIntersection == self.EAST:
                    nextX = x + 2
                    nextY = y
                    if 0 <= x + 1 < grid_cols and 0 <= y < grid_rows:
                        self.grid[y][x + 1] = self.EMPTY  # Connecting hallway.

                self.hasVisited.append((nextX, nextY))  # Mark as visited.
                self.visit(nextX, nextY)  # Recursively visit this space.

    def visit_with_section_bias(self, x, y, target_section):
        """"Carve out" empty spaces in the maze at x, y and then
        recursively move to neighboring unvisited spaces, with bias toward a target vertical section.
        target_section: 'bottom' (higher y), 'mid' (medium y), or 'top' (lower y)"""
        self.grid[y][x] = self.EMPTY  # "Carve out" the space at x, y.

        # Define target y range based on section
        # Get dynamic grid size
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        if target_section == "bottom":
            # Bottom part: prefer higher y values (closer to grid_rows)
            target_y_min = grid_rows * 2 // 3
            target_y_max = grid_rows - 2
        elif target_section == "mid":
            # Mid part: prefer medium y values
            target_y_min = grid_rows // 3
            target_y_max = grid_rows * 2 // 3
        else:  # top
            # Top part: prefer lower y values (closer to 0)
            target_y_min = 1
            target_y_max = grid_rows // 3

        while True:
            # Check which neighboring spaces adjacent to
            # the mark have not been visited already:
            unvisitedNeighbors = []
            wall_neighbors = []  # Prefer wall cells for carving new paths
            preferred_neighbors = []  # Neighbors that move toward target section
            
            if y > 1 and (x, y - 2) not in self.hasVisited:
                if self.grid[y - 2][x] == self.WALL:
                    wall_neighbors.append((self.NORTH, y - 2))
                elif self.grid[y - 2][x] == self.EMPTY:
                    unvisitedNeighbors.append((self.NORTH, y - 2))

            if y < grid_rows - 2 and (x, y + 2) not in self.hasVisited:
                if self.grid[y + 2][x] == self.WALL:
                    wall_neighbors.append((self.SOUTH, y + 2))
                elif self.grid[y + 2][x] == self.EMPTY:
                    unvisitedNeighbors.append((self.SOUTH, y + 2))

            if x > 1 and (x - 2, y) not in self.hasVisited:
                if self.grid[y][x - 2] == self.WALL:
                    wall_neighbors.append((self.WEST, y))
                elif self.grid[y][x - 2] == self.EMPTY:
                    unvisitedNeighbors.append((self.WEST, y))

            if x < grid_cols - 2 and (x + 2, y) not in self.hasVisited:
                if self.grid[y][x + 2] == self.WALL:
                    wall_neighbors.append((self.EAST, y))
                elif self.grid[y][x + 2] == self.EMPTY:
                    unvisitedNeighbors.append((self.EAST, y))
            
            # Prefer wall neighbors (to carve new paths), but allow traversing carved cells if no walls available
            candidates = wall_neighbors if wall_neighbors else unvisitedNeighbors
            
            # Filter candidates to prefer those in the target vertical section
            for direction, next_y in candidates:
                if target_y_min <= next_y <= target_y_max:
                    preferred_neighbors.append((direction, next_y))
            
            # Use preferred neighbors if available, otherwise use all candidates
            if preferred_neighbors:
                # 70% chance to choose from preferred, 30% from all candidates (for some randomness)
                if random.random() < 0.7:
                    nextIntersection, _ = random.choice(preferred_neighbors)
                else:
                    nextIntersection, _ = random.choice(candidates)
            else:
                # No preferred neighbors, choose from all candidates
                nextIntersection, _ = random.choice(candidates) if candidates else (None, None)

            if len(candidates) == 0 or nextIntersection is None:
                # BASE CASE
                # All neighboring spaces have been visited, so this is a
                # dead end. Backtrack to an earlier space:
                return
            else:
                # RECURSIVE CASE
                # Move the mark to the chosen neighboring space:

                if nextIntersection == self.NORTH:
                    nextX = x
                    nextY = y - 2
                    if 0 <= x < grid_cols and 0 <= y - 1 < grid_rows:
                        self.grid[y - 1][x] = self.EMPTY  # Connecting hallway.
                elif nextIntersection == self.SOUTH:
                    nextX = x
                    nextY = y + 2
                    if 0 <= x < grid_cols and 0 <= y + 1 < grid_rows:
                        self.grid[y + 1][x] = self.EMPTY  # Connecting hallway.
                elif nextIntersection == self.WEST:
                    nextX = x - 2
                    nextY = y
                    if 0 <= x - 1 < grid_cols and 0 <= y < grid_rows:
                        self.grid[y][x - 1] = self.EMPTY  # Connecting hallway.
                elif nextIntersection == self.EAST:
                    nextX = x + 2
                    nextY = y
                    if 0 <= x + 1 < grid_cols and 0 <= y < grid_rows:
                        self.grid[y][x + 1] = self.EMPTY  # Connecting hallway.

                self.hasVisited.append((nextX, nextY))  # Mark as visited.
                self.visit_with_section_bias(nextX, nextY, target_section)  # Recursively visit this space.

    def _add_dead_end_paths(self):
        """Add dummy paths that lead to dead ends for explore mode"""
        # Get dynamic grid size
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        # Find all passable cells (cells that are not walls)
        passable_cells = []
        for i in range(grid_rows):
            for j in range(grid_cols):
                if (i, j) != self.start and (i, j) != self.goal:
                    if self.grid[i][j] != self.WALL:
                        passable_cells.append((i, j))

        if len(passable_cells) == 0:
            return

        # Create 5-10 dead-end paths
        num_dead_ends = random.randint(5, 10)
        dead_ends_created = 0
        attempts = 0
        max_attempts = num_dead_ends * 20

        while dead_ends_created < num_dead_ends and attempts < max_attempts:
            attempts += 1

            # Pick a random passable cell as the starting point for a dead-end branch
            if not passable_cells:
                break

            branch_start = random.choice(passable_cells)
            x, y = branch_start

            # Check if this cell has a wall neighbor we can extend into
            # Try to find a direction where we can create a dead-end path
            directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
            random.shuffle(directions)

            path_created = False
            for dx, dy in directions:
                # Check if we can extend in this direction
                # We'll create a path 3-6 cells long
                path_length = random.randint(3, 6)
                can_create = True
                path_cells = []

                # Check if all cells in the path are walls (so we can carve them)
                for step in range(1, path_length + 1):
                    nx, ny = x + dx * step, y + dy * step
                    if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS):
                        can_create = False
                        break
                    if (nx, ny) == self.start or (nx, ny) == self.goal:
                        can_create = False
                        break
                    # For the first cell, it should be adjacent to a passable cell
                    if step == 1:
                        # Check if this cell is a wall (we'll carve it)
                        if self.grid[ny][nx] != self.WALL:
                            can_create = False
                            break
                    else:
                        # Subsequent cells should be walls
                        if self.grid[ny][nx] != self.WALL:
                            can_create = False
                            break
                    path_cells.append((nx, ny))

                if can_create and len(path_cells) > 0:
                    # Carve out the dead-end path
                    for px, py in path_cells:
                        self.grid[px][py] = self.EMPTY
                    path_created = True
                    dead_ends_created += 1
                    break

            if not path_created:
                continue

    def _narrow_paths(self):
        """Add walls to narrow paths in explore mode by blocking some cells"""
        # Find all passable cells
        passable_cells = []
        for i in range(GRID_ROWS):
            for j in range(GRID_COLS):
                if (i, j) != self.start and (i, j) != self.goal:
                    if self.grid[i][j] != self.WALL:
                        passable_cells.append((i, j))

        if len(passable_cells) == 0:
            return

        # Calculate how many cells to convert to walls (about 15-25% of passable cells)
        num_to_narrow = int(len(passable_cells) * random.uniform(0.15, 0.25))

        # Get the path from start to goal to ensure we don't block it
        try:
            path_result = self.a_star(tuple(self.start), self.goal, "manhattan")
            critical_path = set(path_result.path) if path_result.path else set()
        except:
            critical_path = set()

        # Randomly select cells to convert to walls, avoiding critical path
        cells_to_narrow = []
        attempts = 0
        max_attempts = num_to_narrow * 10

        while len(cells_to_narrow) < num_to_narrow and attempts < max_attempts:
            attempts += 1
            cell = random.choice(passable_cells)

            # Don't block critical path cells
            if cell in critical_path:
                continue

            # Don't block cells adjacent to start or goal
            if (abs(cell[0] - self.start[0]) + abs(cell[1] - self.start[1]) <= 1 or
                abs(cell[0] - self.goal[0]) + abs(cell[1] - self.goal[1]) <= 1):
                continue

            # Check if blocking this cell would disconnect the maze
            # Temporarily block it and check if path still exists
            original_terrain = self.grid[cell[0]][cell[1]]
            self.grid[cell[0]][cell[1]] = self.WALL

            # Verify path still exists
            try:
                test_result = self.a_star(tuple(self.start), self.goal, "manhattan")
                if test_result.path and len(test_result.path) > 0:
                    # Path still exists, this cell is safe to block
                    cells_to_narrow.append(cell)
                else:
                    # Would block path, revert
                    self.grid[cell[0]][cell[1]] = original_terrain
            except:
                # If pathfinding fails, revert
                self.grid[cell[0]][cell[1]] = original_terrain

        # All selected cells are already converted to walls in the test above
        # So we're done - the walls are already in place

    def _add_multiple_paths_to_goal(self):
        """Add multiple alternative paths from start to goal in explore mode.
        Paths are ensured to be far from each other for better exploration."""
        # First, verify there's a current path from start to goal
        try:
            current_path_result = self.a_star(tuple(self.start), self.goal, "manhattan")
            if not current_path_result.path or len(current_path_result.path) < 3:
                # No valid path exists, can't create alternatives
                return
            current_path = current_path_result.path
        except:
            # Pathfinding failed, can't create alternatives
            return

        # Track all created paths to ensure they're far from each other
        created_paths = [set(current_path)]  # Start with the main path
        min_path_separation = max(4, GRID_ROWS // 8)  # Minimum distance between paths (cells)

        # Create 4-6 alternative paths (increased from 2-4)
        num_alternative_paths = random.randint(4, 6)
        paths_created = 0
        max_attempts = 120  # Increased attempts to find well-separated paths

        # Strategy 1: Create bypass paths between points on the main path
        for path_num in range(num_alternative_paths):
            if paths_created >= num_alternative_paths:
                break

            attempts = 0
            path_created = False

            while attempts < max_attempts and not path_created:
                attempts += 1

                # Strategy: Find two points on the current path and create a bypass
                # Pick a start branch point (earlier in path) and end branch point (later in path)
                if len(current_path) < 4:
                    # Path too short to create bypass
                    break

                # Pick branch points that are far apart and spread across the path
                # Divide the path into segments and pick from different segments to spread paths out
                path_segments = max(3, num_alternative_paths)
                segment_size = len(current_path) // path_segments
                
                # Try to pick branch points from different segments to spread paths
                start_segment = (path_num * 2) % path_segments
                end_segment = (start_segment + random.randint(2, path_segments - 1)) % path_segments
                
                start_idx = random.randint(start_segment * segment_size, 
                                          min((start_segment + 1) * segment_size - 1, len(current_path) - 1))
                end_idx = random.randint(end_segment * segment_size, 
                                        min((end_segment + 1) * segment_size - 1, len(current_path) - 1))
                
                # Ensure end is after start
                if end_idx <= start_idx:
                    end_idx = min(start_idx + max(3, len(current_path) // 4), len(current_path) - 1)
                
                # Ensure minimum distance between branch points
                min_branch_distance = max(4, len(current_path) // 5)
                if end_idx - start_idx < min_branch_distance:
                    if end_idx + min_branch_distance < len(current_path):
                        end_idx = start_idx + min_branch_distance
                    elif start_idx - min_branch_distance >= 0:
                        start_idx = end_idx - min_branch_distance
                    else:
                        # Can't create a good bypass, try next attempt
                        continue

                branch_start = current_path[start_idx]
                branch_end = current_path[end_idx]

                # Create a new path between these two points
                # Use A* to find a path, but allow it to go through walls (we'll carve them)
                # We'll create a direct-ish route with some randomness

                # Calculate direction from branch_start to branch_end
                dx = branch_end[0] - branch_start[0]
                dy = branch_end[1] - branch_start[1]

                # Create a winding path with some randomness, but prefer directions away from existing paths
                alternative_path = [branch_start]
                current_pos = branch_start

                # Use a combination of direct movement and random exploration
                steps_taken = 0
                max_steps = abs(dx) + abs(dy) + random.randint(3, 10)  # Allow more steps for winding away from paths

                while steps_taken < max_steps and current_pos != branch_end:
                    # Calculate remaining distance
                    remaining_dx = branch_end[0] - current_pos[0]
                    remaining_dy = branch_end[1] - current_pos[1]

                    # Prefer moving towards goal, but add some randomness
                    possible_moves = []
                    if remaining_dx > 0:
                        possible_moves.append((1, 0))  # East
                    elif remaining_dx < 0:
                        possible_moves.append((-1, 0))  # West
                    if remaining_dy > 0:
                        possible_moves.append((0, 1))  # South
                    elif remaining_dy < 0:
                        possible_moves.append((0, -1))  # North

                    # Add perpendicular moves for winding (40% chance, increased for more separation)
                    if random.random() < 0.4:
                        if remaining_dx != 0:
                            possible_moves.extend([(0, 1), (0, -1)])
                        if remaining_dy != 0:
                            possible_moves.extend([(1, 0), (-1, 0)])
                    
                    # Prefer moves that take us away from existing paths
                    if len(created_paths) > 0 and random.random() < 0.5:
                        scored_moves = []
                        for move in possible_moves:
                            test_pos = (current_pos[0] + move[0], current_pos[1] + move[1])
                            # Calculate average distance to all existing paths
                            avg_dist = 0
                            count = 0
                            for existing_path_set in created_paths:
                                min_dist = self._min_distance_between_paths({test_pos}, existing_path_set)
                                avg_dist += min_dist
                                count += 1
                            if count > 0:
                                avg_dist /= count
                            # Prefer moves that are far from existing paths
                            scored_moves.append((avg_dist, move))
                        
                        if scored_moves:
                            # Sort by distance (prefer farther moves)
                            scored_moves.sort(reverse=True, key=lambda x: x[0])
                            # Choose from top 50% of moves (those farthest from existing paths)
                            top_moves = scored_moves[:max(1, len(scored_moves) // 2)]
                            possible_moves = [move for _, move in top_moves]

                    if not possible_moves:
                        break

                    # Choose a move
                    move = random.choice(possible_moves)
                    next_pos = (current_pos[0] + move[0], current_pos[1] + move[1])

                    # Check bounds
                    if (0 <= next_pos[0] < GRID_ROWS and 0 <= next_pos[1] < GRID_ROWS and
                        next_pos != self.start and next_pos != self.goal and
                        next_pos not in alternative_path):  # Avoid loops
                        alternative_path.append(next_pos)
                        current_pos = next_pos
                        steps_taken += 1
                    else:
                        # Hit boundary or invalid position, try to get back on track
                        if len(alternative_path) > 1:
                            alternative_path.pop()
                            if alternative_path:
                                current_pos = alternative_path[-1]
                        break

                # If we got close to branch_end, add it
                if current_pos != branch_end:
                    # Try to connect directly if close
                    if abs(current_pos[0] - branch_end[0]) + abs(current_pos[1] - branch_end[1]) <= 2:
                        # Add intermediate steps if needed
                        temp_pos = current_pos
                        while temp_pos != branch_end:
                            if temp_pos[0] < branch_end[0]:
                                temp_pos = (temp_pos[0] + 1, temp_pos[1])
                            elif temp_pos[0] > branch_end[0]:
                                temp_pos = (temp_pos[0] - 1, temp_pos[1])
                            elif temp_pos[1] < branch_end[1]:
                                temp_pos = (temp_pos[0], temp_pos[1] + 1)
                            elif temp_pos[1] > branch_end[1]:
                                temp_pos = (temp_pos[0], temp_pos[1] - 1)
                            else:
                                break
                            if temp_pos not in alternative_path:
                                alternative_path.append(temp_pos)
                    else:
                        # Too far, this path didn't work
                        continue

                # Check if this path is far enough from existing paths
                alternative_path_set = set(alternative_path)
                is_far_enough = True
                
                for existing_path_set in created_paths:
                    min_distance = self._min_distance_between_paths(alternative_path_set, existing_path_set)
                    if min_distance < min_path_separation:
                        is_far_enough = False
                        break
                
                if not is_far_enough:
                    # Path is too close to an existing path, try again
                    continue

                # Carve out the alternative path (convert walls to passable terrain)
                # Also carve out adjacent walls to create wider corridors
                cells_to_carve = alternative_path[1:-1]  # Exclude start and end (already passable)
                original_terrain = {}

                # Save original terrain and carve the path itself
                for pos in cells_to_carve:
                    if 0 <= pos[0] < GRID_COLS and 0 <= pos[1] < GRID_ROWS:
                        original_terrain[pos] = self.grid[pos[1]][pos[0]]
                        self.grid[pos[1]][pos[0]] = self.EMPTY
                
                # Also carve out walls adjacent to the path to create wider corridors (walls give way)
                adjacent_cells_to_carve = set()
                for pos in alternative_path:
                    x, y = pos[0], pos[1]
                    # Check all 4 adjacent cells
                    for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                        adj_x, adj_y = x + dx, y + dy
                        if (0 <= adj_x < GRID_COLS and 0 <= adj_y < GRID_ROWS and
                            (adj_x, adj_y) != self.start and (adj_x, adj_y) != self.goal and
                            (adj_x, adj_y) not in alternative_path):
                            # Only carve if it's a wall (LAVA) - make walls give way
                            if self.grid[adj_x][adj_y] == self.WALL:
                                adjacent_cells_to_carve.add((adj_x, adj_y))
                
                # Carve out adjacent walls (with some randomness - not all adjacent walls)
                # This creates wider corridors while maintaining some structure
                for adj_pos in adjacent_cells_to_carve:
                    # 60% chance to carve each adjacent wall cell
                    if random.random() < 0.6:
                        adj_x, adj_y = adj_pos[0], adj_pos[1]
                        if adj_pos not in original_terrain:
                            original_terrain[adj_pos] = self.grid[adj_x][adj_y]
                        self.grid[adj_x][adj_y] = self.EMPTY

                # Verify a path still exists (or was created)
                try:
                    test_result = self.a_star(tuple(self.start), self.goal, "manhattan")
                    if test_result.path and len(test_result.path) > 0:
                        # Path is valid, keep the changes
                        path_created = True
                        paths_created += 1
                        # Update current_path for next iteration
                        current_path = test_result.path
                        # Add this path to created paths
                        created_paths.append(alternative_path_set)
                    else:
                        # Path blocked, revert
                        for pos, terrain in original_terrain.items():
                            self.grid[pos[1]][pos[0]] = terrain
                except:
                    # Pathfinding failed, revert
                    for pos, terrain in original_terrain.items():
                        self.grid[pos[1]][pos[0]] = terrain

        # Strategy 2: Create direct paths from start or to goal
        # Try to create 1-2 additional paths that branch early from start or connect late to goal
        additional_paths = random.randint(1, 2)
        for _ in range(additional_paths):
            if paths_created >= num_alternative_paths + additional_paths:
                break

            attempts = 0
            path_created = False

            while attempts < 30 and not path_created:
                attempts += 1

                # Choose strategy: branch from start (50%) or connect to goal (50%)
                branch_from_start = random.random() < 0.5

                if branch_from_start:
                    # Create a path that branches early from start
                    if len(current_path) < 5:
                        break
                    # Pick a point 3-6 steps from start
                    branch_point_idx = random.randint(3, min(6, len(current_path) - 1))
                    branch_point = current_path[branch_point_idx]
                    
                    # Find a nearby wall cell to create an alternative route
                    directions = [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)]
                    random.shuffle(directions)
                    
                    alternative_path = [self.start]
                    current_pos = self.start
                    
                    # Try to create a path that goes around the branch point
                    for dx, dy in directions[:4]:  # Try first 4 directions
                        next_pos = (current_pos[0] + dx, current_pos[1] + dy)
                        if (0 <= next_pos[0] < GRID_ROWS and 0 <= next_pos[1] < GRID_ROWS and
                            next_pos != self.start and next_pos != self.goal):
                            # Check if we can create a path from here to branch_point
                            try:
                                # Try to find a path using A* but allow going through walls
                                test_path = self._create_path_through_walls(current_pos, branch_point)
                                if test_path and len(test_path) > 2:
                                    alternative_path = test_path
                                    path_created = True
                                    break
                            except:
                                continue
                else:
                    # Create a path that connects late to goal
                    if len(current_path) < 5:
                        break
                    # Pick a point 3-6 steps before goal
                    branch_point_idx = random.randint(max(0, len(current_path) - 7), len(current_path) - 4)
                    branch_point = current_path[branch_point_idx]
                    
                    # Try to create a path from branch_point to goal
                    try:
                        test_path = self._create_path_through_walls(branch_point, self.goal)
                        if test_path and len(test_path) > 2:
                            alternative_path = test_path
                            path_created = True
                    except:
                        continue

                if path_created:
                    # Check if this path is far enough from existing paths
                    alternative_path_set = set(alternative_path)
                    is_far_enough = True
                    
                    for existing_path_set in created_paths:
                        min_distance = self._min_distance_between_paths(alternative_path_set, existing_path_set)
                        if min_distance < min_path_separation:
                            is_far_enough = False
                            break
                    
                    if not is_far_enough:
                        # Path is too close to an existing path, try again
                        path_created = False
                        continue
                    
                    # Carve out the alternative path and adjacent walls
                    cells_to_carve = alternative_path[1:-1] if len(alternative_path) > 2 else alternative_path[1:]
                    original_terrain = {}

                    # Save original terrain and carve the path itself
                    for pos in cells_to_carve:
                        if 0 <= pos[0] < GRID_COLS and 0 <= pos[1] < GRID_ROWS:
                            original_terrain[pos] = self.grid[pos[1]][pos[0]]
                            self.grid[pos[1]][pos[0]] = self.EMPTY
                    
                    # Also carve out walls adjacent to the path to create wider corridors
                    adjacent_cells_to_carve = set()
                    for pos in alternative_path:
                        x, y = pos[0], pos[1]
                        # Check all 4 adjacent cells
                        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                            adj_x, adj_y = x + dx, y + dy
                            if (0 <= adj_x < GRID_COLS and 0 <= adj_y < GRID_ROWS and
                                (adj_x, adj_y) != self.start and (adj_x, adj_y) != self.goal and
                                (adj_x, adj_y) not in alternative_path):
                                # Only carve if it's a wall (LAVA) - make walls give way
                                if self.grid[adj_x][adj_y] == self.WALL:
                                    adjacent_cells_to_carve.add((adj_x, adj_y))
                    
                    # Carve out adjacent walls (with some randomness - not all adjacent walls)
                    for adj_pos in adjacent_cells_to_carve:
                        # 60% chance to carve each adjacent wall cell
                        if random.random() < 0.6:
                            adj_x, adj_y = adj_pos[0], adj_pos[1]
                            if adj_pos not in original_terrain:
                                original_terrain[adj_pos] = self.grid[adj_x][adj_y]
                            self.grid[adj_x][adj_y] = self.EMPTY

                    # Verify a path still exists
                    try:
                        test_result = self.a_star(tuple(self.start), self.goal, "manhattan")
                        if test_result.path and len(test_result.path) > 0:
                            paths_created += 1
                            current_path = test_result.path
                            # Add this path to created paths
                            created_paths.append(alternative_path_set)
                        else:
                            # Revert
                            for pos, terrain in original_terrain.items():
                                self.grid[pos[1]][pos[0]] = terrain
                            path_created = False
                    except:
                        # Revert
                        for pos, terrain in original_terrain.items():
                            self.grid[pos[1]][pos[0]] = terrain
                        path_created = False
        
        # Post-processing: Ensure walls give way at path connections and intersections
        if paths_created > 0:
            self._clear_walls_at_path_connections(created_paths)

    def _clear_walls_at_path_connections(self, path_sets):
        """Remove walls at points where paths connect or intersect to ensure smooth transitions"""
        # Find all cells that are on multiple paths or adjacent to path connections
        all_path_cells = set()
        for path_set in path_sets:
            all_path_cells.update(path_set)
        
        # For each path cell, check if it's near another path (connection point)
        # and clear walls around it
        for path_set in path_sets:
            for pos in path_set:
                x, y = pos[0], pos[1]
                # Check if this cell is near another path (within 2 cells)
                is_connection_point = False
                for other_path_set in path_sets:
                    if other_path_set == path_set:
                        continue
                    for other_pos in other_path_set:
                        dist = abs(x - other_pos[0]) + abs(y - other_pos[1])
                        if dist <= 2:
                            is_connection_point = True
                            break
                    if is_connection_point:
                        break
                
                # If this is a connection point, clear walls around it more aggressively
                if is_connection_point:
                    for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)]:
                        adj_x, adj_y = x + dx, y + dy
                        if (0 <= adj_x < GRID_COLS and 0 <= adj_y < GRID_ROWS and
                            (adj_x, adj_y) != self.start and (adj_x, adj_y) != self.goal and
                            (adj_x, adj_y) not in all_path_cells):
                            # Clear walls at connection points (80% chance)
                            if self.grid[adj_x][adj_y] == self.WALL and random.random() < 0.8:
                                self.grid[adj_x][adj_y] = self.EMPTY

    def _break_up_continuous_walls(self):
        """Break up long continuous wall segments to support multiple paths.
        Creates gaps in walls that are too long, allowing paths to pass through."""
        min_wall_length = 4  # Minimum length of wall segment to break up (reduced to break more walls)
        gap_probability = 0.5  # Probability of creating a gap in a long wall (increased)
        max_gaps_per_wall = 2  # Maximum number of gaps to create in a single wall segment
        
        # Break up horizontal wall segments
        for i in range(GRID_ROWS):
            wall_start = None
            wall_length = 0
            
            for j in range(GRID_COLS):
                pos = (i, j)
                if pos == self.start or pos == self.goal or pos in self.checkpoints:
                    # Reset wall tracking at special cells
                    if wall_start is not None and wall_length >= min_wall_length:
                        # Create gaps in this wall segment
                        num_gaps = min(max_gaps_per_wall, max(1, wall_length // 4))
                        gap_positions = []
                        for gap_num in range(num_gaps):
                            if random.random() < gap_probability:
                                gap_offset = (wall_length // (num_gaps + 1)) * (gap_num + 1)
                                gap_pos = wall_start + gap_offset
                                if 0 <= gap_pos < GRID_ROWS:
                                    gap_cell = (i, gap_pos)
                                    if gap_cell != self.start and gap_cell != self.goal:
                                        gap_positions.append(gap_pos)
                        for gap_pos in gap_positions:
                            self.grid[i][gap_pos] = self.EMPTY
                    wall_start = None
                    wall_length = 0
                    continue
                
                if self.grid[i][j] == self.WALL:
                    if wall_start is None:
                        wall_start = j
                        wall_length = 1
                    else:
                        wall_length += 1
                else:
                    # Hit a non-wall cell, check if we need to break up the previous wall
                    if wall_start is not None and wall_length >= min_wall_length:
                        # Create gaps in this wall segment (can create multiple gaps for long walls)
                        num_gaps = min(max_gaps_per_wall, max(1, wall_length // 4))
                        gap_positions = []
                        for gap_num in range(num_gaps):
                            if random.random() < gap_probability:
                                # Distribute gaps evenly across the wall segment
                                gap_offset = (wall_length // (num_gaps + 1)) * (gap_num + 1)
                                gap_pos = wall_start + gap_offset
                                if 0 <= gap_pos < GRID_ROWS:
                                    gap_cell = (i, gap_pos)
                                    if gap_cell != self.start and gap_cell != self.goal:
                                        gap_positions.append(gap_pos)
                        
                        # Create the gaps
                        for gap_pos in gap_positions:
                            self.grid[i][gap_pos] = self.EMPTY
                    wall_start = None
                    wall_length = 0
            
            # Check wall at end of row
            if wall_start is not None and wall_length >= min_wall_length:
                num_gaps = min(max_gaps_per_wall, max(1, wall_length // 4))
                gap_positions = []
                for gap_num in range(num_gaps):
                    if random.random() < gap_probability:
                        gap_offset = (wall_length // (num_gaps + 1)) * (gap_num + 1)
                        gap_pos = wall_start + gap_offset
                        if 0 <= gap_pos < GRID_ROWS:
                            gap_cell = (i, gap_pos)
                            if gap_cell != self.start and gap_cell != self.goal:
                                gap_positions.append(gap_pos)
                for gap_pos in gap_positions:
                    self.grid[i][gap_pos] = self.EMPTY
        
        # Break up vertical wall segments
        for j in range(GRID_COLS):
            wall_start = None
            wall_length = 0
            
            for i in range(GRID_ROWS):
                pos = (i, j)
                if pos == self.start or pos == self.goal or pos in self.checkpoints:
                    # Reset wall tracking at special cells
                    if wall_start is not None and wall_length >= min_wall_length:
                        # Create gaps in this wall segment
                        num_gaps = min(max_gaps_per_wall, max(1, wall_length // 4))
                        gap_positions = []
                        for gap_num in range(num_gaps):
                            if random.random() < gap_probability:
                                gap_offset = (wall_length // (num_gaps + 1)) * (gap_num + 1)
                                gap_pos = wall_start + gap_offset
                                if 0 <= gap_pos < GRID_ROWS:
                                    gap_cell = (gap_pos, j)
                                    if gap_cell != self.start and gap_cell != self.goal:
                                        gap_positions.append(gap_pos)
                        for gap_pos in gap_positions:
                            self.grid[gap_pos][j] = self.EMPTY
                    wall_start = None
                    wall_length = 0
                    continue
                
                if self.grid[i][j] == self.WALL:
                    if wall_start is None:
                        wall_start = i
                        wall_length = 1
                    else:
                        wall_length += 1
                else:
                    # Hit a non-wall cell, check if we need to break up the previous wall
                    if wall_start is not None and wall_length >= min_wall_length:
                        # Create gaps in this wall segment (can create multiple gaps for long walls)
                        num_gaps = min(max_gaps_per_wall, max(1, wall_length // 4))
                        gap_positions = []
                        for gap_num in range(num_gaps):
                            if random.random() < gap_probability:
                                # Distribute gaps evenly across the wall segment
                                gap_offset = (wall_length // (num_gaps + 1)) * (gap_num + 1)
                                gap_pos = wall_start + gap_offset
                                if 0 <= gap_pos < GRID_ROWS:
                                    gap_cell = (gap_pos, j)
                                    if gap_cell != self.start and gap_cell != self.goal:
                                        gap_positions.append(gap_pos)
                        
                        # Create the gaps
                        for gap_pos in gap_positions:
                            self.grid[gap_pos][j] = self.EMPTY
                    wall_start = None
                    wall_length = 0
            
            # Check wall at end of column
            if wall_start is not None and wall_length >= min_wall_length:
                num_gaps = min(max_gaps_per_wall, max(1, wall_length // 4))
                gap_positions = []
                for gap_num in range(num_gaps):
                    if random.random() < gap_probability:
                        gap_offset = (wall_length // (num_gaps + 1)) * (gap_num + 1)
                        gap_pos = wall_start + gap_offset
                        if 0 <= gap_pos < GRID_ROWS:
                            gap_cell = (gap_pos, j)
                            if gap_cell != self.start and gap_cell != self.goal:
                                gap_positions.append(gap_pos)
                for gap_pos in gap_positions:
                    self.grid[gap_pos][j] = self.EMPTY
        
        # Verify path still exists after breaking up walls
        try:
            path_result = self.a_star(tuple(self.start), self.goal, "manhattan")
            if not path_result.path or len(path_result.path) == 0:
                # If we broke the path, try to restore connectivity
                # This shouldn't happen often, but be safe
                pass
        except:
            pass

    def _min_distance_between_paths(self, path1_set, path2_set):
        """Calculate the minimum Manhattan distance between any two cells in two paths"""
        if not path1_set or not path2_set:
            return float('inf')
        
        min_dist = float('inf')
        for pos1 in path1_set:
            for pos2 in path2_set:
                dist = abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
                if dist < min_dist:
                    min_dist = dist
                    if min_dist == 0:  # Paths overlap, can't get closer
                        return 0
        return min_dist

    def _create_path_through_walls(self, start, end):
        """Helper method to create a path between two points, allowing it to go through walls"""
        path = [start]
        current_pos = start
        
        max_steps = abs(end[0] - start[0]) + abs(end[1] - start[1]) + random.randint(3, 10)
        steps_taken = 0
        
        while steps_taken < max_steps and current_pos != end:
            dx = end[0] - current_pos[0]
            dy = end[1] - current_pos[1]
            
            # Prefer moving towards end
            possible_moves = []
            if dx > 0:
                possible_moves.append((1, 0))
            elif dx < 0:
                possible_moves.append((-1, 0))
            if dy > 0:
                possible_moves.append((0, 1))
            elif dy < 0:
                possible_moves.append((0, -1))
            
            # Add some randomness (20% chance)
            if random.random() < 0.2:
                possible_moves.extend([(0, 1), (0, -1), (1, 0), (-1, 0)])
            
            if not possible_moves:
                break
            
            move = random.choice(possible_moves)
            next_pos = (current_pos[0] + move[0], current_pos[1] + move[1])
            
            if (0 <= next_pos[0] < GRID_ROWS and 0 <= next_pos[1] < GRID_ROWS and
                next_pos != self.start and next_pos != self.goal and
                next_pos not in path):
                path.append(next_pos)
                current_pos = next_pos
                steps_taken += 1
            else:
                break
        
        # If close to end, connect directly
        if current_pos != end:
            if abs(current_pos[0] - end[0]) + abs(current_pos[1] - end[1]) <= 3:
                temp_pos = current_pos
                while temp_pos != end:
                    if temp_pos[0] < end[0]:
                        temp_pos = (temp_pos[0] + 1, temp_pos[1])
                    elif temp_pos[0] > end[0]:
                        temp_pos = (temp_pos[0] - 1, temp_pos[1])
                    elif temp_pos[1] < end[1]:
                        temp_pos = (temp_pos[0], temp_pos[1] + 1)
                    elif temp_pos[1] > end[1]:
                        temp_pos = (temp_pos[0], temp_pos[1] - 1)
                    else:
                        break
                    if temp_pos not in path:
                        path.append(temp_pos)
                return path if path[-1] == end else None
            else:
                return None
        
        return path if path[-1] == end else None

    def init_dynamic_maze(self):
        """Initialize maze for dynamic mode with guaranteed path and initial walls.
        Creates a winding maze path instead of a direct obvious path."""
        # Step 1: Initialize all cells to WALL (LAVA) - start with walls everywhere
        for i in range(GRID_ROWS):
            for j in range(GRID_COLS):
                if (i, j) == self.start or (i, j) == self.goal:
                    continue
                self.grid[i][j] = self.WALL

        # Step 2: Create a winding maze path using visit() function (like regular maze)
        # This creates a complex maze structure, not a direct path
        self.hasVisited = [(1, 1)]  # Start by visiting the top-left corner
        self.visit(1, 1)

        # Step 3: Verify a path exists from start to goal
        # Convert positions to (col, row) format for A*
        start_pos = (self.start[1], self.start[0])
        goal_pos = (self.goal[1], self.goal[0])
        result = self.a_star(start_pos, goal_pos, "manhattan")
        if not result.path or len(result.path) == 0:
            # If no path exists after maze generation, create a minimal winding path
            # Use a more indirect approach - create path in segments with turns
            self._create_winding_path()

        # Step 4: Add more walls to reach target wall density (50% of cells)
        # Get the current path to avoid blocking it
        path_result = self.a_star(start_pos, goal_pos, "manhattan")
        current_path = set(path_result.path) if path_result.path else set()

        # Count current walls
        current_wall_count = 0
        for i in range(GRID_ROWS):
            for j in range(GRID_COLS):
                if self.grid[i][j] == TerrainType.LAVA:
                    current_wall_count += 1

        # Target: 50% of cells as walls
        target_walls = (GRID_ROWS * GRID_COLS) // 2
        walls_needed = max(0, target_walls - current_wall_count)

        # Add walls to random cells not on the path
        wall_count = 0
        attempts = 0
        max_attempts = walls_needed * 10

        while wall_count < walls_needed and attempts < max_attempts:
            attempts += 1
            x = random.randint(0, GRID_COLS - 1)  # x is column
            y = random.randint(0, GRID_ROWS - 1)  # y is row
            pos = (x, y)

            if (pos not in current_path and
                pos != self.start and pos != self.goal and
                self.grid[y][x] != TerrainType.LAVA):
                # Temporarily add wall and verify path still exists
                original = self.grid[y][x]
                self.grid[y][x] = TerrainType.LAVA

                # Verify path still exists
                test_result = self.a_star(start_pos, goal_pos, "manhattan")
                if test_result.path and len(test_result.path) > 0:
                    # Path exists, keep the wall
                    wall_count += 1
                    current_path = set(test_result.path)  # Update path
                else:
                    # Would block path, revert
                    self.grid[y][x] = original

        # Add checkpoints in strategic locations (not in explore mode or dynamic mode)
        self.checkpoints = []
        if self.mode != GameMode.EXPLORE and self.mode != GameMode.DYNAMIC:
            if self.mode == GameMode.MULTI_GOAL:
                num_checkpoints = 5  # 5 tokens for multi-goal mode
            else:
                num_checkpoints = 2

            for _ in range(num_checkpoints):
                attempts = 0
                while attempts < 100:  # More attempts to find valid positions
                    row = random.randint(3, GRID_ROWS-4)
                    col = random.randint(3, GRID_COLS-4)
                    # Checkpoints stored as (row, col) to match start/goal format
                    if (row, col) != self.start and (row, col) != self.goal:
                        # Verify checkpoint is reachable (pathfinding uses (col, row))
                        checkpoint_result = self.a_star((self.start[1], self.start[0]), (col, row), "manhattan")
                        if checkpoint_result.path and len(checkpoint_result.path) > 0:
                            if self.grid[row][col] != TerrainType.LAVA and (row, col) not in self.checkpoints:
                                self.checkpoints.append((row, col))
                                break
                    attempts += 1

    def _create_winding_path(self):
        """Create a winding path from start to goal (not direct)"""
        # Create a path with multiple turns to make it less obvious
        start_x, start_y = self.start[0], self.start[1]
        goal_x, goal_y = self.goal[0], self.goal[1]

        # Ensure start and goal are passable
        self.grid[start_x][start_y] = TerrainType.GRASS
        self.grid[goal_x][goal_y] = TerrainType.GRASS

        # Create a winding path with intermediate waypoints
        # Use 2-3 waypoints to create a non-direct path
        waypoints = []

        # Calculate midpoints with some randomness
        mid_x1 = (start_x + goal_x) // 2 + random.randint(-3, 3)
        mid_y1 = start_y + random.randint(-2, 2)
        mid_x2 = goal_x + random.randint(-2, 2)
        mid_y2 = (start_y + goal_y) // 2 + random.randint(-3, 3)

        # Clamp waypoints to grid bounds
        mid_x1 = max(1, min(GRID_ROWS - 2, mid_x1))
        mid_y1 = max(1, min(GRID_ROWS - 2, mid_y1))
        mid_x2 = max(1, min(GRID_ROWS - 2, mid_x2))
        mid_y2 = max(1, min(GRID_ROWS - 2, mid_y2))

        waypoints = [(mid_x1, mid_y1), (mid_x2, mid_y2)]

        # Create path segments: start -> waypoint1 -> waypoint2 -> goal
        path_points = [(start_x, start_y)] + waypoints + [(goal_x, goal_y)]

        # Connect each segment
        for i in range(len(path_points) - 1):
            x1, y1 = path_points[i]
            x2, y2 = path_points[i + 1]

            # Create path with some randomness (not perfectly straight)
            # Horizontal segment
            start_x_seg, end_x_seg = min(x1, x2), max(x1, x2)
            for x in range(start_x_seg, end_x_seg + 1):
                if 0 <= x < GRID_COLS and 0 <= y1 < GRID_ROWS:
                    if (x, y1) != self.start and (x, y1) != self.goal:
                        self.grid[x][y1] = TerrainType.GRASS

            # Vertical segment
            start_y_seg, end_y_seg = min(y1, y2), max(y1, y2)
            for y in range(start_y_seg, end_y_seg + 1):
                if 0 <= x2 < GRID_ROWS and 0 <= y < GRID_ROWS:
                    if (x2, y) != self.start and (x2, y) != self.goal:
                        self.grid[x2][y] = TerrainType.GRASS

    def get_neighbors(self, pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Get valid neighbors for a position"""
        x, y = pos
        neighbors = []
        grid_cols = len(self.grid[0])
        grid_rows = len(self.grid)
        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid_cols and 0 <= ny < grid_rows:
                if self.grid[ny][nx] != TerrainType.LAVA:
                    neighbors.append((nx, ny))
        return neighbors
    
    def get_terrain_cost(self, pos: Tuple[int, int]) -> float:
        """Get terrain cost at position, accounting for rewards"""
        # pos is (x, y) = (col, row)
        x, y = pos
        base_cost = self.grid[y][x].value
        if pos in self.active_rewards:
            reduction = self.active_rewards[pos][1]
            return max(1, base_cost - reduction)
        return base_cost
    
    def heuristic_manhattan(self, pos: Tuple[int, int], goal: Tuple[int, int]) -> float:
        """Manhattan distance heuristic"""
        return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])
    
    def heuristic_euclidean(self, pos: Tuple[int, int], goal: Tuple[int, int]) -> float:
        """Euclidean distance heuristic"""
        return math.sqrt((pos[0] - goal[0])**2 + (pos[1] - goal[1])**2)
    
    def dijkstra(self, start: Tuple[int, int], goal: Tuple[int, int]) -> PathfindingResult:
        """Dijkstra's Algorithm - Optimal path without heuristic"""
        start_time = time.time()
        frontier = [(0, start)]
        came_from = {start: None}
        cost_so_far = {start: 0}
        explored = set()
        frontier_set = {start}
        heuristic_vals = {}
        
        nodes_explored = 0
        
        while frontier:
            current_cost, current = heapq.heappop(frontier)
            frontier_set.discard(current)
            
            if current == goal:
                path = []
                while current is not None:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                # Store frontier and explored for visualization
                self.explored_nodes.update(explored)
                self.frontier_nodes.update(frontier_set)
                return PathfindingResult(
                    path, cost_so_far[goal], nodes_explored,
                    (time.time() - start_time) * 1000,
                    heuristic_vals
                )
            
            explored.add(current)
            nodes_explored += 1
            
            for next_pos in self.get_neighbors(current):
                terrain_cost = self.get_terrain_cost(next_pos)
                new_cost = cost_so_far[current] + terrain_cost
                
                if next_pos not in cost_so_far or new_cost < cost_so_far[next_pos]:
                    cost_so_far[next_pos] = new_cost
                    heapq.heappush(frontier, (new_cost, next_pos))
                    frontier_set.add(next_pos)
                    came_from[next_pos] = current
                    heuristic_vals[next_pos] = 0  # No heuristic for Dijkstra
        
        # Store frontier and explored even if no path found
        self.explored_nodes.update(explored)
        self.frontier_nodes.update(frontier_set)
        return PathfindingResult([], 0, nodes_explored, (time.time() - start_time) * 1000, heuristic_vals)
    
    def a_star(self, start: Tuple[int, int], goal: Tuple[int, int], 
               heuristic_type: str = "manhattan") -> PathfindingResult:
        """A* pathfinding with selectable heuristic"""
        start_time = time.time()
        heuristic = self.heuristic_manhattan if heuristic_type == "manhattan" else self.heuristic_euclidean
        
        frontier = [(0, start)]
        came_from = {start: None}
        cost_so_far = {start: 0}
        explored = set()
        frontier_set = {start}
        heuristic_vals = {}
        
        nodes_explored = 0
        
        while frontier:
            _, current = heapq.heappop(frontier)
            frontier_set.discard(current)
            
            if current == goal:
                path = []
                while current is not None:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                # Store frontier and explored for visualization
                self.explored_nodes.update(explored)
                self.frontier_nodes.update(frontier_set)
                return PathfindingResult(
                    path, cost_so_far[goal], nodes_explored,
                    (time.time() - start_time) * 1000,
                    heuristic_vals
                )
            
            explored.add(current)
            nodes_explored += 1
            
            for next_pos in self.get_neighbors(current):
                terrain_cost = self.get_terrain_cost(next_pos)
                new_cost = cost_so_far[current] + terrain_cost
                
                if next_pos not in cost_so_far or new_cost < cost_so_far[next_pos]:
                    cost_so_far[next_pos] = new_cost
                    h_val = heuristic(next_pos, goal)
                    priority = new_cost + h_val
                    heapq.heappush(frontier, (priority, next_pos))
                    frontier_set.add(next_pos)
                    came_from[next_pos] = current
                    heuristic_vals[next_pos] = h_val
        
        # Store frontier and explored even if no path found
        self.explored_nodes.update(explored)
        self.frontier_nodes.update(frontier_set)
        return PathfindingResult([], 0, nodes_explored, (time.time() - start_time) * 1000, heuristic_vals)
    
    def bidirectional_a_star(self, start: Tuple[int, int], goal: Tuple[int, int]) -> PathfindingResult:
        """Bidirectional A* - Search from both directions"""
        start_time = time.time()
        
        # Forward search
        frontier_fwd = [(0, start)]
        came_from_fwd = {start: None}
        cost_so_far_fwd = {start: 0}
        explored_fwd = set()
        frontier_set_fwd = {start}
        
        # Backward search
        frontier_bwd = [(0, goal)]
        came_from_bwd = {goal: None}
        cost_so_far_bwd = {goal: 0}
        explored_bwd = set()
        frontier_set_bwd = {goal}
        
        nodes_explored = 0
        best_cost = float('inf')
        meeting_point = None
        
        while frontier_fwd and frontier_bwd:
            # Forward step
            if frontier_fwd:
                _, current_fwd = heapq.heappop(frontier_fwd)
                frontier_set_fwd.discard(current_fwd)
                explored_fwd.add(current_fwd)
                nodes_explored += 1
                
                if current_fwd in explored_bwd:
                    total_cost = cost_so_far_fwd[current_fwd] + cost_so_far_bwd[current_fwd]
                    if total_cost < best_cost:
                        best_cost = total_cost
                        meeting_point = current_fwd
                
                for next_pos in self.get_neighbors(current_fwd):
                    terrain_cost = self.get_terrain_cost(next_pos)
                    new_cost = cost_so_far_fwd[current_fwd] + terrain_cost
                    
                    if next_pos not in cost_so_far_fwd or new_cost < cost_so_far_fwd[next_pos]:
                        cost_so_far_fwd[next_pos] = new_cost
                        priority = new_cost + self.heuristic_manhattan(next_pos, goal)
                        heapq.heappush(frontier_fwd, (priority, next_pos))
                        frontier_set_fwd.add(next_pos)
                        came_from_fwd[next_pos] = current_fwd
            
            # Backward step
            if frontier_bwd:
                _, current_bwd = heapq.heappop(frontier_bwd)
                frontier_set_bwd.discard(current_bwd)
                explored_bwd.add(current_bwd)
                nodes_explored += 1
                
                if current_bwd in explored_fwd:
                    total_cost = cost_so_far_fwd[current_bwd] + cost_so_far_bwd[current_bwd]
                    if total_cost < best_cost:
                        best_cost = total_cost
                        meeting_point = current_bwd
                
                for next_pos in self.get_neighbors(current_bwd):
                    terrain_cost = self.get_terrain_cost(next_pos)
                    new_cost = cost_so_far_bwd[current_bwd] + terrain_cost
                    
                    if next_pos not in cost_so_far_bwd or new_cost < cost_so_far_bwd[next_pos]:
                        cost_so_far_bwd[next_pos] = new_cost
                        priority = new_cost + self.heuristic_manhattan(next_pos, start)
                        heapq.heappush(frontier_bwd, (priority, next_pos))
                        frontier_set_bwd.add(next_pos)
                        came_from_bwd[next_pos] = current_bwd
            
            if meeting_point:
                # Reconstruct path
                path_fwd = []
                current = meeting_point
                while current is not None:
                    path_fwd.append(current)
                    current = came_from_fwd.get(current)
                path_fwd.reverse()
                
                path_bwd = []
                current = came_from_bwd.get(meeting_point)
                while current is not None:
                    path_bwd.append(current)
                    current = came_from_bwd.get(current)
                
                full_path = path_fwd + path_bwd
                # Store frontier and explored for visualization
                self.explored_nodes.update(explored_fwd)
                self.explored_nodes.update(explored_bwd)
                self.frontier_nodes.update(frontier_set_fwd)
                self.frontier_nodes.update(frontier_set_bwd)
                return PathfindingResult(
                    full_path, best_cost, nodes_explored,
                    (time.time() - start_time) * 1000,
                    {}
                )
        
        # Store frontier and explored even if no path found
        self.explored_nodes.update(explored_fwd)
        self.explored_nodes.update(explored_bwd)
        self.frontier_nodes.update(frontier_set_fwd)
        self.frontier_nodes.update(frontier_set_bwd)
        return PathfindingResult([], 0, nodes_explored, (time.time() - start_time) * 1000, {})
    
    def multi_goal_search(self, start: Tuple[int, int], goals: List[Tuple[int, int]]) -> PathfindingResult:
        """Multi-objective search - Visit all checkpoints then goal"""
        if not goals:
            return PathfindingResult([], 0, 0, 0, {})
        
        start_time = time.time()
        current = start
        total_path = [current]
        total_cost = 0
        total_nodes = 0
        remaining_goals = list(goals)
        
        while remaining_goals:
            # Find nearest unvisited goal using A*
            best_goal = None
            best_path = None
            best_cost = float('inf')
            
            for goal in remaining_goals:
                result = self.a_star(current, goal, "manhattan")
                if result.path and result.cost < best_cost:
                    best_cost = result.cost
                    best_goal = goal
                    best_path = result.path
                    total_nodes += result.nodes_explored
            
            if not best_path:
                return PathfindingResult([], 0, total_nodes, (time.time() - start_time) * 1000, {})
            
            # Add path (skip first to avoid duplicate)
            total_path.extend(best_path[1:])
            total_cost += best_cost
            current = best_goal
            remaining_goals.remove(best_goal)
        
        return PathfindingResult(
            total_path, total_cost, total_nodes,
            (time.time() - start_time) * 1000,
            {}
        )
    
    def compute_ai_path(self):
        """Compute AI path using selected algorithm"""
        self.ai_computing = True
        
        # Clear previous visualization data
        self.explored_nodes = set()
        self.frontier_nodes = set()
        
        # In non-AI Duel modes, compute path from player's current position
        # In AI Duel mode, compute from AI's position
        if self.mode == GameMode.AI_DUEL:
            # Convert from [row, col] to (col, row) for pathfinding
            start_pos = (self.ai_pos[1], self.ai_pos[0])
        else:
            # Convert from [row, col] to (col, row) for pathfinding
            start_pos = (self.player_pos[1], self.player_pos[0])
        
        # Convert goal from (row, col) to (col, row) for pathfinding
        goal_pos = (self.goal[1], self.goal[0])
        
        # Check if Level mode with token requirements (use multi-goal search for toggle path)
        required_tokens = self.level_token_counts.get(self.current_level, 0) if self.mode == GameMode.LEVEL else 0
        unvisited_checkpoints = [cp for cp in self.checkpoints if cp not in self.visited_checkpoints]
        
        # Use multi-goal search if Level mode with tokens OR if MULTI_GOAL algorithm
        if self.mode == GameMode.LEVEL and required_tokens > 0 and len(unvisited_checkpoints) > 0:
            # Level mode with uncollected tokens: use multi-goal to guide through tokens
            goals_list = [(g[1], g[0]) for g in unvisited_checkpoints] + [goal_pos]
            result = self.multi_goal_search(start_pos, goals_list)
        elif self.algorithm == Algorithm.DIJKSTRA:
            result = self.dijkstra(start_pos, goal_pos)
        elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
            result = self.a_star(start_pos, goal_pos, "manhattan")
        elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
            result = self.a_star(start_pos, goal_pos, "euclidean")
        elif self.algorithm == Algorithm.BIDIRECTIONAL:
            result = self.bidirectional_a_star(start_pos, goal_pos)
        elif self.algorithm == Algorithm.MULTI_GOAL:
            # Convert checkpoints and goal from (row, col) to (col, row)
            # Filter out already visited checkpoints so path doesn't guide to collected tokens
            goals_list = [(g[1], g[0]) for g in unvisited_checkpoints] + [goal_pos]
            result = self.multi_goal_search(start_pos, goals_list)
        else:
            result = self.a_star(start_pos, goal_pos, "manhattan")
        
        self.pathfinding_result = result
        # Only update path if we got a valid result
        if result and result.path and len(result.path) > 0:
            self.ai_path = result.path
            self.current_ai_path = result.path.copy()
            self.heuristic_values = result.heuristic_values
        # If pathfinding fails, keep the existing path (don't clear it)
        # This prevents the path from disappearing unexpectedly
        elif not self.ai_path or len(self.ai_path) == 0:
            # Only clear if we don't have an existing path
            self.ai_path = []
            self.current_ai_path = []
            self.heuristic_values = {}
        
        self.ai_cost = 0  # Reset, will accumulate during movement
        
        # Frontier and explored nodes are now set by the pathfinding algorithms
        
        self.ai_computing = False
    
    def compute_all_algorithms_comparison(self):
        """Run all algorithms and compare results (for extension feature)"""
        self.comparison_results = {}
        algorithms_to_test = [
            Algorithm.DIJKSTRA,
            Algorithm.ASTAR_MANHATTAN,
            Algorithm.ASTAR_EUCLIDEAN,
            Algorithm.BIDIRECTIONAL
        ]
        
        for algo in algorithms_to_test:
            old_algo = self.algorithm
            self.algorithm = algo
            self.compute_ai_path()
            self.comparison_results[algo] = self.pathfinding_result
            self.algorithm = old_algo
        
        # Restore original algorithm
        self.compute_ai_path()
    
    def check_player_stuck(self) -> bool:
        """Check if player is stuck (can't reach goal)"""
        if len(self.last_player_positions) < 5:
            return False
        
        # Check if player has been in same area
        recent_positions = list(self.last_player_positions)
        if len(set(recent_positions)) <= 2:
            # Check if path to goal exists
            result = self.a_star(tuple(self.player_pos), self.goal, "manhattan")
            return len(result.path) == 0
        
        return False
    
    def check_player_blocked(self) -> bool:
        """Check if player is completely blocked from reaching goal (no path exists)"""
        if self.game_over:
            return False
        
        # Check if path to goal exists
        # Convert player_pos from [row, col] to (col, row) for A*
        player_xy = (self.player_pos[1], self.player_pos[0])
        # Convert goal from (row, col) to (col, row) for A*
        goal_xy = (self.goal[1], self.goal[0])
        result = self.a_star(player_xy, goal_xy, "manhattan")
        return len(result.path) == 0
    
    def start_countdown(self):
        """Begin (or restart) the AI Duel countdown fresh."""
        self.countdown_active = True
        self.countdown_phase = 3
        self.countdown_start_time = None  # Will be set on first update frame

    def _record_trail(self, trail_list, pos: Tuple[int, int]):
        """Track movement history for glowing trail rendering."""
        if not trail_list or trail_list[-1] != pos:
            trail_list.append(pos)
        max_length = getattr(self, "trail_max_length", GRID_ROWS * GRID_COLS)
        if len(trail_list) > max_length:
            trail_list.pop(0)

    def _get_countdown_font(self, size: int) -> pygame.font.Font:
        """Retrieve cached countdown fonts to avoid reloading every frame."""
        if not hasattr(self, '_countdown_font_cache'):
            self._countdown_font_cache = {}
        cache_key = (size, getattr(self, 'countdown_font_name', None), getattr(self, 'countdown_font_path', None))
        if cache_key not in self._countdown_font_cache:
            try:
                if getattr(self, 'countdown_font_name', None):
                    font = pygame.font.SysFont(self.countdown_font_name, size)
                elif getattr(self, 'countdown_font_path', None):
                    font = pygame.font.Font(self.countdown_font_path, size)
                elif getattr(self, 'countdown_font_path_original', None):
                    font = pygame.font.Font(self.countdown_font_path_original, size)
                else:
                    font = pygame.font.Font(None, size)
            except Exception:
                font = pygame.font.Font(None, size)
            self._countdown_font_cache[cache_key] = font
        return self._countdown_font_cache[cache_key]

    def move_player(self, dx: int, dy: int):
        """Move player if valid"""
        if self.game_over:
            return
        
        # Prevent movement during countdown in AI Duel mode
        if self.mode == GameMode.AI_DUEL and self.countdown_active:
            return
        
        new_row = self.player_pos[0] + dx
        new_col = self.player_pos[1] + dy
        
        # Use dynamic grid size for bounds checking
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        if 0 <= new_row < grid_rows and 0 <= new_col < grid_cols:
            if self.grid[new_row][new_col] != TerrainType.LAVA:
                # Calculate movement cost
                # get_terrain_cost expects (col, row) format
                terrain_cost = self.get_terrain_cost((new_col, new_row))
                self.player_cost += terrain_cost
                
                # Energy system (explore and multigoal modes)
                if self.energy_system and (self.mode == GameMode.EXPLORE or self.mode == GameMode.MULTI_GOAL):
                    energy_cost = terrain_cost  # Use full path cost
                    if self.player_energy < energy_cost:
                        return  # Can't move without energy
                    self.player_energy -= energy_cost
                    # Check for game over if energy runs out
                    if self.player_energy <= 0:
                        self.game_over = True
                        self.winner = "AI"
                        self.game_over_reason = "Out of energy"
                
                self.player_pos = [new_row, new_col]
                self.player_path.append(tuple(self.player_pos))
                self._record_trail(self.player_trail, tuple(self.player_pos))
                # Clear hint when player moves
                self.hint_position = None
                self.last_player_positions.append(tuple(self.player_pos))
                # Update player direction for Pacman facing
                self.player_direction = (dx, dy)
                
                # Check for checkpoint (not in explore mode) - do this BEFORE recomputing path
                if self.mode != GameMode.EXPLORE and tuple(self.player_pos) in self.checkpoints:
                    if tuple(self.player_pos) not in self.visited_checkpoints:
                        self.visited_checkpoints.add(tuple(self.player_pos))
                        # Reward for checkpoint
                        if self.rewards_active:
                            self.active_rewards[tuple(self.player_pos)] = (300, 2)  # 5 seconds, -2 cost
                
                # Recompute path if toggle path is active (for non-AI Duel modes)
                # This is done AFTER checking checkpoints so visited ones are excluded from path
                if self.show_ai_path and self.mode != GameMode.AI_DUEL:
                    self.compute_ai_path()
                
                # Check for goal
                if tuple(self.player_pos) == self.goal:
                    # In multi-goal mode, check if all checkpoints visited
                    if self.mode == GameMode.MULTI_GOAL:
                        if len(self.visited_checkpoints) < len(self.checkpoints):
                            return  # Must visit all checkpoints first
                    
                    # Level Mode progression
                    if self.mode == GameMode.LEVEL:
                        # Check if all tokens collected for Medium and Hard levels
                        required_tokens = self.level_token_counts.get(self.current_level, 0)
                        if required_tokens > 0 and len(self.visited_checkpoints) < required_tokens:
                            return  # Must collect all tokens first
                        
                        if self.current_level < 3:
                            # Advance to next level
                            self.current_level += 1
                            
                            # Update grid size for new level
                            if self.current_level == 2:
                                self.level_grid_size = 30  # Medium
                                self.level_announcement_text = "LEVEL 2 - MEDIUM"
                                self.level_instruction_text = "COLLECT ALL 10 TOKENS"
                                self.level_instruction_subtext = "before reaching the goal!"
                                self.level_instruction_active = True
                            elif self.current_level == 3:
                                self.level_grid_size = 35  # Hard
                                self.level_announcement_text = "LEVEL 3 - HARD"
                                self.level_instruction_text = "COLLECT ALL 15 TOKENS"
                                self.level_instruction_subtext = "Walls shift! Terrain changes! Stay alert!"
                                self.level_instruction_active = True
                            
                            # Calculate new cell size
                            self.level_cell_size = min(32, 768 // self.level_grid_size)
                            
                            # Recreate grid with new size
                            grid_rows = self.level_grid_size
                            grid_cols = self.level_grid_size
                            self.grid = [[TerrainType.GRASS for _ in range(grid_cols)] for _ in range(grid_rows)]
                            self.start = (1, 1)
                            self.goal = (grid_rows - 2, grid_cols - 2)
                            
                            # Reset game state for next level
                            self.player_pos = list(self.start)
                            self.ai_pos = list(self.start)
                            self.player_path = []
                            self.player_cost = 0
                            self.visited_checkpoints = set()
                            if self.energy_system:
                                self.player_energy = self.max_energy
                            
                            # Regenerate maze with new size
                            self.init_maze()
                            
                            # Start level announcement
                            self.level_announcement_active = True
                            self.level_announcement_start_time = None
                            return
                        else:
                            # Completed all levels
                            self.game_over = True
                            self.winner = "Player"
                            self.game_over_reason = "All levels completed!"
                            return
                    
                    self.game_over = True
                    self.winner = "Player"
                    self.game_over_reason = "Reached goal"
                
                # Recompute AI path in dynamic mode when player moves
                # This ensures the path adapts to player's new position and current algorithm
                if self.mode == GameMode.DYNAMIC and self.show_ai_path:
                    self.compute_ai_path()
    
    def move_ai(self):
        """Move AI one step along computed path"""
        if self.game_over or not self.current_ai_path or len(self.current_ai_path) <= 1:
            return
        
        # Prevent AI movement during countdown in AI Duel mode
        if self.mode == GameMode.AI_DUEL and self.countdown_active:
            return
        
        # next_pos is in (col, row) format from pathfinding
        next_pos = self.current_ai_path[1]
        terrain_cost = self.get_terrain_cost(next_pos)
        self.ai_cost += terrain_cost
        
        # Convert from (col, row) to [row, col] for ai_pos
        self.ai_pos = [next_pos[1], next_pos[0]]
        self._record_trail(self.ai_trail, tuple(self.ai_pos))
        self.current_ai_path.pop(0)
        
        # Check if AI reached goal (goal is in (row, col) format)
        if tuple(self.ai_pos) == self.goal:
            self.game_over = True
            self.winner = "AI"
            self.game_over_reason = "AI reached goal"
        
        # Recompute path if in dynamic mode and path becomes invalid
        if self.mode == GameMode.DYNAMIC:
            # Check if current path is still valid (next position is not blocked)
            if len(self.current_ai_path) > 1:
                next_pos = self.current_ai_path[1]
                if self.grid[next_pos[1]][next_pos[0]] == TerrainType.LAVA:
                    # Path blocked, recalculate
                    self.compute_ai_path()
            elif len(self.current_ai_path) <= 1:
                # No valid path, recalculate
                self.compute_ai_path()
    
    def add_dynamic_obstacle(self):
        """Add obstacles strategically along player's path to make it extremely difficult"""
        # Calculate player's current optimal path to goal
        # Convert player_pos from [row, col] to (col, row) for A*
        player_xy = (self.player_pos[1], self.player_pos[0])
        # Convert goal from (row, col) to (col, row) for A*
        goal_xy = (self.goal[1], self.goal[0])
        player_path_result = self.a_star(player_xy, goal_xy, "manhattan")
        
        if not player_path_result.path or len(player_path_result.path) <= 2:
            # Player is at goal or very close, or no path exists
            return
        
        player_path = player_path_result.path
        obstacles_added = 0
        max_obstacles = 5  # Place more obstacles per cycle for extreme difficulty
        
        # Strategy: Block key positions along the player's path - more aggressive
        # Focus on positions that are 0-6 steps ahead of the player (closer = more dangerous)
        path_start_idx = max(0, min(1, len(player_path) - 1))  # Start blocking immediately (0-1 steps ahead)
        path_end_idx = min(len(player_path) - 1, path_start_idx + 7)  # Block up to 7 steps ahead
        
        # Get candidate positions from the player's path
        candidate_positions = []
        for idx in range(path_start_idx, path_end_idx):
            if idx < len(player_path):
                pos = player_path[idx]
                # Only consider positions that aren't already obstacles
                if (self.grid[pos[1]][pos[0]] != TerrainType.LAVA and 
                    pos != self.start and pos != self.goal and 
                    pos not in self.checkpoints and
                    pos not in self.obstacle_history[-3:]):
                    candidate_positions.append((idx, pos))
        
        # Sort by distance from player (closer = more disruptive)
        candidate_positions.sort(key=lambda x: x[0])
        
        # Place obstacles on the most critical path positions
        for idx, pos in candidate_positions[:max_obstacles]:
            x, y = pos[0], pos[1]
            
            # Verify this won't completely block all paths (leave some hope)
            # Temporarily place obstacle to test
            original_terrain = self.grid[y][x]
            self.grid[y][x] = TerrainType.LAVA
            
            # Check if alternative path still exists
            can_reach = False
            try:
                # Convert positions for A* (expects x, y format)
                player_xy = (self.player_pos[1], self.player_pos[0])
                goal_xy = (self.goal[1], self.goal[0])
                result = self.a_star(player_xy, goal_xy, "manhattan")
                if result.path and len(result.path) > 0:
                    # Allow if alternative path exists (even if longer)
                    # Make it extremely difficult by allowing up to 3x longer path (stricter)
                    if len(result.path) <= len(player_path) * 3:
                        can_reach = True
            except:
                pass
            
            # Restore original terrain if we're not placing obstacle
            if not can_reach and obstacles_added == 0:
                # Always place at least one obstacle even if it makes path harder
                can_reach = True
            elif not can_reach:
                # Restore if we already placed obstacles and this would block completely
                self.grid[y][x] = original_terrain
                continue
            
            # Obstacle is already placed from the test above, just record it
            if can_reach:
                self.obstacle_history.append(pos)
                obstacles_added += 1
                
                # Recompute AI path immediately when obstacle appears
                if self.mode == GameMode.DYNAMIC or self.mode == GameMode.AI_DUEL:
                    self.compute_ai_path()
                
                    if obstacles_added >= max_obstacles:
                        break
        
        # After placing obstacles, check if player is now completely blocked
        if self.mode == GameMode.DYNAMIC and obstacles_added > 0:
            if self.check_player_blocked():
                self.game_over = True
                self.winner = "AI"
                self.game_over_reason = "Blocked by obstacles - No path to goal"
    
    def update_hard_mode_terrain(self):
        """Shift terrain types randomly in Hard mode (Level 3) while keeping path viable"""
        if self.mode != GameMode.LEVEL or self.current_level != 3:
            return
        
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        # Pick 3-5 random cells to change terrain (not lava, not start/goal/checkpoints)
        changes_made = 0
        max_changes = random.randint(3, 5)
        attempts = 0
        
        while changes_made < max_changes and attempts < 50:
            row = random.randint(2, grid_rows - 3)
            col = random.randint(2, grid_cols - 3)
            pos = (row, col)
            
            if pos == self.start or pos == self.goal or pos in self.checkpoints:
                attempts += 1
                continue
            if pos == tuple(self.player_pos):
                attempts += 1
                continue
            if self.grid[row][col] == TerrainType.LAVA:
                attempts += 1
                continue
            
            # Change to a different passable terrain
            current = self.grid[row][col]
            terrain_choices = [TerrainType.GRASS, TerrainType.WATER, TerrainType.MUD]
            terrain_choices = [t for t in terrain_choices if t != current]
            if terrain_choices:
                self.grid[row][col] = random.choice(terrain_choices)
                changes_made += 1
            attempts += 1
    
    def update_hard_mode_walls(self):
        """Shift lava walls in Hard mode (Level 3) while ensuring path to goal exists"""
        if self.mode != GameMode.LEVEL or self.current_level != 3:
            return
        
        grid_rows = len(self.grid)
        grid_cols = len(self.grid[0])
        
        # Get current path to goal
        player_xy = (self.player_pos[1], self.player_pos[0])
        goal_xy = (self.goal[1], self.goal[0])
        current_path_result = self.a_star(player_xy, goal_xy, "manhattan")
        
        if not current_path_result.path:
            return  # No path exists, don't make it worse
        
        current_path_set = set(current_path_result.path)
        
        # Try to add 1-2 new lava walls
        walls_added = 0
        max_new_walls = random.randint(1, 2)
        attempts = 0
        
        while walls_added < max_new_walls and attempts < 30:
            row = random.randint(2, grid_rows - 3)
            col = random.randint(2, grid_cols - 3)
            pos = (row, col)
            pos_xy = (col, row)
            
            if pos == self.start or pos == self.goal or pos in self.checkpoints:
                attempts += 1
                continue
            if pos == tuple(self.player_pos):
                attempts += 1
                continue
            if self.grid[row][col] == TerrainType.LAVA:
                attempts += 1
                continue
            # Don't block the current path directly
            if pos_xy in current_path_set:
                attempts += 1
                continue
            
            # Temporarily add wall and check if path still exists
            original = self.grid[row][col]
            self.grid[row][col] = TerrainType.LAVA
            
            test_result = self.a_star(player_xy, goal_xy, "manhattan")
            if test_result.path and len(test_result.path) > 0:
                # Path still exists, keep the wall
                walls_added += 1
            else:
                # Would block player, revert
                self.grid[row][col] = original
            attempts += 1
        
        # Also remove 1-2 existing lava walls to open new paths
        walls_removed = 0
        max_removals = random.randint(1, 2)
        attempts = 0
        
        while walls_removed < max_removals and attempts < 30:
            row = random.randint(2, grid_rows - 3)
            col = random.randint(2, grid_cols - 3)
            pos = (row, col)
            
            if pos == self.start or pos == self.goal:
                attempts += 1
                continue
            if self.grid[row][col] != TerrainType.LAVA:
                attempts += 1
                continue
            
            # Convert lava to random passable terrain
            self.grid[row][col] = random.choice([TerrainType.GRASS, TerrainType.WATER, TerrainType.MUD])
            walls_removed += 1
            attempts += 1
        
        # Recompute path after wall changes
        if walls_added > 0 or walls_removed > 0:
            if self.show_ai_path:
                self.compute_ai_path()

    def _find_alternative_path(self, start: Tuple[int, int], goal: Tuple[int, int], 
                                exclude_cells: Set[Tuple[int, int]], algorithm: Algorithm) -> Optional[List[Tuple[int, int]]]:
        """Find an alternative path that avoids certain cells (to ensure path diversity).
        Returns a path that shares minimal cells with the excluded set."""
        # Temporarily block the excluded cells to force a different route
        original_terrain = {}
        for pos in exclude_cells:
            if pos != start and pos != goal:
                original_terrain[pos] = self.grid[pos[1]][pos[0]]
                self.grid[pos[1]][pos[0]] = TerrainType.LAVA
        
        # Try to find a path avoiding the excluded cells
        try:
            if algorithm == Algorithm.DIJKSTRA:
                result = self.dijkstra(start, goal)
            elif algorithm == Algorithm.ASTAR_MANHATTAN:
                result = self.a_star(start, goal, "manhattan")
            elif algorithm == Algorithm.ASTAR_EUCLIDEAN:
                result = self.a_star(start, goal, "euclidean")
            elif algorithm == Algorithm.BIDIRECTIONAL:
                result = self.bidirectional_a_star(start, goal)
            else:
                result = self.a_star(start, goal, "manhattan")
            
            alternative_path = result.path if result and result.path else None
        except:
            alternative_path = None
        
        # Restore original terrain
        for pos, terrain in original_terrain.items():
            self.grid[pos[1]][pos[0]] = terrain
        
        return alternative_path
    
    def _count_paths(self, start: Tuple[int, int], goal: Tuple[int, int], algorithm: Algorithm) -> int:
        """Count how many distinct paths exist from start to goal.
        Returns 2 if at least 2 different paths exist, 1 if only one path exists, 0 if no path."""
        # Get primary path using the specified algorithm
        if algorithm == Algorithm.DIJKSTRA:
            primary_result = self.dijkstra(start, goal)
        elif algorithm == Algorithm.ASTAR_MANHATTAN:
            primary_result = self.a_star(start, goal, "manhattan")
        elif algorithm == Algorithm.ASTAR_EUCLIDEAN:
            primary_result = self.a_star(start, goal, "euclidean")
        elif algorithm == Algorithm.BIDIRECTIONAL:
            primary_result = self.bidirectional_a_star(start, goal)
        else:
            primary_result = self.a_star(start, goal, "manhattan")
        
        if not primary_result or not primary_result.path or len(primary_result.path) == 0:
            return 0
        
        primary_path_set = set(primary_result.path)
        
        # Try to find an alternative path by temporarily blocking part of the primary path
        # Exclude middle portion (30-70% of path) to force a different route
        path_len = len(primary_result.path)
        exclude_start = max(1, path_len // 3)
        exclude_end = min(path_len - 1, path_len * 2 // 3)
        exclude_set = set(primary_result.path[exclude_start:exclude_end])
        
        alternative_path = self._find_alternative_path(start, goal, exclude_set, algorithm)
        
        if alternative_path and len(alternative_path) > 0:
            alternative_set = set(alternative_path)
            # Check if paths are sufficiently different (share less than 60% of cells)
            # This ensures algorithms can show different path choices
            overlap = len(primary_path_set & alternative_set)
            min_path_len = min(len(primary_path_set), len(alternative_set))
            if min_path_len > 0 and overlap / min_path_len < 0.6:
                return 2  # Two distinct paths exist
        
        # If we can't find a clearly different path, check if there are multiple routes
        # by trying with a different algorithm (as a fallback check)
        # This helps ensure path diversity for algorithm comparison
        try:
            # Try with a different heuristic to see if we get a different path
            if algorithm == Algorithm.ASTAR_MANHATTAN:
                alt_result = self.a_star(start, goal, "euclidean")
            elif algorithm == Algorithm.ASTAR_EUCLIDEAN:
                alt_result = self.a_star(start, goal, "manhattan")
            else:
                alt_result = self.a_star(start, goal, "manhattan")
            
            if alt_result and alt_result.path and len(alt_result.path) > 0:
                alt_set = set(alt_result.path)
                if alt_set != primary_path_set:
                    # Different path found with different algorithm
                    return 2
        except:
            pass
        
        return 1  # Only one path found (or paths are too similar)
    
    def update_dynamic_walls(self):
        """Update walls in dynamic mode: walls appear and disappear.
        Strategically redirects players to longer paths to make the journey harder.
        Path dynamically changes as walls block and unblock different routes.
        Ensures walls are at least one cell away from player and ALWAYS maintains
        at least TWO clear paths to the goal to showcase algorithm differences.
        Never deliberately blocks the player."""
        if self.mode != GameMode.DYNAMIC:
            return
        
        if self.game_over:
            return
        
        # Convert player_pos from [row, col] to (col, row) for pathfinding
        player_pos = (self.player_pos[1], self.player_pos[0])
        # Convert goal from (row, col) to (col, row) for pathfinding
        goal_pos = (self.goal[1], self.goal[0])
        
        # Get current optimal path using the selected algorithm
        if self.algorithm == Algorithm.DIJKSTRA:
            primary_path_result = self.dijkstra(player_pos, goal_pos)
        elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
            primary_path_result = self.a_star(player_pos, goal_pos, "manhattan")
        elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
            primary_path_result = self.a_star(player_pos, goal_pos, "euclidean")
        elif self.algorithm == Algorithm.BIDIRECTIONAL:
            primary_path_result = self.bidirectional_a_star(player_pos, goal_pos)
        else:
            primary_path_result = self.a_star(player_pos, goal_pos, "manhattan")
        
        if not primary_path_result.path or len(primary_path_result.path) == 0:
            return  # No path exists, don't make changes
        
        primary_path = set(primary_path_result.path)
        primary_path_length = len(primary_path_result.path)
        
        # Strategy: Make it harder by redirecting to longer paths
        # Change 8-12 cells per update for more visible wall shifting
        num_changes = random.randint(8, 12)
        changes_made = 0
        attempts = 0
        max_attempts = num_changes * 25
        
        # Find passable cells near the current path that could become walls
        # This will force the player to take a detour
        path_adjacent_candidates = []
        for i in range(GRID_ROWS):
            for j in range(GRID_COLS):
                pos = (i, j)
                if (pos != self.start and pos != self.goal and 
                    pos not in self.checkpoints and
                    pos not in primary_path and  # Never block current path directly
                    self.grid[i][j] != TerrainType.LAVA):
                    # Calculate Manhattan distance from player
                    distance_from_player = abs(i - player_pos[0]) + abs(j - player_pos[1])
                    # Must be at least 2 cells away (distance >= 2)
                    if distance_from_player >= 2:
                        # Check if this cell is adjacent to the current path (good candidate for blocking)
                        is_adjacent_to_path = False
                        for path_pos in primary_path:
                            if abs(i - path_pos[0]) + abs(j - path_pos[1]) == 1:
                                is_adjacent_to_path = True
                                break
                        if is_adjacent_to_path:
                            path_adjacent_candidates.append(pos)
        
        # Find passable cells that are NOT on or near the path (safe to block)
        safe_passable_candidates = []
        for i in range(GRID_ROWS):
            for j in range(GRID_COLS):
                pos = (i, j)
                if (pos != self.start and pos != self.goal and 
                    pos not in self.checkpoints and
                    pos not in primary_path and
                    self.grid[i][j] != TerrainType.LAVA):
                    distance_from_player = abs(i - player_pos[0]) + abs(j - player_pos[1])
                    if distance_from_player >= 3:  # Further away is safer
                        # Check if NOT adjacent to path
                        is_adjacent_to_path = False
                        for path_pos in primary_path:
                            if abs(i - path_pos[0]) + abs(j - path_pos[1]) <= 1:
                                is_adjacent_to_path = True
                                break
                        if not is_adjacent_to_path:
                            safe_passable_candidates.append(pos)
        
        # Find wall cells that could become passable (create alternative longer paths)
        wall_candidates = []
        for i in range(GRID_ROWS):
            for j in range(GRID_COLS):
                pos = (i, j)
                if (pos != self.start and pos != self.goal and
                    pos not in self.checkpoints and
                    self.grid[i][j] == TerrainType.LAVA):
                    distance_from_player = abs(i - player_pos[0]) + abs(j - player_pos[1])
                    if distance_from_player >= 2:
                        wall_candidates.append(pos)
        
        # STRATEGY: Redirect player to longer paths
        # 1. Block cells adjacent to current path (forces detour)
        # 2. Open walls in different areas (creates alternative longer paths)
        # 3. Block some safe cells (makes journey longer)
        
        # PRIORITY 1: Block cells adjacent to current path (forces player to take detour)
        # This is the key to making it harder - redirects the player
        adjacent_to_close = min(2, len(path_adjacent_candidates), num_changes // 2)
        for _ in range(adjacent_to_close):
            if not path_adjacent_candidates or attempts >= max_attempts:
                break
            attempts += 1
            
            pos = random.choice(path_adjacent_candidates)
            path_adjacent_candidates.remove(pos)
            row, col = pos[0], pos[1]
            
            # Temporarily convert to wall
            original = self.grid[row][col]
            self.grid[row][col] = TerrainType.LAVA
            
            # Verify alternative path exists (should be longer now)
            if self.algorithm == Algorithm.DIJKSTRA:
                test_result = self.dijkstra(player_pos, goal_pos)
            elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
                test_result = self.a_star(player_pos, goal_pos, "manhattan")
            elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
                test_result = self.a_star(player_pos, goal_pos, "euclidean")
            elif self.algorithm == Algorithm.BIDIRECTIONAL:
                test_result = self.bidirectional_a_star(player_pos, goal_pos)
            else:
                test_result = self.a_star(player_pos, goal_pos, "manhattan")
            
            # CRITICAL: Verify at least 2 paths exist after blocking
            # Check path count AFTER the change to ensure we still have 2 paths
            if test_result.path and len(test_result.path) > 0:
                path_count = self._count_paths(player_pos, goal_pos, self.algorithm)
                if path_count >= 2:
                    # Alternative path exists and we have at least 2 paths, keep the change
                    changes_made += 1
                    primary_path = set(test_result.path)  # Update current path
                else:
                    # Would reduce paths below 2, revert immediately
                    self.grid[row][col] = original
            else:
                # No path exists, revert immediately
                self.grid[row][col] = original
        
        # PRIORITY 2: Open walls in strategic locations to create alternative paths
        # This is CRITICAL to ensure at least 2 paths exist for algorithm comparison
        # Open more walls to guarantee path diversity
        walls_to_open = min(3, len(wall_candidates), max(2, num_changes - changes_made))
        for _ in range(walls_to_open):
            if not wall_candidates or attempts >= max_attempts:
                        break
            attempts += 1
            
            pos = random.choice(wall_candidates)
            wall_candidates.remove(pos)
            row, col = pos[0], pos[1]
            
            # Temporarily convert wall to passable terrain
            original = self.grid[row][col]
            rand = random.random()
            if rand < 0.6:
                new_terrain = TerrainType.GRASS
            elif rand < 0.85:
                new_terrain = TerrainType.WATER
            else:
                new_terrain = TerrainType.MUD
            self.grid[row][col] = new_terrain
            
            # Verify at least 2 paths exist (opening walls should help)
            if self.algorithm == Algorithm.DIJKSTRA:
                test_result = self.dijkstra(player_pos, goal_pos)
            elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
                test_result = self.a_star(player_pos, goal_pos, "manhattan")
            elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
                test_result = self.a_star(player_pos, goal_pos, "euclidean")
            elif self.algorithm == Algorithm.BIDIRECTIONAL:
                test_result = self.bidirectional_a_star(player_pos, goal_pos)
            else:
                test_result = self.a_star(player_pos, goal_pos, "manhattan")
            
            # Check path count AFTER opening the wall
            if test_result.path and len(test_result.path) > 0:
                path_count = self._count_paths(player_pos, goal_pos, self.algorithm)
                if path_count >= 2:
                    changes_made += 1
                    primary_path = set(test_result.path)
                else:
                    # Path count dropped below 2, revert
                    self.grid[row][col] = original
            else:
                # No path exists, revert
                self.grid[row][col] = original
        
        # PRIORITY 3: Close some safe passable cells (makes journey longer)
        # Only if we still have at least 2 paths
        safe_to_close = min(num_changes - changes_made, len(safe_passable_candidates), 1)
        for _ in range(safe_to_close):
            if not safe_passable_candidates or attempts >= max_attempts:
                break
            attempts += 1
            
            pos = random.choice(safe_passable_candidates)
            safe_passable_candidates.remove(pos)
            row, col = pos[0], pos[1]
            
            # Temporarily convert to wall
            original = self.grid[row][col]
            self.grid[row][col] = TerrainType.LAVA
            
            # CRITICAL: Verify at least 2 paths still exist after closing
            if self.algorithm == Algorithm.DIJKSTRA:
                test_result = self.dijkstra(player_pos, goal_pos)
            elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
                test_result = self.a_star(player_pos, goal_pos, "manhattan")
            elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
                test_result = self.a_star(player_pos, goal_pos, "euclidean")
            elif self.algorithm == Algorithm.BIDIRECTIONAL:
                test_result = self.bidirectional_a_star(player_pos, goal_pos)
            else:
                test_result = self.a_star(player_pos, goal_pos, "manhattan")
            
            # Check path count AFTER the change
            if test_result.path and len(test_result.path) > 0:
                path_count = self._count_paths(player_pos, goal_pos, self.algorithm)
                if path_count >= 2:
                    changes_made += 1
                    primary_path = set(test_result.path)
                else:
                    # Would reduce paths below 2, revert immediately
                    self.grid[row][col] = original
            else:
                # Would reduce paths below 2, revert immediately
                self.grid[row][col] = original
        
        # FINAL CHECK: Ensure at least 2 paths exist using current algorithm
        final_path_count = self._count_paths(player_pos, goal_pos, self.algorithm)
        if final_path_count < 2:
            # Emergency: Open more walls to ensure 2 paths exist
            # This is critical for showcasing algorithm differences
            emergency_attempts = 0
            while final_path_count < 2 and emergency_attempts < 20 and wall_candidates:
                emergency_attempts += 1
                pos = random.choice(wall_candidates)
                wall_candidates.remove(pos)
                row, col = pos[0], pos[1]
                
                original = self.grid[row][col]
                rand = random.random()
                if rand < 0.6:
                    new_terrain = TerrainType.GRASS
                elif rand < 0.85:
                    new_terrain = TerrainType.WATER
                else:
                    new_terrain = TerrainType.MUD
                self.grid[row][col] = new_terrain
                
                final_path_count = self._count_paths(player_pos, goal_pos, self.algorithm)
                if final_path_count < 2:
                    # Didn't help, revert
                    self.grid[row][col] = original
        
        # ALWAYS recompute AI path when walls change in Dynamic mode
        # This ensures the path adapts to the new maze configuration and current algorithm
        if changes_made > 0:
            # Recompute path using the current algorithm to adapt to new walls
            if self.show_ai_path or self.mode == GameMode.DYNAMIC:
                self.compute_ai_path()
    
    def update_rewards(self):
        """Update temporary rewards system"""
        if not self.rewards_active:
            return
        
        expired = []
        for pos, (time_remaining, _) in self.active_rewards.items():
            new_time = time_remaining - 1
            if new_time <= 0:
                expired.append(pos)
            else:
                self.active_rewards[pos] = (new_time, self.active_rewards[pos][1])
        
        for pos in expired:
            del self.active_rewards[pos]
    
    def draw_terrain_texture(self, surface, x, y, terrain_type, base_color, dark_color, cell_pos):
        """Draw texture pattern for different terrain types (deterministic based on cell position)"""
        texture_surf = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        cell_i, cell_j = cell_pos
        
        # Use cell position as seed for deterministic randomness
        seed = hash((cell_i, cell_j)) % 10000
        
        if terrain_type == TerrainType.GRASS:
            # Grass texture: small vertical lines and dots
            for i in range(3):
                for j in range(3):
                    # Deterministic offset based on cell position
                    offset_seed = (seed + i * 10 + j) % 100
                    offset_x = j * (CELL_SIZE // 3) + 3 + (offset_seed % 3)
                    offset_y = i * (CELL_SIZE // 3) + 3 + ((offset_seed // 10) % 3)
                    # Draw small grass blades (deterministic)
                    if (offset_seed % 10) > 3:
                        blade_length = 3 + (offset_seed % 4)
                        pygame.draw.line(texture_surf, dark_color,
                                       (offset_x, offset_y),
                                       (offset_x, offset_y + blade_length), 1)
                    # Add small dots for texture
                    if (offset_seed % 10) > 7:
                        pygame.draw.circle(texture_surf, dark_color,
                                         (offset_x, offset_y), 1)
        
        elif terrain_type == TerrainType.WATER:
            # Water texture: animated wavy horizontal lines
            wave_offset = int(self.anim_manager.time * 30) % (CELL_SIZE * 2)
            for i in range(2, CELL_SIZE - 2, 4):
                wave_phase = (i + wave_offset + cell_i * 3 + cell_j * 5) % (CELL_SIZE * 2)
                wave_amplitude = 1.5 * math.sin(wave_phase * math.pi / (CELL_SIZE // 2))
                start_x = 2
                end_x = CELL_SIZE - 2
                start_y = i + int(wave_amplitude)
                end_y = i + int(wave_amplitude)
                pygame.draw.line(texture_surf, dark_color,
                               (start_x, start_y), (end_x, end_y), 1)
            # Add small highlights for water shine (deterministic positions)
            highlight_seed = seed
            for idx in range(2):
                highlight_offset = (highlight_seed + idx * 17) % 100
                highlight_x = 3 + (highlight_offset % (CELL_SIZE - 6))
                highlight_y = 3 + ((highlight_offset // 10) % (CELL_SIZE - 6))
                # Animate highlight position slightly
                highlight_anim = int(self.anim_manager.time * 20) % 4
                highlight_x = (highlight_x + highlight_anim) % (CELL_SIZE - 3)
                highlight_y = (highlight_y + highlight_anim) % (CELL_SIZE - 3)
                pygame.draw.circle(texture_surf, (255, 255, 255, 80),
                                 (highlight_x, highlight_y), 2)
        
        elif terrain_type == TerrainType.MUD:
            # Mud texture: irregular dark spots and rough pattern (deterministic)
            for idx in range(4):
                spot_seed = (seed + idx * 23) % 10000
                spot_x = 2 + (spot_seed % (CELL_SIZE - 4))
                spot_y = 2 + ((spot_seed // 50) % (CELL_SIZE - 4))
                spot_size = 2 + (spot_seed % 3)
                pygame.draw.circle(texture_surf, dark_color,
                                 (spot_x, spot_y), spot_size)
            # Add rough lines (deterministic)
            for idx in range(3):
                line_seed = (seed + idx * 37) % 10000
                start_x = 2 + (line_seed % (CELL_SIZE - 4))
                start_y = 2 + ((line_seed // 50) % (CELL_SIZE - 4))
                end_x = start_x + ((line_seed // 100) % 7) - 3
                end_y = start_y + ((line_seed // 200) % 7) - 3
                # Clamp to cell bounds
                end_x = max(2, min(CELL_SIZE - 2, end_x))
                end_y = max(2, min(CELL_SIZE - 2, end_y))
                pygame.draw.line(texture_surf, dark_color,
                               (start_x, start_y), (end_x, end_y), 1)
        
        elif terrain_type == TerrainType.LAVA:
            # Lava texture: glowing bubbles and cracks (deterministic positions, animated effects)
            for idx in range(3):
                bubble_seed = (seed + idx * 41) % 10000
                bubble_x = 4 + (bubble_seed % (CELL_SIZE - 8))
                bubble_y = 4 + ((bubble_seed // 50) % (CELL_SIZE - 8))
                bubble_size = 2 + (bubble_seed % 3)
                # Animate bubble size slightly
                bubble_pulse = int(self.anim_manager.time * 15 + idx * 5) % 3
                bubble_size = max(2, min(4, bubble_size + bubble_pulse - 1))
                # Outer glow
                pygame.draw.circle(texture_surf, (255, 200, 100, 100),
                                 (bubble_x, bubble_y), bubble_size + 2)
                # Inner bubble
                pygame.draw.circle(texture_surf, (255, 255, 200, 150),
                                 (bubble_x, bubble_y), bubble_size)
            # Cracks (deterministic)
            for idx in range(2):
                crack_seed = (seed + idx * 53) % 10000
                crack_start_x = 2 + (crack_seed % (CELL_SIZE - 4))
                crack_start_y = 2 + ((crack_seed // 50) % (CELL_SIZE - 4))
                crack_end_x = crack_start_x + ((crack_seed // 100) % 11) - 5
                crack_end_y = crack_start_y + ((crack_seed // 200) % 11) - 5
                crack_end_x = max(2, min(CELL_SIZE - 2, crack_end_x))
                crack_end_y = max(2, min(CELL_SIZE - 2, crack_end_y))
                pygame.draw.line(texture_surf, (255, 100, 50, 180),
                               (crack_start_x, crack_start_y), (crack_end_x, crack_end_y), 2)
            # Pulsing glow effect (animated)
            glow_alpha = int(50 + 30 * self.anim_manager.pulse())
            glow_overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
            glow_overlay.fill((255, 150, 50, glow_alpha))
            texture_surf.blit(glow_overlay, (0, 0), special_flags=pygame.BLEND_ADD)
        
        surface.blit(texture_surf, (x, y))
    
    def draw_rounded_rect(self, surface, rect, color, corner_radius, border_width=0, border_color=None):
        """Draw a rounded rectangle with optional border"""
        rect = pygame.Rect(rect)
        
        if corner_radius == 0:
            pygame.draw.rect(surface, color, rect)
            if border_width > 0 and border_color:
                pygame.draw.rect(surface, border_color, rect, border_width)
            return
        
        # Draw main rectangle
        pygame.draw.rect(surface, color, 
                        (rect.x+corner_radius, rect.y, 
                         rect.width-2*corner_radius, rect.height))
        pygame.draw.rect(surface, color, 
                        (rect.x, rect.y+corner_radius, 
                         rect.width, rect.height-2*corner_radius))
        
        # Draw corner circles
        pygame.draw.circle(surface, color, 
                          (rect.x+corner_radius, rect.y+corner_radius), 
                          corner_radius)
        pygame.draw.circle(surface, color, 
                          (rect.x+rect.width-corner_radius, rect.y+corner_radius), 
                          corner_radius)
        pygame.draw.circle(surface, color, 
                          (rect.x+corner_radius, rect.y+rect.height-corner_radius), 
                          corner_radius)
        pygame.draw.circle(surface, color, 
                          (rect.x+rect.width-corner_radius, rect.y+rect.height-corner_radius), 
                          corner_radius)
        
        # Draw border if specified
        if border_width > 0 and border_color:
            # Simplified border drawing
            pygame.draw.rect(surface, border_color, rect, border_width)
    
    def draw_grid(self):
        """Draw the maze grid with enhanced visuals"""
        # Use dynamic cell size for Level Mode
        if self.mode == GameMode.LEVEL:
            cell_size = self.level_cell_size
            grid_rows = len(self.grid)
            grid_cols = len(self.grid[0])
        else:
            cell_size = CELL_SIZE
            grid_rows = GRID_ROWS
            grid_cols = GRID_COLS
        
        grid_width = grid_cols * cell_size
        grid_height = grid_rows * cell_size
        visible_cells = None
        if self.blind_duel:
            visible_cells = self._compute_blind_visible_cells()
        
        # Set up clipping region to prevent overflow on right and bottom edges
        clip_rect = pygame.Rect(GRID_LEFT_PADDING, GRID_TOP_PADDING, grid_width, grid_height)
        old_clip = self.screen.get_clip()
        self.screen.set_clip(clip_rect)
        
        # Grid background
        self.draw_rounded_rect(self.screen, (GRID_LEFT_PADDING, GRID_TOP_PADDING, grid_width, grid_height), 
                              CARD_BG, 12, 2, LIGHT_BG)
        
        for i in range(grid_rows):
            for j in range(grid_cols):
                x = j * cell_size + GRID_LEFT_PADDING
                y = i * cell_size + GRID_TOP_PADDING
                pos = (i, j)

                if visible_cells is not None and pos not in visible_cells:
                    # Hide unseen cells with a deep shadow
                    pygame.draw.rect(self.screen, (5, 6, 14), (x, y, cell_size, cell_size))
                    pygame.draw.rect(self.screen, (15, 18, 32), (x, y, cell_size, cell_size), 1)
                    continue
                
                # Get terrain color
                terrain = self.grid[i][j]
                if terrain == TerrainType.GRASS:
                    base_color = TERRAIN_COLORS["GRASS"]
                    dark_color = TERRAIN_COLORS["GRASS_DARK"]
                elif terrain == TerrainType.WATER:
                    base_color = TERRAIN_COLORS["WATER"]
                    dark_color = TERRAIN_COLORS["WATER_DARK"]
                elif terrain == TerrainType.MUD:
                    base_color = TERRAIN_COLORS["MUD"]
                    dark_color = TERRAIN_COLORS["MUD_DARK"]
                elif terrain == TerrainType.LAVA:
                    base_color = TERRAIN_COLORS["LAVA"]
                    dark_color = TERRAIN_COLORS["LAVA_DARK"]
                else:
                    base_color = TERRAIN_COLORS["GRASS"]
                    dark_color = TERRAIN_COLORS["GRASS_DARK"]
                
                # Draw cell base
                pygame.draw.rect(self.screen, base_color, (x, y, cell_size, cell_size))
                
                # Draw terrain texture (pass cell position for deterministic patterns)
                self.draw_terrain_texture(self.screen, x, y, terrain, base_color, dark_color, (i, j))
                
                # Add subtle highlight overlay
                highlight = pygame.Surface((cell_size, cell_size), pygame.SRCALPHA)
                highlight.fill((255, 255, 255, 20))
                self.screen.blit(highlight, (x, y))
                
                # Draw reward indicator
                if pos in self.active_rewards:
                    reward_surf = pygame.Surface((cell_size, cell_size), pygame.SRCALPHA)
                    pulse = self.anim_manager.pulse(150, 255)
                    reward_surf.fill((*WARNING, int(pulse)))
                    self.screen.blit(reward_surf, (x, y))
                
                # AI Visualization (explored nodes) - always show when AI path is visible
                if (self.show_ai_path or self.mode == GameMode.AI_DUEL) and pos in self.explored_nodes:
                    overlay = pygame.Surface((cell_size, cell_size), pygame.SRCALPHA)
                    alpha = 80 if self.show_debug_view else 50  # More visible in debug view
                    overlay.fill((*TERRAIN_COLORS["EXPLORED"], alpha))
                    self.screen.blit(overlay, (x, y))
                
                # AI Visualization (frontier nodes) - always show when AI path is visible
                if (self.show_ai_path or self.mode == GameMode.AI_DUEL) and pos in self.frontier_nodes:
                    overlay = pygame.Surface((cell_size, cell_size), pygame.SRCALPHA)
                    alpha = 120 if self.show_debug_view else 70  # More visible in debug view
                    overlay.fill((*TERRAIN_COLORS["FRONTIER"], alpha))
                    self.screen.blit(overlay, (x, y))
                
                # Draw heuristic values (debug view)
                if self.show_debug_view and pos in self.heuristic_values:
                    h_val = self.heuristic_values[pos]
                    text = self.tiny_font.render(f"{h_val:.0f}", True, TEXT_WHITE)
                    self.screen.blit(text, (x + 2, y + 2))
                
                # Draw AI path with animation (circles appear one by one)
                # pos is (row, col), AI path is in (col, row) format
                # Convert pos to (col, row) to match AI path format
                pos_colrow = (pos[1], pos[0])  # Convert from (row, col) to (col, row)
                if self.show_ai_path and self.ai_path and pos_colrow in self.ai_path:
                    # Get the index of this position in the path
                    path_idx = self.ai_path.index(pos_colrow)
                    
                    # Only draw if this circle should be visible based on animation progress
                    if path_idx <= self.path_animation_index or self.path_animation_complete:
                        alpha = 140 + int(80 * self.anim_manager.pulse())
                        circle_surf = pygame.Surface((cell_size-6, cell_size-6), pygame.SRCALPHA)
                        center = (circle_surf.get_width()//2, circle_surf.get_height()//2)
                        radius = circle_surf.get_width()//2
                        
                        # Yellow color for path visualization
                        glow_color = (255, 255, 0, max(0, min(255, alpha - 40)))  # Yellow glow
                        pygame.draw.circle(circle_surf, glow_color, center, radius, width=4)
                        
                        # Inner solid fill (yellow)
                        fill_color = (255, 255, 0, alpha)  # Yellow fill
                        pygame.draw.circle(circle_surf, fill_color, center, radius-3)
                        
                        # Sparkling overlay for more glow effect
                        sparkle = pygame.Surface((cell_size-16, cell_size-16), pygame.SRCALPHA)
                        sparkle_center = (sparkle.get_width()//2, sparkle.get_height()//2)
                        sparkle_radius = sparkle.get_width()//2
                        pygame.draw.circle(sparkle, (255, 255, 200, int(alpha*0.8)), sparkle_center, sparkle_radius)
                        pygame.draw.circle(sparkle, (255, 255, 255, int(alpha*0.4)), sparkle_center, sparkle_radius//2)
                        
                        circle_surf.blit(sparkle, ((circle_surf.get_width()-sparkle.get_width())//2,
                                                   (circle_surf.get_height()-sparkle.get_height())//2),
                                         special_flags=pygame.BLEND_ADD)
                        self.screen.blit(circle_surf, (x+3, y+3))
                
                # Draw hint (next suggested move) - orange glow
                if self.hint_active and self.hint_position and pos == self.hint_position:
                    # Draw pulsing orange glow for the hint cell
                    hint_alpha = int(150 + 80 * self.anim_manager.pulse(1.5))
                    # Create glow overlay (regular surface, not SRCALPHA)
                    hint_glow = pygame.Surface((cell_size, cell_size))
                    # Orange color (RGB)
                    orange_color = (255, 165, 0)  # Orange
                    # Fill with orange, then set alpha for blitting
                    hint_glow.fill(orange_color)
                    hint_glow.set_alpha(hint_alpha)
                    self.screen.blit(hint_glow, (x, y))
                
                # Cell border
                pygame.draw.rect(self.screen, LIGHT_BG, (x, y, cell_size, cell_size), 1)
        
        # Draw checkpoints with enhanced animation (not in explore mode)
        if self.mode != GameMode.EXPLORE:
            for cp in self.checkpoints:
                x, y = cp[1] * cell_size + GRID_LEFT_PADDING, cp[0] * cell_size + GRID_TOP_PADDING
                pulse = self.anim_manager.pulse(0.7, 1.0)
                size = int(cell_size * 0.65 * pulse)
                offset = (cell_size - size) // 2
                
                checkpoint_surf = pygame.Surface((size, size), pygame.SRCALPHA)
                pygame.draw.circle(checkpoint_surf, TERRAIN_COLORS["CHECKPOINT"], 
                                 (size//2, size//2), size//2)
                pygame.draw.circle(checkpoint_surf, (255, 255, 255, 150), 
                                 (size//3, size//3), size//5)
                
                self.screen.blit(checkpoint_surf, (x + offset, y + offset))
                
                if cp in self.visited_checkpoints:
                    # Checkmark
                    check_surf = pygame.Surface((cell_size, cell_size), pygame.SRCALPHA)
                    pygame.draw.line(check_surf, SUCCESS, 
                                   (cell_size*0.25, cell_size*0.5), 
                                   (cell_size*0.45, cell_size*0.7), 4)
                    pygame.draw.line(check_surf, SUCCESS, 
                                   (cell_size*0.45, cell_size*0.7), 
                                   (cell_size*0.75, cell_size*0.3), 4)
                    self.screen.blit(check_surf, (x, y))
        
        # Draw start and goal with enhanced styling
        start_x, start_y = self.start[1] * cell_size + GRID_LEFT_PADDING, self.start[0] * cell_size + GRID_TOP_PADDING
        goal_x, goal_y = self.goal[1] * cell_size + GRID_LEFT_PADDING, self.goal[0] * cell_size + GRID_TOP_PADDING
        
        # Start position with glow
        glow_size = int(cell_size * self.anim_manager.pulse(1.1, 1.3))
        glow_offset = (cell_size - glow_size) // 2
        glow_surf = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*TERRAIN_COLORS["START"], 100), 
                         (glow_size//2, glow_size//2), glow_size//2)
        self.screen.blit(glow_surf, (start_x + glow_offset, start_y + glow_offset))
        
        start_surf = pygame.Surface((CELL_SIZE-4, CELL_SIZE-4), pygame.SRCALPHA)
        pygame.draw.rect(start_surf, TERRAIN_COLORS["START"], (0, 0, CELL_SIZE-4, CELL_SIZE-4), border_radius=8)
        pygame.draw.rect(start_surf, (255, 255, 255, 150), (0, 0, CELL_SIZE-4, CELL_SIZE-4), width=2, border_radius=8)
        self.screen.blit(start_surf, (start_x+2, start_y+2))
        
        # Goal position - Checkered finish line
        goal_surf = pygame.Surface((CELL_SIZE-4, CELL_SIZE-4), pygame.SRCALPHA)
        goal_surf.fill((255, 255, 255))  # White background
        
        # Draw checkered pattern (black and white squares)
        checker_size = (CELL_SIZE - 4) // 4  # 4x4 grid of checkers
        for i in range(4):
            for j in range(4):
                checker_x = j * checker_size
                checker_y = i * checker_size
                # Alternate black and white
                if (i + j) % 2 == 0:
                    pygame.draw.rect(goal_surf, (0, 0, 0), 
                                   (checker_x, checker_y, checker_size, checker_size))
                else:
                    pygame.draw.rect(goal_surf, (255, 255, 255), 
                                   (checker_x, checker_y, checker_size, checker_size))
        
        # Add border
        pygame.draw.rect(goal_surf, (0, 0, 0), (0, 0, CELL_SIZE-4, CELL_SIZE-4), width=2)
        self.screen.blit(goal_surf, (goal_x+2, goal_y+2))
        
        # Add subtle glow effect
        glow_surf = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
        glow_alpha = int(80 + 40 * self.anim_manager.pulse())
        pygame.draw.circle(glow_surf, (255, 255, 255, glow_alpha), 
                         (glow_size//2, glow_size//2), glow_size//2)
        self.screen.blit(glow_surf, (goal_x + glow_offset, goal_y + glow_offset))
        
        # Draw Pacman character (use dynamic cell size for Level Mode)
        if self.mode == GameMode.LEVEL:
            cell_size = self.level_cell_size
        else:
            cell_size = CELL_SIZE
        
        player_x = self.player_pos[1] * cell_size + GRID_LEFT_PADDING + cell_size // 2
        player_y = self.player_pos[0] * cell_size + GRID_TOP_PADDING + cell_size // 2
        pacman_size = (cell_size - 10) // 2
        
        # Player shadow
        shadow = pygame.Surface((cell_size-8, cell_size-8), pygame.SRCALPHA)
        pygame.draw.circle(shadow, (0, 0, 0, 120), 
                         (shadow.get_width()//2, shadow.get_height()//2+2), 
                         shadow.get_width()//2)
        self.screen.blit(shadow, (player_x - shadow.get_width()//2, player_y - shadow.get_height()//2 + 2))
        
        # Draw Pacman with animated mouth
        pacman_surf = pygame.Surface((pacman_size * 2, pacman_size * 2), pygame.SRCALPHA)
        pacman_color = (255, 255, 0)  # Classic Pacman yellow
        
        # Calculate mouth angle based on direction and animation
        dx, dy = self.player_direction
        if dx == 0 and dy == 0:
            # Default to right if no direction
            base_angle = 0
        elif dx == -1:  # Up
            base_angle = 90
        elif dx == 1:  # Down
            base_angle = 270
        elif dy == -1:  # Left
            base_angle = 180
        else:  # Right (dy == 1)
            base_angle = 0
        
        # Animate mouth opening/closing
        mouth_angle = 30 + 20 * self.anim_manager.pulse(0.5, 1.0)  # Mouth opens 30-50 degrees
        
        # Draw Pacman as a pie slice (circle with mouth cutout)
        center = (pacman_size, pacman_size)
        radius = pacman_size
        
        # Calculate mouth opening angles
        # The mouth opens in the direction of movement
        mouth_start_deg = base_angle - mouth_angle / 2
        mouth_end_deg = base_angle + mouth_angle / 2
        
        # Convert to radians
        mouth_start = math.radians(mouth_start_deg)
        mouth_end = math.radians(mouth_end_deg)
        
        # Draw Pacman as a pie slice - we need to draw the full circle MINUS the mouth
        # So we draw from mouth_end to mouth_start (wrapping around)
        points = [center]
        
        # Start from mouth_end and go counter-clockwise to mouth_start
        # Calculate total arc length (360 - mouth_angle)
        total_arc_deg = 360 - mouth_angle
        num_arc_points = max(20, int(total_arc_deg))
        
        # Draw arc from mouth_end to mouth_start (going the long way around)
        for i in range(num_arc_points + 1):
            # Interpolate from mouth_end to mouth_start + 360
            angle_deg = mouth_end_deg + (total_arc_deg * (i / num_arc_points))
            if angle_deg >= 360:
                angle_deg -= 360
            angle = math.radians(angle_deg)
            x = center[0] + radius * math.cos(angle)
            y = center[1] - radius * math.sin(angle)  # Negative because pygame y increases downward
            points.append((x, y))
        
        # Draw the pie slice
        if len(points) > 2:
            pygame.draw.polygon(pacman_surf, pacman_color, points)
            # Draw outline for better definition
            pygame.draw.polygon(pacman_surf, (220, 220, 0), points, 2)
        
        # Add eye (positioned based on direction)
        eye_offset_x = int(radius * 0.3 * math.cos(math.radians(base_angle - 45)))
        eye_offset_y = -int(radius * 0.3 * math.sin(math.radians(base_angle - 45)))
        eye_x = center[0] + eye_offset_x
        eye_y = center[1] + eye_offset_y
        pygame.draw.circle(pacman_surf, (0, 0, 0), (int(eye_x), int(eye_y)), max(2, radius // 6))
        
        # Blit Pacman
        self.screen.blit(pacman_surf, (player_x - pacman_size, player_y - pacman_size))
        
        # Draw AI Ghost (in duel mode)
        if self.mode == GameMode.AI_DUEL:
            # Use dynamic cell size for Level Mode (though AI_DUEL won't use it, keep consistent)
            if self.mode == GameMode.LEVEL:
                cell_size = self.level_cell_size
            else:
                cell_size = CELL_SIZE
            
            ai_x = self.ai_pos[1] * cell_size + GRID_LEFT_PADDING + cell_size // 2
            ai_y = self.ai_pos[0] * cell_size + GRID_TOP_PADDING + cell_size // 2
            ghost_size = (cell_size - 10) // 2
            
            # Ghost shadow
            shadow = pygame.Surface((cell_size-8, cell_size-8), pygame.SRCALPHA)
            pygame.draw.circle(shadow, (0, 0, 0, 120), 
                             (shadow.get_width()//2, shadow.get_height()//2+2), 
                             shadow.get_width()//2)
            self.screen.blit(shadow, (ai_x - shadow.get_width()//2, ai_y - shadow.get_height()//2 + 2))
            
            # Draw Ghost with animated wavy bottom
            ghost_surf = pygame.Surface((ghost_size * 2, int(ghost_size * 2.2)), pygame.SRCALPHA)
            ghost_color = (255, 0, 0)  # Red ghost (classic Pacman ghost color)
            
            center_x = ghost_size
            center_y = ghost_size
            radius = ghost_size
            
            # Draw ghost body (upper part - semicircle)
            # Top half circle
            points = []
            num_points = 20
            for i in range(num_points + 1):
                angle = math.pi * (i / num_points)  # 0 to pi (top half)
                x = center_x + radius * math.cos(angle)
                y = center_y - radius * math.sin(angle)
                points.append((x, y))
            
            # Add wavy bottom (animated) - classic ghost shape
            wave_phase = self.anim_manager.time * 3  # Wave animation speed
            bottom_y = center_y + radius
            num_waves = 3  # Number of waves at bottom
            wave_width = (ghost_size * 2) / num_waves
            
            # Start from right side of bottom
            points.append((ghost_size * 2, bottom_y))
            
            # Add wavy points from right to left
            for i in range(num_waves + 1):
                x = ghost_size * 2 - (i * wave_width)
                wave_offset = 3 * math.sin(wave_phase + i * 2)  # Wavy effect
                y = bottom_y + wave_offset
                points.append((x, y))
            
            # Close the shape back to the semicircle start
            points.append((0, center_y))  # Back to left side of semicircle
            
            # Draw ghost body
            if len(points) > 2:
                pygame.draw.polygon(ghost_surf, ghost_color, points)
                pygame.draw.polygon(ghost_surf, (200, 0, 0), points, 2)  # Darker outline
            
            # Draw eyes (two white circles with black pupils)
            eye_size = max(3, radius // 4)
            left_eye_x = center_x - radius // 2
            right_eye_x = center_x + radius // 2
            eye_y = center_y - radius // 3
            
            # White eyes
            pygame.draw.circle(ghost_surf, (255, 255, 255), (int(left_eye_x), int(eye_y)), eye_size)
            pygame.draw.circle(ghost_surf, (255, 255, 255), (int(right_eye_x), int(eye_y)), eye_size)
            
            # Black pupils (looking in movement direction if available)
            pupil_size = max(2, eye_size // 2)
            pupil_offset_x = 0
            if hasattr(self, 'current_ai_path') and len(self.current_ai_path) > 1:
                # Determine direction from path (path is in (col, row), ai_pos is [row, col])
                next_pos = self.current_ai_path[1]
                # Convert next_pos from (col, row) to compare with ai_pos [row, col]
                next_row, next_col = next_pos[1], next_pos[0]
                dx = next_col - self.ai_pos[1]  # column difference
                dy = next_row - self.ai_pos[0]  # row difference
                if dx < 0:  # Moving left
                    pupil_offset_x = -2
                elif dx > 0:  # Moving right
                    pupil_offset_x = 2
                # Vertical movement doesn't change horizontal pupil offset
            
            pygame.draw.circle(ghost_surf, (0, 0, 0), (int(left_eye_x + pupil_offset_x), int(eye_y)), pupil_size)
            pygame.draw.circle(ghost_surf, (0, 0, 0), (int(right_eye_x + pupil_offset_x), int(eye_y)), pupil_size)
            
            # Add subtle glow effect
            glow_surf = pygame.Surface((ghost_size * 2 + 4, int(ghost_size * 2.2) + 4), pygame.SRCALPHA)
            glow_alpha = int(80 + 30 * self.anim_manager.pulse())
            pygame.draw.circle(glow_surf, (*ghost_color, glow_alpha), 
                             (glow_surf.get_width()//2, glow_surf.get_height()//2), 
                             glow_surf.get_width()//2)
            self.screen.blit(glow_surf, (ai_x - glow_surf.get_width()//2, ai_y - glow_surf.get_height()//2))
            
            # Blit ghost
            self.screen.blit(ghost_surf, (ai_x - ghost_size, ai_y - int(ghost_size * 1.1)))
        
        if self.blind_duel:
            self._draw_blind_duel_overlay(visible_cells)
            self._draw_duel_trails()
        elif self.fog_of_war:
            fog_surface = pygame.Surface((grid_width, grid_height), pygame.SRCALPHA)
            reveal_radius = 3  # Manhattan distance
            
            for i in range(GRID_ROWS):
                for j in range(GRID_COLS):
                    pos = (i, j)
                    dist = abs(i - self.player_pos[0]) + abs(j - self.player_pos[1])
                    
                    if pos == self.start or pos == self.goal:
                        continue
                    
                    if dist > reveal_radius:
                        fog_intensity = min(220, 180 + (dist - reveal_radius) * 15)
                        fog_surface.fill((0, 0, 0, fog_intensity), 
                                       (j * CELL_SIZE, i * CELL_SIZE, CELL_SIZE, CELL_SIZE))
            
            self.screen.blit(fog_surface, (GRID_LEFT_PADDING, GRID_TOP_PADDING))
        
        # Restore original clip region
        self.screen.set_clip(old_clip)

    def _compute_blind_visible_cells(self) -> Set[Tuple[int, int]]:
        """Cells that stay illuminated during blind duel."""
        visible = set()
        radius = max(1, getattr(self, "blind_visibility_radius", 1))

        def reveal(center: Tuple[int, int]):
            if center is None:
                return
            cx, cy = center
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if abs(dx) + abs(dy) > radius:
                        continue
                    nx = cx + dx
                    ny = cy + dy
                    if 0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS:
                        visible.add((nx, ny))

        reveal(tuple(self.player_pos))
        reveal(tuple(self.ai_pos))
        return visible

    def _draw_blind_duel_overlay(self, visible_cells: Optional[Set[Tuple[int, int]]]):
        """Mask the grid so only immediate surroundings stay visible."""
        grid_width = GRID_ROWS * CELL_SIZE
        grid_height = GRID_ROWS * CELL_SIZE
        mask = pygame.Surface((grid_width, grid_height), pygame.SRCALPHA)
        mask.fill((2, 4, 10, 245))

        cells = visible_cells or self._compute_blind_visible_cells()
        for cell in cells:
            rect = pygame.Rect(
                cell[1] * CELL_SIZE,
                cell[0] * CELL_SIZE,
                CELL_SIZE,
                CELL_SIZE
            )
            # Clear the cell area
            pygame.draw.rect(mask, (0, 0, 0, 0), rect)

            # Add a subtle glow limited to the tile boundaries
            glow_rect = rect.inflate(10, 10)
            glow_surface = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
            pygame.draw.rect(glow_surface, (20, 40, 90, 160), glow_surface.get_rect(), border_radius=8)
            inner_rect = glow_surface.get_rect().inflate(-6, -6)
            if inner_rect.width > 0 and inner_rect.height > 0:
                pygame.draw.rect(glow_surface, (80, 160, 255, 90), inner_rect, border_radius=6)
            mask.blit(glow_surface, (glow_rect.x, glow_rect.y))

        self.screen.blit(mask, (GRID_LEFT_PADDING, GRID_TOP_PADDING))

    def _draw_duel_trails(self):
        """Render glowing trails for player and AI to show their paths."""
        if self.mode != GameMode.AI_DUEL:
            return

        grid_surface = pygame.Surface((GRID_ROWS * CELL_SIZE, GRID_ROWS * CELL_SIZE), pygame.SRCALPHA)
        self._draw_single_trail(grid_surface, self.player_trail, (255, 225, 90))
        self._draw_single_trail(grid_surface, self.ai_trail, (100, 180, 255))
        self.screen.blit(grid_surface, (GRID_LEFT_PADDING, GRID_TOP_PADDING))

    def _draw_single_trail(self, surface: pygame.Surface, trail, color):
        """Helper to render a glowing line for a given trail."""
        if not trail or len(trail) < 2:
            return

        points = [
            (pos[1] * CELL_SIZE + CELL_SIZE // 2, pos[0] * CELL_SIZE + CELL_SIZE // 2)
            for pos in trail
        ]

        glow_color = (*color, 60)
        core_color = (*color, 190)
        pygame.draw.lines(surface, glow_color, False, points, width=14)
        pygame.draw.lines(surface, glow_color, False, points, width=10)
        pygame.draw.lines(surface, core_color, False, points, width=6)
        pygame.draw.aalines(surface, (*color, 255), False, points)

    def draw_info_panel(self):
        """Side panel on the right with title, badges, and stats"""
        # Side panel positioned on the right (after game board which is 70%)
        column_x = GAME_BOARD_WIDTH + 10  # Add left padding
        column_y = 10  # Top padding
        column_width = INFO_PANEL_WIDTH - 20  # Subtract padding from width
        column_height = WINDOW_HEIGHT - 20  # Subtract top and bottom padding
        
        # Side panel background
        column_rect = pygame.Rect(column_x - 10, column_y - 10, column_width + 20, column_height + 20)
        pygame.draw.rect(self.screen, (6, 6, 10), column_rect)
        pygame.draw.rect(self.screen, (16, 16, 22), column_rect.inflate(-2, -2), 1)

        # Title
        title_font = getattr(self, "brand_font_large", self.title_font)
        title_surf = title_font.render("MAZERUNNER X", True, (245, 228, 90))
        title_rect = title_surf.get_rect(center=(column_x + column_width // 2, 30))
        self.screen.blit(title_surf, title_rect)

        # Game Mode and Algorithm badges side by side (below title)
        badge_y = 70
        badge_height = 50
        badge_width = (column_width - 30) // 2 - 5  # Two badges with small gap
        left_badge_x = column_x + 15
        right_badge_x = column_x + 15 + badge_width + 10
        
        game_mode_rect = pygame.Rect(left_badge_x, badge_y, badge_width, badge_height)
        algo_rect = pygame.Rect(right_badge_x, badge_y, badge_width, badge_height)
        
        self._draw_badge(game_mode_rect, "MODE", self.mode.value.replace("_", " ").upper(),
                         (150, 82, 236), small=True)
        
        algo_names = {
            Algorithm.DIJKSTRA: "DIJKSTRA",
            Algorithm.ASTAR_MANHATTAN: "A* MANHATTAN",
            Algorithm.ASTAR_EUCLIDEAN: "A* EUCLIDEAN",
            Algorithm.BIDIRECTIONAL: "BIDIRECTIONAL",
            Algorithm.MULTI_GOAL: "MULTI GOAL"
        }
        self._draw_badge(algo_rect, "ALGO", algo_names.get(self.algorithm, "UNKNOWN"),
                         (34, 110, 220), small=True)

        # Delegate to mode-specific modules for card layout
        if self.mode == GameMode.EXPLORE:
            mode_explore.draw_explore_panel(self, self.screen, column_x, column_width, badge_y, badge_height)
        elif self.mode == GameMode.DYNAMIC:
            mode_dynamic.draw_dynamic_panel(self, self.screen, column_x, column_width, badge_y, badge_height)
        elif self.mode == GameMode.MULTI_GOAL:
            mode_multi_goal.draw_multi_goal_panel(self, self.screen, column_x, column_width, badge_y, badge_height)
        elif self.mode == GameMode.AI_DUEL:
            mode_ai_duel.draw_ai_duel_panel(self, self.screen, column_x, column_width, badge_y, badge_height)
        elif self.mode == GameMode.LEVEL:
            mode_level.draw_level_panel(self, self.screen, column_x, column_width, badge_y, badge_height)

        self._draw_bottom_badges()

        if self.game_over:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            self.screen.blit(overlay, (0, 0))
            
            winner_width = 450
            winner_height = 220
            card_x = (WINDOW_WIDTH - winner_width) // 2
            card_y = (WINDOW_HEIGHT - winner_height) // 2
            
            self.draw_rounded_rect(self.screen, (card_x, card_y, winner_width, winner_height), 
                                  CARD_BG, 16, 3, ACCENT)
            
            winner_text = f"{self.winner} WINS!"
            winner_color = SUCCESS if self.winner == "Player" else DANGER
            winner_surf = self.title_font.render(winner_text, True, winner_color)
            self.screen.blit(winner_surf, (card_x + (winner_width - winner_surf.get_width()) // 2, card_y + 50))
            
            if self.game_over_reason:
                reason_surf = self.body_font.render(self.game_over_reason, True, TEXT_GRAY)
                self.screen.blit(reason_surf, (card_x + (winner_width - reason_surf.get_width()) // 2, card_y + 100))
            
            restart_text = "Press R to return to menu"
            restart_surf = self.body_font.render(restart_text, True, TEXT_GRAY)
            self.screen.blit(restart_surf, (card_x + (winner_width - restart_surf.get_width()) // 2, card_y + 150))

    def _draw_side_card(self, rect: pygame.Rect, header: str, lines, bg_color):
        pygame.draw.rect(self.screen, (0, 0, 0), rect.inflate(6, 6), border_radius=22)
        pygame.draw.rect(self.screen, bg_color, rect, border_radius=20)
        header_font = self.brand_font_small if hasattr(self, "brand_font_small") else self.heading_font
        header_surf = header_font.render(header, True, TEXT_WHITE)
        self.screen.blit(header_surf, header_surf.get_rect(midleft=(rect.x + 20, rect.y + 30)))

        separator = pygame.Surface((rect.width - 40, 2), pygame.SRCALPHA)
        pygame.draw.rect(separator, (255, 255, 255, 65), (0, 0, separator.get_width(), 2), border_radius=1)
        self.screen.blit(separator, (rect.x + 20, rect.y + 48))

        body_font = self.body_font
        usable_height = rect.height - 65
        line_height = 18
        max_items = max(1, usable_height // line_height)
        for idx, line in enumerate(lines[:max_items]):
            if not line:
                continue
            text = body_font.render(line, True, TEXT_WHITE)
            self.screen.blit(text, (rect.x + 18, rect.y + 60 + idx * 18))

    def _draw_energy_bar(self, card_rect: pygame.Rect, lines):
        """Draw energy bar in Player Stats card for explore mode."""
        # Calculate position below the last line of text
        bar_y = card_rect.y + 60 + len(lines) * 18 + 8
        bar_x = card_rect.x + 18
        bar_width = card_rect.width - 36
        bar_height = 12
        
        # Background bar
        bg_rect = pygame.Rect(bar_x, bar_y, bar_width, bar_height)
        pygame.draw.rect(self.screen, (40, 40, 50), bg_rect, border_radius=6)
        
        # Calculate energy percentage
        energy_pct = max(0, min(100, (self.player_energy / self.max_energy) * 100))
        fill_width = int(bar_width * (energy_pct / 100))
        
        # Color based on energy level
        if energy_pct > 50:
            energy_color = SUCCESS
        elif energy_pct > 25:
            energy_color = WARNING
        else:
            energy_color = DANGER
        
        # Fill bar
        if fill_width > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_width, bar_height)
            pygame.draw.rect(self.screen, energy_color, fill_rect, border_radius=6)
            
            # Add subtle glow effect
            glow_surf = pygame.Surface((fill_width, bar_height), pygame.SRCALPHA)
            for i in range(fill_width):
                alpha = int(60 * (1 - abs(i - fill_width/2) / (fill_width/2)))
                pygame.draw.line(glow_surf, (*energy_color, alpha), (i, 0), (i, bar_height))
            self.screen.blit(glow_surf, (bar_x, bar_y))
        
        # Border
        pygame.draw.rect(self.screen, (255, 255, 255, 100), bg_rect, width=1, border_radius=6)

    def _draw_bottom_badges(self):
        """Bottom badges are now integrated into the side panel, so this is no longer needed."""
        pass

    def _draw_badge(self, rect: pygame.Rect, label: str, value: str, color, small=False):
        pygame.draw.rect(self.screen, color, rect, border_radius=12)
        if small:
            label_font = self.small_font
            value_font = self.body_font
            label_y = rect.y + 6
            value_y = rect.y + 20
        else:
            label_font = self.small_font
            value_font = getattr(self, "brand_font_small", self.heading_font)
            label_y = rect.y + 8
            value_y = rect.y + 28
        
        label_surf = label_font.render(label.upper(), True, TEXT_WHITE)
        self.screen.blit(label_surf, (rect.x + 10, label_y))
        value_surf = value_font.render(value, True, TEXT_WHITE)
        self.screen.blit(value_surf, (rect.x + 10, value_y))

    def _create_placeholder_background(self):
        """Create a procedural gradient placeholder background Surface."""
        surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        # Vertical gradient
        for y in range(WINDOW_HEIGHT):
            t = y / max(1, WINDOW_HEIGHT - 1)
            r = int(DARK_BG[0] * (1 - t) + LIGHT_BG[0] * t)
            g = int(DARK_BG[1] * (1 - t) + LIGHT_BG[1] * t)
            b = int(DARK_BG[2] * (1 - t) + LIGHT_BG[2] * t)
            pygame.draw.line(surf, (r, g, b), (0, y), (WINDOW_WIDTH, y))

        # Add subtle vignette (single dark circle for performance)
        vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(vignette, (0, 0, 0, 100), (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2),
                           int(max(WINDOW_WIDTH, WINDOW_HEIGHT) * 0.6))
        surf.blit(vignette, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)

        # Add subtle stars / noise
        noise = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        rnd = random.Random(42)
        for _ in range(120):
            x = rnd.randrange(0, WINDOW_WIDTH)
            y = rnd.randrange(0, WINDOW_HEIGHT)
            col = (255, 255, 255, rnd.randrange(8, 32))
            noise.set_at((x, y), col)
        surf.blit(noise, (0, 0))
        return surf
    
    def draw_info_panel_legacy(self):
        """Draw enhanced information panel with improved visual design"""
        # Top HUD bar (semi-transparent) — shows title and current mode
        try:
            hud = pygame.Surface((WINDOW_WIDTH, 48), pygame.SRCALPHA)
            hud.fill((0, 0, 0, 120))
            title = self.title_font.render("MazeRunner X", True, TEXT_WHITE)
            hud.blit(title, (16, 8))
            mode_text = self.small_font.render(self.mode.value.upper(), True, ACCENT_LIGHT)
            hud.blit(mode_text, (220, 12))
            # Blit HUD on top of background/grid (will be drawn when this panel is called)
            self.screen.blit(hud, (0, 0))
        except Exception:
            pass
        
        panel_x = GRID_LEFT_PADDING + GRID_ROWS * CELL_SIZE + SIDEBAR_SPACING
        y_offset = 20
        spacing = 12  # Increased spacing for better breathing room
        
        # Panel background with gradient effect and shadow
        panel_rect = pygame.Rect(panel_x-10, 10, INFO_PANEL_WIDTH, WINDOW_HEIGHT-20)
        
        # Draw shadow
        shadow_surf = pygame.Surface((INFO_PANEL_WIDTH + 4, WINDOW_HEIGHT - 20 + 4), pygame.SRCALPHA)
        shadow_surf.fill((0, 0, 0, 80))
        self.screen.blit(shadow_surf, (panel_x - 8, 12))
        
        # Main panel background with subtle gradient
        self.draw_rounded_rect(self.screen, (panel_x-10, 10, INFO_PANEL_WIDTH, WINDOW_HEIGHT-20), 
                              CARD_BG, 14, 2, LIGHT_BG)
        
        # Add subtle inner glow at top
        glow_surf = pygame.Surface((INFO_PANEL_WIDTH - 20, 60), pygame.SRCALPHA)
        for i in range(60):
            alpha = int(30 * (1 - i / 60))
            pygame.draw.line(glow_surf, (*ACCENT, alpha), (0, i), (INFO_PANEL_WIDTH - 20, i))
        self.screen.blit(glow_surf, (panel_x, 10))
        
        # Enhanced title section with icon-like decoration
        title_y = y_offset
        # Title with gradient effect
        title = self.heading_font.render("MazeRunner X", True, TEXT_WHITE)
        self.screen.blit(title, (panel_x + 15, title_y))
        
        # Decorative accent line with gradient
        accent_line = pygame.Surface((180, 3), pygame.SRCALPHA)
        for i in range(180):
            alpha = int(255 * (1 - i / 180))
            pygame.draw.line(accent_line, (*ACCENT, alpha), (i, 0), (i, 3))
        self.screen.blit(accent_line, (panel_x + 15, title_y + 30))
        
        # Small decorative dot
        pygame.draw.circle(self.screen, ACCENT, (panel_x + 200, title_y + 15), 3)
        
        y_offset += 50
        
        # Mode card (enhanced with icon and better styling)
        mode_height = 70
        mode_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, mode_height)
        
        # Card shadow
        shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 2, mode_height + 2), pygame.SRCALPHA)
        shadow_surf.fill((0, 0, 0, 60))
        self.screen.blit(shadow_surf, (panel_x + 11, y_offset + 1))
        
        self.draw_rounded_rect(self.screen, mode_card_rect, LIGHT_BG, 14, 1, (60, 65, 90))
        
        # Left accent bar
        pygame.draw.rect(self.screen, ACCENT, (panel_x + 10, y_offset + 8, 4, mode_height - 16), border_radius=2)
        
        # Icon-like decoration (small square)
        icon_rect = pygame.Rect(panel_x + 20, y_offset + 12, 8, 8)
        pygame.draw.rect(self.screen, ACCENT_LIGHT, icon_rect, border_radius=2)
        
        mode_label = self.tiny_font.render("GAME MODE", True, TEXT_GRAY)
        self.screen.blit(mode_label, (panel_x+35, y_offset+10))
        mode_value = self.body_font.render(self.mode.value.upper().replace("_", " "), True, ACCENT_LIGHT)
        self.screen.blit(mode_value, (panel_x+35, y_offset+32))
        
        # Small badge indicator
        badge_width = 12
        badge_height = 12
        badge_x = panel_x + INFO_PANEL_WIDTH - 50
        badge_y = y_offset + 10
        pygame.draw.circle(self.screen, ACCENT, (badge_x, badge_y), 6)
        pygame.draw.circle(self.screen, ACCENT_LIGHT, (badge_x, badge_y), 4)
        
        y_offset += mode_height + spacing
        
        # Algorithm card (enhanced with icon and better styling)
        algo_height = 70
        algo_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, algo_height)
        
        # Card shadow
        shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 2, algo_height + 2), pygame.SRCALPHA)
        shadow_surf.fill((0, 0, 0, 60))
        self.screen.blit(shadow_surf, (panel_x + 11, y_offset + 1))
        
        self.draw_rounded_rect(self.screen, algo_card_rect, LIGHT_BG, 14, 1, (60, 65, 90))
        
        # Left accent bar
        pygame.draw.rect(self.screen, INFO, (panel_x + 10, y_offset + 8, 4, algo_height - 16), border_radius=2)
        
        # Icon-like decoration (small circle)
        pygame.draw.circle(self.screen, INFO, (panel_x + 24, y_offset + 16), 4)
        pygame.draw.circle(self.screen, (100, 150, 255), (panel_x + 24, y_offset + 16), 2)
        
        algo_label = self.tiny_font.render("ALGORITHM", True, TEXT_GRAY)
        self.screen.blit(algo_label, (panel_x+35, y_offset+10))
        algo_names = {
            Algorithm.DIJKSTRA: "Dijkstra",
            Algorithm.ASTAR_MANHATTAN: "A* (Manhattan)",
            Algorithm.ASTAR_EUCLIDEAN: "A* (Euclidean)",
            Algorithm.BIDIRECTIONAL: "Bidirectional A*",
            Algorithm.MULTI_GOAL: "Multi-Goal"
        }
        algo_value = self.body_font.render(algo_names[self.algorithm], True, TEXT_WHITE)
        self.screen.blit(algo_value, (panel_x+35, y_offset+32))
        
        # Small badge indicator
        badge_x = panel_x + INFO_PANEL_WIDTH - 50
        badge_y = y_offset + 10
        pygame.draw.circle(self.screen, INFO, (badge_x, badge_y), 6)
        pygame.draw.circle(self.screen, (100, 150, 255), (badge_x, badge_y), 4)
        
        y_offset += algo_height + spacing
        
        # Player stats card (enhanced with gradient and better styling)
        num_stats = 3 + (1 if self.energy_system else 0)
        player_height = 45 + num_stats * 22 + (15 if self.energy_system else 0)
        player_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, player_height)
        
        # Card shadow
        shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 4, player_height + 4), pygame.SRCALPHA)
        shadow_surf.fill((0, 0, 0, 80))
        self.screen.blit(shadow_surf, (panel_x + 12, y_offset + 2))
        
        # Draw highlighted background with gradient effect
        player_card_bg = (50, 55, 80)
        self.draw_rounded_rect(self.screen, player_card_rect, player_card_bg, 16, 3, ACCENT)
        
        # Gradient overlay at top
        gradient_surf = pygame.Surface((INFO_PANEL_WIDTH-40, 30), pygame.SRCALPHA)
        for i in range(30):
            alpha = int(40 * (1 - i / 30))
            pygame.draw.line(gradient_surf, (*ACCENT, alpha), (0, i), (INFO_PANEL_WIDTH-40, i))
        self.screen.blit(gradient_surf, (panel_x + 10, y_offset))
        
        # Left accent bar (thicker)
        pygame.draw.rect(self.screen, ACCENT, (panel_x + 10, y_offset + 10, 5, player_height - 20), border_radius=2)
        
        # Player icon decoration
        icon_x, icon_y = panel_x + 22, y_offset + 15
        # Draw a simple player icon (circle with triangle)
        pygame.draw.circle(self.screen, ACCENT_LIGHT, (icon_x, icon_y), 6)
        # Small triangle pointing up
        triangle_points = [(icon_x, icon_y - 4), (icon_x - 3, icon_y + 2), (icon_x + 3, icon_y + 2)]
        pygame.draw.polygon(self.screen, TEXT_WHITE, triangle_points)
        
        # Highlighted title with accent color
        player_title = self.small_font.render("PLAYER STATS", True, ACCENT_LIGHT)
        self.screen.blit(player_title, (panel_x+35, y_offset+12))
        
        # Enhanced accent underline with gradient
        underline_surf = pygame.Surface((INFO_PANEL_WIDTH-60, 3), pygame.SRCALPHA)
        for i in range(INFO_PANEL_WIDTH-60):
            alpha = int(255 * (1 - i / (INFO_PANEL_WIDTH-60)))
            pygame.draw.line(underline_surf, (*ACCENT, min(255, alpha + 100)), (i, 0), (i, 3))
        self.screen.blit(underline_surf, (panel_x+35, y_offset+32))
        
        # Get algorithm computation time
        algo_speed = 0.0
        if self.pathfinding_result and hasattr(self.pathfinding_result, 'computation_time'):
            algo_speed = self.pathfinding_result.computation_time
        
        stats = [
            f"Cost: {self.player_cost:.1f}",
            f"Pos: ({self.player_pos[0]}, {self.player_pos[1]})",
            f"Algo Speed: {algo_speed:.2f}ms",
        ]
        # Only show checkpoints if not in explore mode
        if self.mode != GameMode.EXPLORE:
            stats.append(f"Checkpoints: {len(self.visited_checkpoints)}/{len(self.checkpoints)}")
        
        if self.energy_system:
            energy_pct = (self.player_energy / self.max_energy) * 100
            stats.append(f"Energy: {energy_pct:.0f}%")
            # Enhanced energy bar
            bar_width = INFO_PANEL_WIDTH - 70
            bar_height = 10
            bar_x = panel_x + 35
            bar_y = y_offset + 45 + num_stats * 22
            
            # Bar background with border
            pygame.draw.rect(self.screen, DARK_BG, (bar_x, bar_y, bar_width, bar_height), border_radius=5)
            pygame.draw.rect(self.screen, (30, 35, 50), (bar_x, bar_y, bar_width, bar_height), width=1, border_radius=5)
            
            fill_width = int(bar_width * (self.player_energy / self.max_energy))
            energy_color = SUCCESS if energy_pct > 50 else WARNING if energy_pct > 25 else DANGER
            
            if fill_width > 0:
                # Bar fill with gradient
                fill_surf = pygame.Surface((fill_width, bar_height), pygame.SRCALPHA)
                for i in range(fill_width):
                    alpha = int(255 * (1 - i / max(1, fill_width)))
                    pygame.draw.line(fill_surf, (*energy_color, 255), (i, 0), (i, bar_height))
                self.screen.blit(fill_surf, (bar_x, bar_y))
                
                # Inner highlight
                highlight_height = 3
                highlight_y = bar_y + (bar_height - highlight_height) // 2
                highlight_surf = pygame.Surface((fill_width, highlight_height), pygame.SRCALPHA)
                highlight_surf.fill((255, 255, 255, 80))
                self.screen.blit(highlight_surf, (bar_x, highlight_y))
                
                # Glow effect
                glow_surf = pygame.Surface((fill_width + 4, bar_height + 4), pygame.SRCALPHA)
                glow_surf.fill((*energy_color, 60))
                self.screen.blit(glow_surf, (bar_x - 2, bar_y - 2))
        
        # Draw stats with better visibility and icons
        for i, stat in enumerate(stats):
            # Small bullet point
            pygame.draw.circle(self.screen, ACCENT, (panel_x + 35, y_offset + 45 + i*22 + 7), 2)
            # Stat text
            surf = self.body_font.render(stat, True, TEXT_WHITE)
            self.screen.blit(surf, (panel_x+45, y_offset+45 + i*22))
        
        y_offset += player_height + spacing
        
        # AI stats card (enhanced, conditional)
        if self.mode == GameMode.AI_DUEL or self.show_ai_path:
            num_ai_stats = 4 + (3 if self.mode == GameMode.AI_DUEL else 0)
            ai_height = 40 + num_ai_stats * 20
            ai_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, ai_height)
            
            # Highlight when in AI Duel mode
            if self.mode == GameMode.AI_DUEL:
                ai_card_bg = (50, 55, 80)
                border_width = 3
                border_color = DANGER  # Red for AI opponent
                title_color = DANGER
                accent_color = DANGER
            else:
                ai_card_bg = LIGHT_BG
                border_width = 1
                border_color = (60, 65, 90)
                title_color = TEXT_GRAY
                accent_color = INFO
            
            # Card shadow
            shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 2, ai_height + 2), pygame.SRCALPHA)
            shadow_surf.fill((0, 0, 0, 60))
            self.screen.blit(shadow_surf, (panel_x + 11, y_offset + 1))
            
            self.draw_rounded_rect(self.screen, ai_card_rect, ai_card_bg, 14, border_width, border_color)
            
            # Left accent bar
            pygame.draw.rect(self.screen, accent_color, (panel_x + 10, y_offset + 10, 4, ai_height - 20), border_radius=2)
            
            # AI icon decoration (ghost-like shape)
            icon_x, icon_y = panel_x + 22, y_offset + 15
            # Simple ghost icon
            pygame.draw.circle(self.screen, accent_color, (icon_x, icon_y - 2), 5)
            # Wavy bottom
            wavy_points = [(icon_x - 5, icon_y + 3), (icon_x - 3, icon_y + 1), (icon_x, icon_y + 3),
                          (icon_x + 3, icon_y + 1), (icon_x + 5, icon_y + 3)]
            pygame.draw.polygon(self.screen, accent_color, wavy_points)
            
            ai_title_font = self.small_font if self.mode == GameMode.AI_DUEL else self.tiny_font
            ai_title = ai_title_font.render("AI STATS", True, title_color)
            self.screen.blit(ai_title, (panel_x+35, y_offset+12 if self.mode == GameMode.AI_DUEL else y_offset+10))
            
            if border_color:
                underline_surf = pygame.Surface((INFO_PANEL_WIDTH-60, 2), pygame.SRCALPHA)
                for i in range(INFO_PANEL_WIDTH-60):
                    alpha = int(200 * (1 - i / max(1, INFO_PANEL_WIDTH-60)))
                    pygame.draw.line(underline_surf, (*accent_color, alpha + 55), (i, 0), (i, 2))
                self.screen.blit(underline_surf, (panel_x+35, y_offset+32))
            
            if self.pathfinding_result:
                ai_stats = [
                    f"Total Cost: {self.pathfinding_result.cost:.1f}",
                    f"Path Length: {len(self.ai_path)}",
                    f"Time Taken: {self.pathfinding_result.computation_time:.2f}ms",
                    f"Nodes Explored: {self.pathfinding_result.nodes_explored}",
                ]
                if self.mode == GameMode.AI_DUEL:
                    ai_stats.append(f"Pos: ({self.ai_pos[0]}, {self.ai_pos[1]})")
                    ai_stats.append(f"AI Cost: {self.ai_cost:.1f}")
                    ai_stats.append(f"Duel Mode: {'Blind' if self.blind_duel else 'Normal'}")
            else:
                ai_stats = ["No path computed"]
            
            for i, stat in enumerate(ai_stats):
                font = self.body_font if self.mode == GameMode.AI_DUEL else self.tiny_font
                # Small bullet point
                pygame.draw.circle(self.screen, accent_color, (panel_x + 35, y_offset + 45 + i*20 + 7), 2)
                surf = font.render(stat, True, TEXT_WHITE)
                offset_y = y_offset + (45 if self.mode == GameMode.AI_DUEL else 40)
                self.screen.blit(surf, (panel_x+45, offset_y + i*20))
            
            y_offset += ai_height + spacing
        
        # Algorithm comparison (enhanced, extension feature)
        if self.algorithm_comparison and self.comparison_results:
            comp_height = 40 + len(self.comparison_results) * 24 + 5
            # Check if it fits
            if y_offset + comp_height < WINDOW_HEIGHT - 20:
                comp_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, comp_height)
                
                # Card shadow
                shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 2, comp_height + 2), pygame.SRCALPHA)
                shadow_surf.fill((0, 0, 0, 60))
                self.screen.blit(shadow_surf, (panel_x + 11, y_offset + 1))
                
                self.draw_rounded_rect(self.screen, comp_card_rect, LIGHT_BG, 14, 1, (60, 65, 90))
                
                # Left accent bar
                pygame.draw.rect(self.screen, INFO, (panel_x + 10, y_offset + 10, 4, comp_height - 20), border_radius=2)
                
                # Comparison icon decoration
                icon_x, icon_y = panel_x + 22, y_offset + 15
                # Simple comparison icon (two overlapping circles)
                pygame.draw.circle(self.screen, INFO, (icon_x - 2, icon_y), 4, width=1)
                pygame.draw.circle(self.screen, INFO, (icon_x + 2, icon_y), 4, width=1)
                
                comp_title = self.tiny_font.render("ALGORITHM COMPARISON", True, TEXT_GRAY)
                self.screen.blit(comp_title, (panel_x+35, y_offset+12))
                
                # Underline
                pygame.draw.rect(self.screen, (80, 85, 110), (panel_x+35, y_offset+28, INFO_PANEL_WIDTH-70, 1), border_radius=1)
                
                algo_names_short = {
                    Algorithm.DIJKSTRA: "Dijkstra",
                    Algorithm.ASTAR_MANHATTAN: "A* (M)",
                    Algorithm.ASTAR_EUCLIDEAN: "A* (E)",
                    Algorithm.BIDIRECTIONAL: "Bidir A*"
                }
                
                y_comp = y_offset + 38
                for algo, result in self.comparison_results.items():
                    # Small bullet point
                    pygame.draw.circle(self.screen, INFO, (panel_x + 35, y_comp + 7), 2)
                    # Text
                    text = f"{algo_names_short.get(algo, 'Unknown')}: {result.cost:.1f}, {result.nodes_explored}n, {result.computation_time:.1f}ms"
                    surf = self.tiny_font.render(text, True, TEXT_WHITE)
                    self.screen.blit(surf, (panel_x+45, y_comp))
                    y_comp += 24
                
                y_offset += comp_height + spacing
        
        # Controls card (enhanced with better styling)
        controls = [
            "Arrow Keys - Move",
            "Mouse Click - Move",
            "SPACE - Compute Path",
            "V - Toggle Path",
            "P - Music",
            "R - Reset",
            "ESC - Pause",
            "F11 - Fullscreen"
        ]
        # Add "A - Algorithm" only for non-multigoal modes
        if self.mode != GameMode.MULTI_GOAL:
            controls.insert(5, "A - Algorithm")

        # Add "E - Enable Energy Fuel" in explore and multigoal modes
        if self.mode == GameMode.EXPLORE or self.mode == GameMode.MULTI_GOAL:
            # Insert "E - Enable Energy Fuel" where "D - Debug View" would be (after "P - Music")
            controls.insert(5, "E - Enable Energy Fuel")
        else:
            # Add "D - Debug View" for non-explore modes
            controls.insert(5, "D - Debug View")
        # Add "H - Hint" for all modes except AI Duel (after "R - Reset", which is now at index 7)
        if self.mode != GameMode.AI_DUEL:
            # After inserting at index 5, "R - Reset" is at index 7, so insert "H - Hint" at index 8
            controls.insert(8, "H - Hint")
        # Add "F - Fog of War" and "C - Compare" only for AI Duel mode
        if self.mode == GameMode.AI_DUEL:
            controls.insert(8, "F - Fog of War")
            controls.insert(9, "C - Compare")
        
        # Calculate available space
        remaining_space = WINDOW_HEIGHT - y_offset - 20
        controls_height = min(40 + len(controls) * 18, remaining_space - 10)
        max_visible_controls = (controls_height - 40) // 18
        controls_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, controls_height)
        
        # Card shadow
        shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 2, controls_height + 2), pygame.SRCALPHA)
        shadow_surf.fill((0, 0, 0, 60))
        self.screen.blit(shadow_surf, (panel_x + 11, y_offset + 1))
        
        self.draw_rounded_rect(self.screen, controls_card_rect, LIGHT_BG, 14, 1, (60, 65, 90))
        
        # Left accent bar
        pygame.draw.rect(self.screen, WARNING, (panel_x + 10, y_offset + 10, 4, controls_height - 20), border_radius=2)
        
        # Keyboard icon decoration
        icon_x, icon_y = panel_x + 22, y_offset + 15
        # Simple keyboard icon (rectangle with lines)
        pygame.draw.rect(self.screen, WARNING, (icon_x - 4, icon_y - 2, 8, 5), width=1, border_radius=1)
        pygame.draw.line(self.screen, WARNING, (icon_x - 2, icon_y), (icon_x + 2, icon_y), 1)
        
        controls_title = self.tiny_font.render("CONTROLS", True, TEXT_GRAY)
        self.screen.blit(controls_title, (panel_x+35, y_offset+12))
        
        # Underline
        pygame.draw.rect(self.screen, (80, 85, 110), (panel_x+35, y_offset+28, INFO_PANEL_WIDTH-70, 1), border_radius=1)
        
        for i, control in enumerate(controls[:max_visible_controls]):
            # Split key and description
            if " - " in control:
                key_part, desc_part = control.split(" - ", 1)
                # Key badge
                key_width = self.tiny_font.size(key_part)[0] + 8
                key_rect = (panel_x + 35, y_offset + 38 + i*18, key_width, 14)
                pygame.draw.rect(self.screen, (40, 45, 70), key_rect, border_radius=3)
                pygame.draw.rect(self.screen, (60, 65, 90), key_rect, width=1, border_radius=3)
                key_surf = self.tiny_font.render(key_part, True, ACCENT_LIGHT)
                self.screen.blit(key_surf, (panel_x + 39, y_offset + 40 + i*18))
                # Description
                desc_surf = self.tiny_font.render(desc_part, True, TEXT_WHITE)
                self.screen.blit(desc_surf, (panel_x + 35 + key_width + 6, y_offset + 40 + i*18))
            else:
                surf = self.tiny_font.render(control, True, TEXT_WHITE)
                self.screen.blit(surf, (panel_x+35, y_offset+38 + i*18))
        
        y_offset += controls_height + spacing
        
        # Legend card (enhanced, only if space available)
        legend = [
            ("Grass = 1", TERRAIN_COLORS["GRASS"]),
            ("Water = 3", TERRAIN_COLORS["WATER"]),
            ("Mud = 5", TERRAIN_COLORS["MUD"]),
            ("Lava = ∞", TERRAIN_COLORS["LAVA"]),
        ]
        
        if y_offset + 100 < WINDOW_HEIGHT - 10:
            legend_height = 40 + len(legend) * 24
            legend_card_rect = (panel_x + 10, y_offset, INFO_PANEL_WIDTH-40, legend_height)
            
            # Card shadow
            shadow_surf = pygame.Surface((INFO_PANEL_WIDTH-40 + 2, legend_height + 2), pygame.SRCALPHA)
            shadow_surf.fill((0, 0, 0, 60))
            self.screen.blit(shadow_surf, (panel_x + 11, y_offset + 1))
            
            self.draw_rounded_rect(self.screen, legend_card_rect, LIGHT_BG, 14, 1, (60, 65, 90))
            
            # Left accent bar
            pygame.draw.rect(self.screen, SUCCESS, (panel_x + 10, y_offset + 10, 4, legend_height - 20), border_radius=2)
            
            # Map icon decoration
            icon_x, icon_y = panel_x + 22, y_offset + 15
            # Simple map icon (grid)
            for dx in range(2):
                for dy in range(2):
                    pygame.draw.rect(self.screen, SUCCESS, (icon_x + dx*3, icon_y + dy*3, 2, 2), width=1)
            
            legend_title = self.tiny_font.render("TERRAIN COSTS", True, TEXT_GRAY)
            self.screen.blit(legend_title, (panel_x+35, y_offset+12))
            
            # Underline
            pygame.draw.rect(self.screen, (80, 85, 110), (panel_x+35, y_offset+28, INFO_PANEL_WIDTH-70, 1), border_radius=1)
            
            for i, (text, color) in enumerate(legend):
                # Text
                surf = self.tiny_font.render(text, True, TEXT_WHITE)
                self.screen.blit(surf, (panel_x+35, y_offset+38 + i*24))
                
                # Enhanced color swatch with border and shadow
                swatch_x = panel_x + INFO_PANEL_WIDTH - 60
                swatch_y = y_offset + 38 + i*24
                swatch_size = 18
                
                # Shadow
                shadow_rect = pygame.Rect(swatch_x + 1, swatch_y + 1, swatch_size, swatch_size)
                pygame.draw.rect(self.screen, (0, 0, 0, 100), shadow_rect, border_radius=3)
                
                # Color swatch with border
                swatch_rect = pygame.Rect(swatch_x, swatch_y, swatch_size, swatch_size)
                pygame.draw.rect(self.screen, color, swatch_rect, border_radius=3)
                pygame.draw.rect(self.screen, (60, 65, 90), swatch_rect, width=1, border_radius=3)
                
                # Inner highlight
                highlight_rect = pygame.Rect(swatch_x + 2, swatch_y + 2, swatch_size - 4, 4)
                highlight_surf = pygame.Surface((swatch_size - 4, 4), pygame.SRCALPHA)
                highlight_surf.fill((255, 255, 255, 60))
                self.screen.blit(highlight_surf, (swatch_x + 2, swatch_y + 2))
        
        # Game over overlay
        if self.game_over:
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            self.screen.blit(overlay, (0, 0))
            
            winner_width = 450
            winner_height = 220
            card_x = (WINDOW_WIDTH - winner_width) // 2
            card_y = (WINDOW_HEIGHT - winner_height) // 2
            
            self.draw_rounded_rect(self.screen, (card_x, card_y, winner_width, winner_height), 
                                  CARD_BG, 16, 3, ACCENT)
            
            winner_text = f"{self.winner} WINS!"
            winner_color = SUCCESS if self.winner == "Player" else DANGER
            winner_surf = self.title_font.render(winner_text, True, winner_color)
            self.screen.blit(winner_surf, (card_x + (winner_width - winner_surf.get_width()) // 2, card_y + 50))
            
            if self.game_over_reason:
                reason_surf = self.body_font.render(self.game_over_reason, True, TEXT_GRAY)
                self.screen.blit(reason_surf, (card_x + (winner_width - reason_surf.get_width()) // 2, card_y + 100))
            
            restart_text = "Press R to return to menu"
            restart_surf = self.body_font.render(restart_text, True, TEXT_GRAY)
            self.screen.blit(restart_surf, (card_x + (winner_width - restart_surf.get_width()) // 2, card_y + 150))
    
    def update_countdown(self, current_time: float):
        """Update countdown state for AI Duel Mode"""
        if not self.countdown_active:
            return
        if self.countdown_start_time is None:
            # Delay countdown start until the game loop is actively rendering
            self.countdown_start_time = current_time
        
        elapsed = current_time - self.countdown_start_time
        
        if elapsed >= self.countdown_duration:
            # Countdown finished
            self.countdown_active = False
            self.countdown_phase = None
            self.countdown_start_time = None
        elif elapsed >= 3.0:
            self.countdown_phase = "Go"
        elif elapsed >= 2.0:
            self.countdown_phase = 1
        elif elapsed >= 1.0:
            self.countdown_phase = 2
        else:
            self.countdown_phase = 3
    
    def update_level_announcement(self, current_time: float):
        """Update level announcement state for Level Mode"""
        if not self.level_announcement_active:
            return
        if self.level_announcement_start_time is None:
            self.level_announcement_start_time = current_time
        
        elapsed = current_time - self.level_announcement_start_time
        
        # Longer duration for levels with instructions (Medium and Hard)
        duration = 4.0 if self.level_instruction_active else self.level_announcement_duration
        
        if elapsed >= duration:
            # Announcement finished, start countdown
            self.level_announcement_active = False
            self.level_announcement_start_time = None
            self.level_instruction_active = False  # Reset instruction flag
            self.level_countdown_active = True
            self.level_countdown_start_time = None
    
    def update_level_countdown(self, current_time: float):
        """Update level countdown state for Level Mode"""
        if not self.level_countdown_active:
            return
        if self.level_countdown_start_time is None:
            self.level_countdown_start_time = current_time
        
        elapsed = current_time - self.level_countdown_start_time
        
        if elapsed >= self.level_countdown_duration:
            # Countdown finished
            self.level_countdown_active = False
            self.level_countdown_phase = None
            self.level_countdown_start_time = None
        elif elapsed >= 3.0:
            self.level_countdown_phase = "Go"
        elif elapsed >= 2.0:
            self.level_countdown_phase = 1
        elif elapsed >= 1.0:
            self.level_countdown_phase = 2
        else:
            self.level_countdown_phase = 3
    
    def draw_level_announcement(self):
        """Draw level announcement overlay for Level Mode"""
        if not self.level_announcement_active:
            return
        
        # Semi-transparent overlay
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        # Draw level text
        level_font = pygame.font.Font(None, 80)
        level_text = level_font.render(self.level_announcement_text, True, (255, 255, 255))
        text_rect = level_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40))
        self.screen.blit(level_text, text_rect)
        
        # Draw instruction message for Medium and Hard levels
        if self.level_instruction_active and self.level_instruction_text:
            instruction_font = pygame.font.Font(None, 50)
            instruction_text = instruction_font.render(self.level_instruction_text, True, (255, 220, 100))
            instr_rect = instruction_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 30))
            self.screen.blit(instruction_text, instr_rect)
            
            if self.level_instruction_subtext:
                subtext_font = pygame.font.Font(None, 36)
                subtext = subtext_font.render(self.level_instruction_subtext, True, (200, 200, 200))
                sub_rect = subtext.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 75))
                self.screen.blit(subtext, sub_rect)
    
    def draw_level_countdown(self):
        """Draw countdown overlay for Level Mode"""
        if not self.level_countdown_active or self.level_countdown_phase is None:
            return
        
        # Semi-transparent overlay
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        # Draw countdown number or "Go"
        if isinstance(self.level_countdown_phase, int):
            countdown_font = pygame.font.Font(None, 150)
            countdown_text = countdown_font.render(str(self.level_countdown_phase), True, (255, 255, 100))
        else:
            countdown_font = pygame.font.Font(None, 120)
            countdown_text = countdown_font.render(self.level_countdown_phase, True, (100, 255, 100))
        
        text_rect = countdown_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
        self.screen.blit(countdown_text, text_rect)
    
    def draw_countdown(self):
        """Draw countdown overlay for AI Duel Mode"""
        if not self.countdown_active or self.countdown_phase is None:
            return
        
        # Semi-transparent overlay
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        # Determine text and color based on phase
        if self.countdown_phase == "Go":
            text = "GO!"
            color = SUCCESS
            # Larger size for "Go"
            font_size = 140
        else:
            text = str(self.countdown_phase)
            color = WARNING
            font_size = 120
        
        # Create font with appropriate size
        countdown_font = self._get_countdown_font(font_size)
        
        # Add pulsing effect
        pulse = self.anim_manager.pulse(0.9, 1.1)
        
        # Render text with shadow for better visibility
        text_surf = countdown_font.render(text, True, color)
        shadow_surf = countdown_font.render(text, True, (0, 0, 0, 200))
        
        # Apply pulse scaling
        if pulse != 1.0:
            text_surf = pygame.transform.smoothscale(text_surf, 
                                                     (int(text_surf.get_width() * pulse), 
                                                      int(text_surf.get_height() * pulse)))
            shadow_surf = pygame.transform.smoothscale(shadow_surf, 
                                                       (int(shadow_surf.get_width() * pulse), 
                                                        int(shadow_surf.get_height() * pulse)))
        
        # Center the text
        text_rect = text_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
        shadow_rect = shadow_surf.get_rect(center=(WINDOW_WIDTH // 2 + 4, WINDOW_HEIGHT // 2 + 4))
        
        # Draw shadow first, then text
        shadow_overlay = pygame.Surface((shadow_surf.get_width(), shadow_surf.get_height()), pygame.SRCALPHA)
        shadow_overlay.fill((0, 0, 0, 200))
        shadow_overlay.blit(shadow_surf, (0, 0))
        self.screen.blit(shadow_overlay, shadow_rect)
        self.screen.blit(text_surf, text_rect)
    
    def draw_pause_overlay(self):
        """Draw pause overlay when game is paused"""
        if not self.paused:
            return
        
        # Semi-transparent overlay
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))
        
        # Pause card
        pause_width = 400
        pause_height = 180
        card_x = (WINDOW_WIDTH - pause_width) // 2
        card_y = (WINDOW_HEIGHT - pause_height) // 2
        
        self.draw_rounded_rect(self.screen, (card_x, card_y, pause_width, pause_height), 
                              CARD_BG, 16, 3, ACCENT)
        
        # Pause text with pulsing animation
        pulse = self.anim_manager.pulse(0.9, 1.0)
        pause_text = "PAUSED"
        pause_surf = self.title_font.render(pause_text, True, WARNING)
        pause_rect = pause_surf.get_rect(center=(WINDOW_WIDTH // 2, card_y + 60))
        
        # Add simple shadow/glow effect
        shadow_surf = self.title_font.render(pause_text, True, (0, 0, 0, 100))
        shadow_rect = shadow_surf.get_rect(center=(WINDOW_WIDTH // 2 + 2, card_y + 62))
        # Draw shadow with alpha
        shadow_overlay = pygame.Surface((shadow_surf.get_width(), shadow_surf.get_height()), pygame.SRCALPHA)
        shadow_overlay.fill((0, 0, 0, 100))
        shadow_overlay.blit(shadow_surf, (0, 0))
        self.screen.blit(shadow_overlay, shadow_rect)
        
        # Apply pulse scaling
        if pulse != 1.0:
            pause_surf = pygame.transform.smoothscale(pause_surf, 
                                                     (int(pause_surf.get_width() * pulse), 
                                                      int(pause_surf.get_height() * pulse)))
            pause_rect = pause_surf.get_rect(center=(WINDOW_WIDTH // 2, card_y + 60))
        
        self.screen.blit(pause_surf, pause_rect)
        
        # Instruction text
        instruction_text = "Press ESC to resume"
        instruction_surf = self.body_font.render(instruction_text, True, TEXT_GRAY)
        instruction_rect = instruction_surf.get_rect(center=(WINDOW_WIDTH // 2, card_y + 120))
        self.screen.blit(instruction_surf, instruction_rect)
    
    def draw_loading_screen(self):
        """Draw loading screen when restarting"""
        if not self.restarting:
            return
        
        render_loading_overlay(self.screen, self.anim_manager.time)
    
    def run(self):
        """Main game loop"""
        running = True
        ai_move_timer = 0
        last_time = time.time()
        
        while running:
            current_time = time.time()
            dt = current_time - last_time
            last_time = current_time
            
            self.clock.tick(60)
            
            # Update animations (always update for visual effects)
            self.anim_manager.update(dt)
            
            # Update path animation (for toggle path feature)
            if self.show_ai_path and self.path_animation_active and not self.path_animation_complete:
                self.path_animation_timer += dt
                # Calculate animation speed based on algorithm computation time
                # The entire path should complete in a time proportional to the algorithm speed
                if self.pathfinding_result and self.ai_path and len(self.ai_path) > 0:
                    # Base interval: complete the animation in roughly (computation_time * 10) milliseconds
                    # but ensure minimum 0.01s and maximum 0.1s per circle
                    algo_time_ms = self.pathfinding_result.computation_time if self.pathfinding_result.computation_time > 0 else 1.0
                    # Scale: faster algorithm = faster animation
                    # Animation completes in algo_time_ms * 5 milliseconds total, spread across all circles
                    total_animation_time = max(0.5, min(3.0, algo_time_ms * 0.05))  # 0.5s to 3s total
                    interval = total_animation_time / max(1, len(self.ai_path))
                    interval = max(0.01, min(0.1, interval))  # Clamp between 10ms and 100ms per circle
                else:
                    interval = 0.03  # Default 30ms per circle
                
                if self.path_animation_timer >= interval:
                    self.path_animation_timer = 0.0
                    self.path_animation_index += 1
                    if self.ai_path and self.path_animation_index >= len(self.ai_path):
                        self.path_animation_complete = True
            
            # Update countdown for AI Duel Mode (only when not paused)
            if self.mode == GameMode.AI_DUEL and not self.paused:
                self.update_countdown(current_time)
            
            # Update level announcement and countdown for Level Mode
            if self.mode == GameMode.LEVEL and not self.paused:
                self.update_level_announcement(current_time)
                self.update_level_countdown(current_time)
                
                # Hard mode (Level 3): Dynamic terrain and wall shifting
                if self.current_level == 3 and not self.level_announcement_active and not self.level_countdown_active and not self.game_over:
                    self.hard_mode_terrain_timer += 1
                    self.hard_mode_wall_timer += 1
                    
                    if self.hard_mode_terrain_timer >= self.hard_mode_terrain_interval:
                        self.update_hard_mode_terrain()
                        self.hard_mode_terrain_timer = 0
                    
                    if self.hard_mode_wall_timer >= self.hard_mode_wall_interval:
                        self.update_hard_mode_walls()
                        self.hard_mode_wall_timer = 0
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.VIDEORESIZE:
                    self._handle_window_resize(event.w, event.h)
                    continue
                
                # Mouse click control
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left mouse button
                        # Prevent movement during level announcement/countdown
                        level_blocked = self.mode == GameMode.LEVEL and (self.level_announcement_active or self.level_countdown_active)
                        if not self.paused and not level_blocked:  # Only allow movement when not paused
                            mouse_x, mouse_y = self._normalize_point(event.pos)
                            # If the return-to-menu button was clicked, exit to menu
                            # Return-to-menu button removed; clicks here will be handled as grid clicks below.

                            # Check if click is within the grid area
                            grid_start_x = GRID_LEFT_PADDING
                            grid_start_y = GRID_TOP_PADDING
                            
                            # Use dynamic cell size for Level Mode
                            if self.mode == GameMode.LEVEL:
                                cell_size = self.level_cell_size
                                grid_rows = len(self.grid)
                                grid_cols = len(self.grid[0])
                            else:
                                cell_size = CELL_SIZE
                                grid_rows = GRID_ROWS
                                grid_cols = GRID_COLS
                            
                            grid_width = grid_cols * cell_size
                            grid_height = grid_rows * cell_size

                            if (grid_start_x <= mouse_x < grid_start_x + grid_width and
                                grid_start_y <= mouse_y < grid_start_y + grid_height):
                                # Calculate which cell was clicked
                                cell_j = int((mouse_x - grid_start_x) // cell_size)
                                cell_i = int((mouse_y - grid_start_y) // cell_size)

                                if 0 <= cell_i < grid_rows and 0 <= cell_j < grid_cols:
                                    target_pos = (cell_i, cell_j)

                                    # Check if target is valid (not lava)
                                    if self.grid[cell_i][cell_j] != TerrainType.LAVA:
                                        # Calculate path to target
                                        path_result = self.a_star(tuple(self.player_pos), target_pos, "manhattan")

                                        if path_result.path and len(path_result.path) > 1:
                                            # Move one step toward the target
                                            next_step = path_result.path[1]
                                            dx = next_step[0] - self.player_pos[0]
                                            dy = next_step[1] - self.player_pos[1]
                                            self.move_player(dx, dy)
                    
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        # Toggle pause
                        self.paused = not self.paused
                    elif event.key == pygame.K_F11:
                        self._toggle_fullscreen()
                    elif event.key == pygame.K_UP:
                        if not self.paused and not (self.mode == GameMode.LEVEL and (self.level_announcement_active or self.level_countdown_active)):
                            self.move_player(-1, 0)
                    elif event.key == pygame.K_DOWN:
                        if not self.paused and not (self.mode == GameMode.LEVEL and (self.level_announcement_active or self.level_countdown_active)):
                            self.move_player(1, 0)
                    elif event.key == pygame.K_LEFT:
                        if not self.paused and not (self.mode == GameMode.LEVEL and (self.level_announcement_active or self.level_countdown_active)):
                            self.move_player(0, -1)
                    elif event.key == pygame.K_RIGHT:
                        if not self.paused and not (self.mode == GameMode.LEVEL and (self.level_announcement_active or self.level_countdown_active)):
                            self.move_player(0, 1)
                    elif event.key == pygame.K_SPACE:
                        if not self.paused:
                            self.compute_ai_path()
                    elif event.key == pygame.K_v:
                        self.show_ai_path = not self.show_ai_path
                        if self.show_ai_path:
                            # Compute path immediately when toggled on
                            self.compute_ai_path()
                            # Start path animation
                            self.path_animation_active = True
                            self.path_animation_index = 0
                            self.path_animation_timer = 0.0
                            self.path_animation_complete = False
                        else:
                            # Reset animation state when toggled off
                            self.path_animation_active = False
                            self.path_animation_index = 0
                            self.path_animation_complete = False
                    elif event.key == pygame.K_d:
                        self.show_debug_view = not self.show_debug_view
                    elif event.key == pygame.K_p:
                        # Toggle background music pause/unpause (mute/unmute)
                        try:
                            if pygame.mixer.get_init():
                                if pygame.mixer.music.get_busy():
                                    pygame.mixer.music.pause()
                                else:
                                    pygame.mixer.music.unpause()
                        except Exception:
                            pass
                    elif event.key == pygame.K_h:
                        # Hint system (not available in AI Duel)
                        if self.mode != GameMode.AI_DUEL:
                            self.hint_active = not self.hint_active
                            if self.hint_active:
                                # Calculate next best move using current algorithm
                                player_xy = (self.player_pos[1], self.player_pos[0])
                                goal_xy = (self.goal[1], self.goal[0])
                                if self.algorithm == Algorithm.DIJKSTRA:
                                    result = self.dijkstra(player_xy, goal_xy)
                                elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
                                    result = self.a_star(player_xy, goal_xy, "manhattan")
                                elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
                                    result = self.a_star(player_xy, goal_xy, "euclidean")
                                elif self.algorithm == Algorithm.BIDIRECTIONAL:
                                    result = self.bidirectional_a_star(player_xy, goal_xy)
                                else:
                                    result = self.a_star(player_xy, goal_xy, "manhattan")

                                # Store only the next cell - convert (col, row) back to (row, col) for rendering
                                if result.path and len(result.path) > 1:
                                    next_xy = result.path[1]
                                    self.hint_position = (next_xy[1], next_xy[0])  # Convert (col, row) to (row, col)
                                else:
                                    self.hint_position = None
                            else:
                                self.hint_position = None
                    elif event.key == pygame.K_a:
                        # Cycle through algorithms (not available in multigoal mode)
                        if self.mode != GameMode.MULTI_GOAL:
                            # Cycle through algorithms (excluding MULTI_GOAL)
                            algorithms = [alg for alg in Algorithm if alg != Algorithm.MULTI_GOAL]
                            current_idx = algorithms.index(self.algorithm) if self.algorithm in algorithms else 0
                            self.algorithm = algorithms[(current_idx + 1) % len(algorithms)]
                            # Reset player cost when algorithm changes
                            self.player_cost = 0
                            # Always recompute path when algorithm changes, especially in Dynamic mode
                            # This ensures the path adapts to the new algorithm and current maze state
                            if self.show_ai_path or self.mode == GameMode.AI_DUEL or self.mode == GameMode.DYNAMIC:
                                self.compute_ai_path()
                            # Recalculate hint if active
                            if self.hint_active and self.mode != GameMode.AI_DUEL:
                                player_xy = (self.player_pos[1], self.player_pos[0])
                                goal_xy = (self.goal[1], self.goal[0])
                                if self.algorithm == Algorithm.DIJKSTRA:
                                    result = self.dijkstra(player_xy, goal_xy)
                                elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
                                    result = self.a_star(player_xy, goal_xy, "manhattan")
                                elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
                                    result = self.a_star(player_xy, goal_xy, "euclidean")
                                elif self.algorithm == Algorithm.BIDIRECTIONAL:
                                    result = self.bidirectional_a_star(player_xy, goal_xy)
                                else:
                                    result = self.a_star(player_xy, goal_xy, "manhattan")
                                if result.path and len(result.path) > 1:
                                    self.hint_position = result.path[1]
                                else:
                                    self.hint_position = None
                    elif event.key == pygame.K_r:
                        # Start restart process with loading screen, then return to home screen
                        self.restarting = True
                        self.restart_start_time = time.time()
                        self.return_to_menu = True
                        global skip_main_menu
                        skip_main_menu = True
                    elif event.key == pygame.K_f:
                        # Toggle fog of war (only available in AI Duel mode)
                        if self.mode == GameMode.AI_DUEL:
                            self.fog_of_war = not self.fog_of_war
                    elif event.key == pygame.K_e:
                        # Toggle energy system (explore and multigoal modes)
                        if self.mode == GameMode.EXPLORE or self.mode == GameMode.MULTI_GOAL:
                            self.energy_system = not self.energy_system
                            if self.energy_system:
                                self.player_energy = self.max_energy
                    elif event.key == pygame.K_c:
                        # Toggle algorithm comparison (only available in AI Duel mode)
                        if self.mode == GameMode.AI_DUEL:
                            self.algorithm_comparison = not self.algorithm_comparison
                            if self.algorithm_comparison:
                                self.compute_all_algorithms_comparison()
            
            # Update systems (only when not paused)
            if not self.paused:
                self.update_rewards()

                # Auto-refresh hint each frame when active (except AI Duel)
                if self.hint_active and self.mode != GameMode.AI_DUEL and not self.game_over:
                    player_xy = (self.player_pos[1], self.player_pos[0])
                    goal_xy = (self.goal[1], self.goal[0])
                    if self.algorithm == Algorithm.DIJKSTRA:
                        hint_result = self.dijkstra(player_xy, goal_xy)
                    elif self.algorithm == Algorithm.ASTAR_MANHATTAN:
                        hint_result = self.a_star(player_xy, goal_xy, "manhattan")
                    elif self.algorithm == Algorithm.ASTAR_EUCLIDEAN:
                        hint_result = self.a_star(player_xy, goal_xy, "euclidean")
                    elif self.algorithm == Algorithm.BIDIRECTIONAL:
                        hint_result = self.bidirectional_a_star(player_xy, goal_xy)
                    else:
                        hint_result = self.a_star(player_xy, goal_xy, "manhattan")

                    # Convert (col, row) back to (row, col) for rendering
                    if hint_result.path and len(hint_result.path) > 1:
                        next_xy = hint_result.path[1]
                        self.hint_position = (next_xy[1], next_xy[0])  # Convert (col, row) to (row, col)
                    else:
                        self.hint_position = None
                
                # Energy drain (only for non-explore and non-multigoal modes)
                # In explore and multigoal modes, energy only decreases when player moves (based on terrain cost)
                if self.energy_system and not self.game_over and self.mode != GameMode.EXPLORE and self.mode != GameMode.MULTI_GOAL:
                    self.player_energy = max(0, self.player_energy - self.energy_drain_rate * dt * 60)
                    if self.player_energy <= 0:
                        self.game_over = True
                        self.winner = "AI"
                        self.game_over_reason = "Out of energy"
                
                # Dynamic obstacles (disabled in Dynamic mode - use wall changes instead)
                # Note: Dynamic mode uses update_dynamic_walls() instead of add_dynamic_obstacle()
                # to ensure paths are never completely blocked
                if self.mode == GameMode.DYNAMIC:
                    # Skip obstacle placement - walls will change dynamically instead
                    pass
                
                # Dynamic wall changes (for dynamic mode)
                # Walls change to make journey longer, but always maintain at least 1-2 paths
                if self.mode == GameMode.DYNAMIC:
                    self.wall_change_timer += 1
                    if self.wall_change_timer >= self.wall_change_interval:
                        self.update_dynamic_walls()
                        self.wall_change_timer = 0
                        # Note: update_dynamic_walls() ensures paths always exist, so no blocking check needed
                
                # AI movement (in duel mode) - faster movement
                # Only move if countdown is not active
                if self.mode == GameMode.AI_DUEL and not self.game_over and not self.countdown_active:
                    ai_move_timer += 1
                    if ai_move_timer >= 15:  # Faster: every 15 frames instead of 30
                        self.move_ai()
                        ai_move_timer = 0
                
                # Check if player is stuck (not in dynamic mode - dynamic mode uses update_dynamic_walls which ensures paths exist)
                self.stuck_check_timer += 1
                check_interval = 60
                if self.stuck_check_timer >= check_interval:
                    # Don't check for blocking in dynamic mode - update_dynamic_walls ensures at least 2 paths always exist
                    if self.mode != GameMode.DYNAMIC and self.check_player_stuck():
                        # In other modes, check if stuck
                        self.game_over = True
                        self.winner = "AI"
                        self.game_over_reason = "Player is stuck"
                    self.stuck_check_timer = 0
            
            # Handle restart with loading screen
            if self.restarting:
                # Show loading screen for at least 1 second
                if self.restart_start_time is not None:
                    elapsed = time.time() - self.restart_start_time
                    if elapsed >= 1.0:  # 1 second delay
                        # Exit to home screen by ending the run loop
                        running = False
                        # Skip drawing for this frame; loop will exit
                        continue
                # Draw loading screen (will be drawn on top of everything)
                # Skip game updates while loading, but still update animations
                if getattr(self, 'background', None):
                    try:
                        self.screen.blit(self.background, (0, 0))
                    except Exception:
                        self.screen.fill(DARK_BG)
                else:
                    self.screen.fill(DARK_BG)
                self.draw_loading_screen()
                self._present_frame()
                continue  # Skip rest of loop while loading
            
            # Draw everything (background or fallback fill)
            if getattr(self, 'background', None):
                try:
                    self.screen.blit(self.background, (0, 0))
                except Exception:
                    self.screen.fill(DARK_BG)
            else:
                self.screen.fill(DARK_BG)
            self.draw_grid()
            self.draw_info_panel()
            
            # Draw countdown overlay on top of everything (for AI Duel mode)
            if self.mode == GameMode.AI_DUEL:
                self.draw_countdown()
            
            # Draw level announcement and countdown for Level Mode
            if self.mode == GameMode.LEVEL:
                self.draw_level_announcement()
                self.draw_level_countdown()
            
            # Draw loading screen on top of everything if restarting
            self.draw_loading_screen()
            
            # Draw pause overlay on top of everything if paused
            self.draw_pause_overlay()
            
            self._present_frame()
        
        # If returning to the menu, keep the display active; otherwise quit pygame
        if not getattr(self, 'return_to_menu', False):
            pygame.quit()

if __name__ == "__main__":
    # Initialize screen first for menu
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
    current_window_size = screen.get_size()
    current_fullscreen = False
    menu = homescreen.HomeScreen(screen)
    try:
        play_loading_transition(screen, 1.0)
    except Exception:
        pass

    # Main loop: show menu, run game, allow returning to menu
    while True:
        selected_mode = None
        while selected_mode is None:
            if skip_main_menu:
                skip_main_menu = False
            else:
                menu.main_menu(screen)
            result = menu.mode_menu(screen)
            if result == "back":
                continue
            else:
                selected_mode = result

        if selected_mode is None:
            break

        try:
            play_loading_transition(screen, 0.9)
        except Exception:
            pass

        duel_variant = "normal"
        if isinstance(selected_mode, str) and selected_mode.startswith("ai_duel"):
            if selected_mode.endswith("_blind"):
                duel_variant = "blind"
            selected_mode = "ai_duel"

        game = MazeRunner(selected_mode, duel_variant)
        game.run()

        # If the game requested a return to menu, loop back; otherwise exit
        if getattr(game, 'return_to_menu', False):
            continue
        else:
            break
