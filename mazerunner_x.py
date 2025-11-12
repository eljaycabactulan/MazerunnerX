import pygame
import heapq
import random
from collections import deque
from enum import Enum

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
GRID_SIZE = 20
CELL_SIZE = 35
INFO_PANEL_WIDTH = 380

# Modern Color Palette
DARK_BG = (18, 18, 29)
LIGHT_BG = (30, 33, 48)
CARD_BG = (44, 47, 68)
ACCENT = (86, 98, 246)
ACCENT_LIGHT = (118, 128, 255)
SUCCESS = (76, 209, 155)
WARNING = (255, 159, 67)
DANGER = (255, 107, 129)
TEXT_WHITE = (237, 237, 245)
TEXT_GRAY = (158, 161, 184)

# Modern terrain colors with gradients
TERRAIN_COLORS = {
    "GRASS": [(56, 173, 89), (46, 194, 126), (39, 174, 96)],
    "WATER": [(41, 128, 185), (52, 152, 219), (72, 172, 239)],
    "MUD": [(141, 94, 60), (160, 116, 78), (179, 138, 96)],
    "LAVA": [(214, 69, 65), (229, 83, 79), (242, 121, 107)],
    "START": [(253, 203, 110), (255, 220, 150), (255, 235, 180)],
    "GOAL": [(255, 138, 101), (255, 158, 121), (255, 178, 141)],
    "CHECKPOINT": [(155, 89, 182), (175, 109, 202), (195, 129, 222)],
    "PATH": [(86, 98, 246), (118, 128, 255), (150, 158, 255)]
}

class TerrainType(Enum):
    GRASS = 1
    WATER = 3
    MUD = 5
    LAVA = float('inf')
    START = 0
    GOAL = 0
    CHECKPOINT = 0

class MazeRunner:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("MazeRunner X - Intelligent Pathfinding")
        self.clock = pygame.time.Clock()
        
        # Load modern fonts
        try:
            self.title_font = pygame.font.Font("assets/fonts/arial.ttf", 32)
            self.heading_font = pygame.font.Font("assets/fonts/arial.ttf", 24)
            self.body_font = pygame.font.Font("assets/fonts/arial.ttf", 18)
            self.small_font = pygame.font.Font("assets/fonts/arial.ttf", 14)
        except:
            # Fallback to default fonts
            self.title_font = pygame.font.Font(None, 32)
            self.heading_font = pygame.font.Font(None, 24)
            self.body_font = pygame.font.Font(None, 18)
            self.small_font = pygame.font.Font(None, 14)
        
        # Game state
        self.grid = [[TerrainType.GRASS for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        self.start = (1, 1)
        self.goal = (GRID_SIZE - 2, GRID_SIZE - 2)
        self.player_pos = list(self.start)
        self.ai_pos = list(self.start)
        self.checkpoints = []
        self.visited_checkpoints = set()
        
        # Path tracking
        self.player_path = [tuple(self.player_pos)]
        self.player_cost = 0
        self.ai_path = []
        self.ai_cost = 0
        
        # AI visualization
        self.explored_nodes = set()
        self.frontier_nodes = set()
        self.current_ai_path = []
        
        # Algorithm selection
        self.algorithm = "astar_manhattan"  # dijkstra, astar_manhattan, astar_euclidean, bidirectional, multi_goal
        self.nodes_explored = 0
        self.algorithm_time = 0
        
        # Game mode
        self.mode = "explore"  # explore, dynamic, ai_duel
        self.ai_computing = False
        self.show_ai_path = False
        self.game_over = False
        self.winner = None
        
        # Animation state
        self.animation_progress = 0
        self.animation_direction = 1
        
        # Dynamic obstacles
        self.obstacle_timer = 0
        self.obstacle_interval = 180  # frames
        
        self.init_maze()
        
    def init_maze(self):
        """Initialize maze with random terrain"""
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if (i, j) == self.start or (i, j) == self.goal:
                    continue
                    
                rand = random.random()
                if rand < 0.6:
                    self.grid[i][j] = TerrainType.GRASS
                elif rand < 0.75:
                    self.grid[i][j] = TerrainType.WATER
                elif rand < 0.85:
                    self.grid[i][j] = TerrainType.MUD
                elif rand < 0.90:
                    self.grid[i][j] = TerrainType.LAVA
                    
        # Add some checkpoints
        for _ in range(3):
            x, y = random.randint(3, GRID_SIZE-4), random.randint(3, GRID_SIZE-4)
            if self.grid[x][y] != TerrainType.LAVA:
                self.checkpoints.append((x, y))
                
    def get_neighbors(self, pos):
        """Get valid neighbors for a position"""
        x, y = pos
        neighbors = []
        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                if self.grid[nx][ny] != TerrainType.LAVA:
                    neighbors.append((nx, ny))
        return neighbors
    
    def heuristic_manhattan(self, pos, goal):
        """Manhattan distance heuristic (for grid-based movement)"""
        return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])
    
    def heuristic_euclidean(self, pos, goal):
        """Euclidean distance heuristic (straight-line distance)"""
        return ((pos[0] - goal[0])**2 + (pos[1] - goal[1])**2)**0.5
    
    def dijkstra(self, start, goal):
        """Dijkstra's Algorithm - Guaranteed optimal path (no heuristic)"""
        frontier = [(0, start)]
        came_from = {start: None}
        cost_so_far = {start: 0}
        
        self.explored_nodes.clear()
        self.frontier_nodes.clear()
        nodes_explored = 0
        
        while frontier:
            current_cost, current = heapq.heappop(frontier)
            
            if current == goal:
                # Reconstruct path
                path = []
                total_cost = cost_so_far[current]
                while current is not None:
                    path.append(current)
                    current = came_from[current]
                return path[::-1], total_cost, nodes_explored
            
            self.explored_nodes.add(current)
            nodes_explored += 1
            
            for next_pos in self.get_neighbors(current):
                terrain_cost = self.grid[next_pos[0]][next_pos[1]].value
                new_cost = cost_so_far[current] + terrain_cost
                
                if next_pos not in cost_so_far or new_cost < cost_so_far[next_pos]:
                    cost_so_far[next_pos] = new_cost
                    heapq.heappush(frontier, (new_cost, next_pos))
                    came_from[next_pos] = current
                    self.frontier_nodes.add(next_pos)
        
        return [], 0, nodes_explored
    
    def a_star(self, start, goal, heuristic_type="manhattan"):
        """A* pathfinding algorithm with selectable heuristic"""
        heuristic = self.heuristic_manhattan if heuristic_type == "manhattan" else self.heuristic_euclidean
        
        frontier = [(0, start)]
        came_from = {start: None}
        cost_so_far = {start: 0}
        
        self.explored_nodes.clear()
        self.frontier_nodes.clear()
        nodes_explored = 0
        
        while frontier:
            current_cost, current = heapq.heappop(frontier)
            
            if current == goal:
                # Reconstruct path
                path = []
                total_cost = cost_so_far[current]
                while current is not None:
                    path.append(current)
                    current = came_from[current]
                return path[::-1], total_cost, nodes_explored
            
            self.explored_nodes.add(current)
            nodes_explored += 1
            
            for next_pos in self.get_neighbors(current):
                terrain_cost = self.grid[next_pos[0]][next_pos[1]].value
                new_cost = cost_so_far[current] + terrain_cost
                
                if next_pos not in cost_so_far or new_cost < cost_so_far[next_pos]:
                    cost_so_far[next_pos] = new_cost
                    priority = new_cost + heuristic(next_pos, goal)
                    heapq.heappush(frontier, (priority, next_pos))
                    came_from[next_pos] = current
                    self.frontier_nodes.add(next_pos)
        
        return [], 0, nodes_explored
    
    def bidirectional_a_star(self, start, goal):
        """Bidirectional A* - Search from both start and goal simultaneously"""
        # Forward search (start -> goal)
        frontier_fwd = [(0, start)]
        came_from_fwd = {start: None}
        cost_so_far_fwd = {start: 0}
        
        # Backward search (goal -> start)
        frontier_bwd = [(0, goal)]
        came_from_bwd = {goal: None}
        cost_so_far_bwd = {goal: 0}
        
        self.explored_nodes.clear()
        self.frontier_nodes.clear()
        explored_fwd = set()
        explored_bwd = set()
        nodes_explored = 0
        
        best_path_cost = float('inf')
        meeting_point = None
        
        while frontier_fwd and frontier_bwd:
            # Forward step
            if frontier_fwd:
                _, current_fwd = heapq.heappop(frontier_fwd)
                explored_fwd.add(current_fwd)
                self.explored_nodes.add(current_fwd)
                nodes_explored += 1
                
                # Check if paths meet
                if current_fwd in explored_bwd:
                    total_cost = cost_so_far_fwd[current_fwd] + cost_so_far_bwd[current_fwd]
                    if total_cost < best_path_cost:
                        best_path_cost = total_cost
                        meeting_point = current_fwd
                
                for next_pos in self.get_neighbors(current_fwd):
                    terrain_cost = self.grid[next_pos[0]][next_pos[1]].value
                    new_cost = cost_so_far_fwd[current_fwd] + terrain_cost
                    
                    if next_pos not in cost_so_far_fwd or new_cost < cost_so_far_fwd[next_pos]:
                        cost_so_far_fwd[next_pos] = new_cost
                        priority = new_cost + self.heuristic_manhattan(next_pos, goal)
                        heapq.heappush(frontier_fwd, (priority, next_pos))
                        came_from_fwd[next_pos] = current_fwd
                        self.frontier_nodes.add(next_pos)
            
            # Backward step
            if frontier_bwd:
                _, current_bwd = heapq.heappop(frontier_bwd)
                explored_bwd.add(current_bwd)
                self.explored_nodes.add(current_bwd)
                nodes_explored += 1
                
                # Check if paths meet
                if current_bwd in explored_fwd:
                    total_cost = cost_so_far_fwd[current_bwd] + cost_so_far_bwd[current_bwd]
                    if total_cost < best_path_cost:
                        best_path_cost = total_cost
                        meeting_point = current_bwd
                
                for next_pos in self.get_neighbors(current_bwd):
                    terrain_cost = self.grid[next_pos[0]][next_pos[1]].value
                    new_cost = cost_so_far_bwd[current_bwd] + terrain_cost
                    
                    if next_pos not in cost_so_far_bwd or new_cost < cost_so_far_bwd[next_pos]:
                        cost_so_far_bwd[next_pos] = new_cost
                        priority = new_cost + self.heuristic_manhattan(next_pos, start)
                        heapq.heappush(frontier_bwd, (priority, next_pos))
                        came_from_bwd[next_pos] = current_bwd
                        self.frontier_nodes.add(next_pos)
            
            # If we found a meeting point, reconstruct path
            if meeting_point:
                # Build forward path
                path_fwd = []
                current = meeting_point
                while current is not None:
                    path_fwd.append(current)
                    current = came_from_fwd.get(current)
                path_fwd = path_fwd[::-1]
                
                # Build backward path
                path_bwd = []
                current = came_from_bwd.get(meeting_point)
                while current is not None:
                    path_bwd.append(current)
                    current = came_from_bwd.get(current)
                
                full_path = path_fwd + path_bwd
                return full_path, best_path_cost, nodes_explored
        
        return [], 0, nodes_explored
    
    def multi_goal_search(self, start, goals):
        """Multi-Objective Search - Find optimal path visiting multiple goals"""
        if not goals:
            return [], 0, 0
        
        # Use dynamic programming approach - visit goals in optimal order
        # For simplicity, we'll use nearest neighbor heuristic
        current = start
        total_path = [current]
        total_cost = 0
        total_nodes = 0
        remaining_goals = set(goals)
        
        self.explored_nodes.clear()
        
        while remaining_goals:
            # Find nearest unvisited goal
            best_goal = None
            best_dist = float('inf')
            
            for goal in remaining_goals:
                dist = self.heuristic_manhattan(current, goal)
                if dist < best_dist:
                    best_dist = dist
                    best_goal = goal
            
            # Path to this goal
            path, cost, nodes = self.a_star(current, best_goal)
            
            if not path:
                return [], 0, total_nodes  # No path to goal
            
            # Add to total (skip first element to avoid duplicates)
            total_path.extend(path[1:])
            total_cost += cost
            total_nodes += nodes
            
            current = best_goal
            remaining_goals.remove(best_goal)
        
        return total_path, total_cost, total_nodes
    
    def compute_ai_path(self):
        """Compute AI path using selected algorithm"""
        import time
        start_time = time.time()
        
        if self.algorithm == "dijkstra":
            self.ai_path, self.ai_cost, self.nodes_explored = self.dijkstra(tuple(self.ai_pos), self.goal)
        elif self.algorithm == "astar_manhattan":
            self.ai_path, self.ai_cost, self.nodes_explored = self.a_star(tuple(self.ai_pos), self.goal, "manhattan")
        elif self.algorithm == "astar_euclidean":
            self.ai_path, self.ai_cost, self.nodes_explored = self.a_star(tuple(self.ai_pos), self.goal, "euclidean")
        elif self.algorithm == "bidirectional":
            self.ai_path, self.ai_cost, self.nodes_explored = self.bidirectional_a_star(tuple(self.ai_pos), self.goal)
        elif self.algorithm == "multi_goal":
            # Visit all checkpoints then goal
            goals_list = list(self.checkpoints) + [self.goal]
            self.ai_path, self.ai_cost, self.nodes_explored = self.multi_goal_search(tuple(self.ai_pos), goals_list)
        
        self.algorithm_time = (time.time() - start_time) * 1000  # Convert to milliseconds
        self.current_ai_path = self.ai_path.copy()
        
    def move_player(self, dx, dy):
        """Move player if valid"""
        if self.game_over:
            return
            
        new_x = self.player_pos[0] + dx
        new_y = self.player_pos[1] + dy
        
        if 0 <= new_x < GRID_SIZE and 0 <= new_y < GRID_SIZE:
            if self.grid[new_x][new_y] != TerrainType.LAVA:
                # Calculate movement cost
                terrain_cost = self.grid[new_x][new_y].value
                self.player_cost += terrain_cost
                
                self.player_pos = [new_x, new_y]
                self.player_path.append(tuple(self.player_pos))
                
                # Check for checkpoint
                if tuple(self.player_pos) in self.checkpoints:
                    self.visited_checkpoints.add(tuple(self.player_pos))
                
                # Check for goal
                if tuple(self.player_pos) == self.goal:
                    self.game_over = True
                    self.winner = "Player"
                    
    def move_ai(self):
        """Move AI one step along computed path"""
        if self.game_over or not self.current_ai_path or len(self.current_ai_path) <= 1:
            return
            
        # Move to next position in path
        next_pos = self.current_ai_path[1]
        terrain_cost = self.grid[next_pos[0]][next_pos[1]].value
        self.ai_cost += terrain_cost
        
        self.ai_pos = list(next_pos)
        self.current_ai_path.pop(0)
        
        # Check if AI reached goal
        if tuple(self.ai_pos) == self.goal:
            self.game_over = True
            self.winner = "AI"
    
    def add_dynamic_obstacle(self):
        """Add random obstacle (dynamic mode)"""
        for _ in range(2):
            x, y = random.randint(2, GRID_SIZE-3), random.randint(2, GRID_SIZE-3)
            if (x, y) != self.start and (x, y) != self.goal and (x, y) not in self.checkpoints:
                if self.grid[x][y] == TerrainType.GRASS:
                    self.grid[x][y] = TerrainType.LAVA
                    # Recompute AI path if in AI duel mode
                    if self.mode == "ai_duel":
                        self.compute_ai_path()
    
    def draw_rounded_rect(self, surface, rect, color, corner_radius):
        """Draw a rounded rectangle"""
        if corner_radius < 0:
            raise ValueError(f"Corner radius {corner_radius} must be >= 0")

        # Need to use rect
        rect = pygame.Rect(rect)
        
        # Special case: radius is 0, draw normal rectangle
        if corner_radius == 0:
            pygame.draw.rect(surface, color, rect)
            return

        # Need to draw separate circles and rectangles
        pygame.draw.rect(surface, color, 
                        (rect.x+corner_radius, rect.y, 
                         rect.width-2*corner_radius, rect.height))
        pygame.draw.rect(surface, color, 
                        (rect.x, rect.y+corner_radius, 
                         rect.width, rect.height-2*corner_radius))

        # Draw circles at corners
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
    
    def draw_grid(self):
        """Draw the maze grid with modern styling"""
        grid_width = GRID_SIZE * CELL_SIZE
        grid_height = GRID_SIZE * CELL_SIZE
        
        # Draw grid background with rounded corners
        self.draw_rounded_rect(self.screen, (10, 10, grid_width, grid_height), CARD_BG, 12)
        
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                x = j * CELL_SIZE + 10
                y = i * CELL_SIZE + 10
                
                # Get terrain type and corresponding color gradient
                terrain = self.grid[i][j]
                if terrain == TerrainType.GRASS:
                    colors = TERRAIN_COLORS["GRASS"]
                elif terrain == TerrainType.WATER:
                    colors = TERRAIN_COLORS["WATER"]
                elif terrain == TerrainType.MUD:
                    colors = TERRAIN_COLORS["MUD"]
                elif terrain == TerrainType.LAVA:
                    colors = TERRAIN_COLORS["LAVA"]
                else:
                    colors = TERRAIN_COLORS["GRASS"]
                
                # Use middle color for base
                base_color = colors[1]
                
                # Draw cell with subtle gradient effect
                pygame.draw.rect(self.screen, base_color, (x, y, CELL_SIZE, CELL_SIZE))
                
                # Add subtle inner highlight for 3D effect
                highlight = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                highlight.fill((255, 255, 255, 30))
                self.screen.blit(highlight, (x, y))
                
                # Draw explored nodes (AI visualization)
                if (i, j) in self.explored_nodes:
                    overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    overlay.fill((255, 255, 255, 80))
                    self.screen.blit(overlay, (x, y))
                
                # Draw frontier nodes
                if (i, j) in self.frontier_nodes:
                    overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                    overlay.fill((200, 200, 255, 120))
                    self.screen.blit(overlay, (x, y))
                
                # Draw AI path with animated effect
                if self.show_ai_path and (i, j) in self.ai_path:
                    idx = self.ai_path.index((i, j))
                    alpha = 150 + int(105 * (1 + pygame.math.Vector2(pygame.math.Vector2(pygame.time.get_ticks() / 500 + idx * 0.2)).length() % 1))
                    
                    path_circle = pygame.Surface((CELL_SIZE-10, CELL_SIZE-10), pygame.SRCALPHA)
                    pygame.draw.circle(path_circle, (*ACCENT, alpha), 
                                     (path_circle.get_width()//2, path_circle.get_height()//2), 
                                     path_circle.get_width()//2)
                    self.screen.blit(path_circle, (x+5, y+5))
                
                # Draw cell border
                pygame.draw.rect(self.screen, LIGHT_BG, (x, y, CELL_SIZE, CELL_SIZE), 1)
        
        # Draw checkpoints with pulsing animation
        for cp in self.checkpoints:
            x, y = cp[1] * CELL_SIZE + 10, cp[0] * CELL_SIZE + 10
            pulse = 0.8 + 0.2 * (1 + pygame.math.Vector2(pygame.math.Vector2(pygame.time.get_ticks() / 500)).length() % 1)
            size = int(CELL_SIZE * 0.6 * pulse)
            
            checkpoint_surf = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.circle(checkpoint_surf, TERRAIN_COLORS["CHECKPOINT"][1], 
                             (size//2, size//2), size//2)
            
            # Add inner highlight
            pygame.draw.circle(checkpoint_surf, (255, 255, 255, 100), 
                             (size//3, size//3), size//4)
            
            self.screen.blit(checkpoint_surf, (x + (CELL_SIZE - size)//2, y + (CELL_SIZE - size)//2))
            
            if cp in self.visited_checkpoints:
                # Draw checkmark
                check_surf = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                pygame.draw.line(check_surf, SUCCESS, 
                               (CELL_SIZE*0.3, CELL_SIZE*0.5), 
                               (CELL_SIZE*0.45, CELL_SIZE*0.7), 3)
                pygame.draw.line(check_surf, SUCCESS, 
                               (CELL_SIZE*0.45, CELL_SIZE*0.7), 
                               (CELL_SIZE*0.7, CELL_SIZE*0.3), 3)
                self.screen.blit(check_surf, (x, y))
        
        # Draw start and goal with modern styling
        start_x, start_y = self.start[1] * CELL_SIZE + 10, self.start[0] * CELL_SIZE + 10
        goal_x, goal_y = self.goal[1] * CELL_SIZE + 10, self.goal[0] * CELL_SIZE + 10
        
        # Start position
        start_surf = pygame.Surface((CELL_SIZE-4, CELL_SIZE-4), pygame.SRCALPHA)
        pygame.draw.rect(start_surf, TERRAIN_COLORS["START"][1], (0, 0, CELL_SIZE-4, CELL_SIZE-4), border_radius=8)
        pygame.draw.rect(start_surf, (255, 255, 255, 100), (0, 0, CELL_SIZE-4, CELL_SIZE-4), width=2, border_radius=8)
        self.screen.blit(start_surf, (start_x+2, start_y+2))
        
        # Goal position
        goal_surf = pygame.Surface((CELL_SIZE-4, CELL_SIZE-4), pygame.SRCALPHA)
        pygame.draw.rect(goal_surf, TERRAIN_COLORS["GOAL"][1], (0, 0, CELL_SIZE-4, CELL_SIZE-4), border_radius=8)
        pygame.draw.rect(goal_surf, (255, 255, 255, 100), (0, 0, CELL_SIZE-4, CELL_SIZE-4), width=2, border_radius=8)
        self.screen.blit(goal_surf, (goal_x+2, goal_y+2))
        
        # Draw player with modern styling
        player_x = self.player_pos[1] * CELL_SIZE + 10 + CELL_SIZE // 2
        player_y = self.player_pos[0] * CELL_SIZE + 10 + CELL_SIZE // 2
        
        # Player with gradient and shadow
        player_shadow = pygame.Surface((CELL_SIZE-10, CELL_SIZE-10), pygame.SRCALPHA)
        pygame.draw.circle(player_shadow, (0, 0, 0, 100), 
                         (player_shadow.get_width()//2, player_shadow.get_height()//2+2), 
                         player_shadow.get_width()//2)
        self.screen.blit(player_shadow, (player_x - player_shadow.get_width()//2, player_y - player_shadow.get_height()//2 + 2))
        
        pygame.draw.circle(self.screen, TEXT_WHITE, (player_x, player_y), (CELL_SIZE-10)//2)
        pygame.draw.circle(self.screen, ACCENT, (player_x, player_y), (CELL_SIZE-10)//2, 3)
        
        # Draw AI (in duel mode)
        if self.mode == "ai_duel":
            ai_x = self.ai_pos[1] * CELL_SIZE + 10 + CELL_SIZE // 2
            ai_y = self.ai_pos[0] * CELL_SIZE + 10 + CELL_SIZE // 2
            
            # AI with gradient and shadow
            ai_shadow = pygame.Surface((CELL_SIZE-10, CELL_SIZE-10), pygame.SRCALPHA)
            pygame.draw.circle(ai_shadow, (0, 0, 0, 100), 
                             (ai_shadow.get_width()//2, ai_shadow.get_height()//2+2), 
                             ai_shadow.get_width()//2)
            self.screen.blit(ai_shadow, (ai_x - ai_shadow.get_width()//2, ai_y - ai_shadow.get_height()//2 + 2))
            
            pygame.draw.circle(self.screen, DANGER, (ai_x, ai_y), (CELL_SIZE-10)//2)
            pygame.draw.circle(self.screen, TEXT_WHITE, (ai_x, ai_y), (CELL_SIZE-10)//2, 3)
    
    def draw_info_panel(self):
        """Draw modern information panel"""
        panel_x = GRID_SIZE * CELL_SIZE + 30
        y_offset = 20
        
        # Panel background with rounded corners
        self.draw_rounded_rect(self.screen, (panel_x-10, 10, INFO_PANEL_WIDTH, WINDOW_HEIGHT-20), CARD_BG, 12)
        
        # Title with accent underline
        title = self.title_font.render("MazeRunner X", True, TEXT_WHITE)
        self.screen.blit(title, (panel_x, y_offset))
        
        # Underline
        pygame.draw.rect(self.screen, ACCENT, (panel_x, y_offset+35, 200, 3), border_radius=2)
        y_offset += 60
        
        # Mode card
        mode_card_height = 70
        self.draw_rounded_rect(self.screen, (panel_x, y_offset, INFO_PANEL_WIDTH-20, mode_card_height), LIGHT_BG, 8)
        
        mode_text = self.body_font.render("GAME MODE", True, TEXT_GRAY)
        self.screen.blit(mode_text, (panel_x+15, y_offset+10))
        
        mode_value = self.heading_font.render(self.mode.upper(), True, TEXT_WHITE)
        self.screen.blit(mode_value, (panel_x+15, y_offset+35))
        
        y_offset += mode_card_height + 15
        
        # Algorithm card
        algo_card_height = 70
        self.draw_rounded_rect(self.screen, (panel_x, y_offset, INFO_PANEL_WIDTH-20, algo_card_height), LIGHT_BG, 8)
        
        algo_text = self.body_font.render("ALGORITHM", True, TEXT_GRAY)
        self.screen.blit(algo_text, (panel_x+15, y_offset+10))
        
        algo_names = {
            "dijkstra": "Dijkstra",
            "astar_manhattan": "A* (Manhattan)",
            "astar_euclidean": "A* (Euclidean)",
            "bidirectional": "Bidirectional A*",
            "multi_goal": "Multi-Goal"
        }
        algo_value = self.heading_font.render(algo_names[self.algorithm], True, TEXT_WHITE)
        self.screen.blit(algo_value, (panel_x+15, y_offset+35))
        
        y_offset += algo_card_height + 15
        
        # Player stats card
        player_card_height = 120
        self.draw_rounded_rect(self.screen, (panel_x, y_offset, INFO_PANEL_WIDTH-20, player_card_height), LIGHT_BG, 8)
        
        player_title = self.body_font.render("PLAYER STATS", True, TEXT_GRAY)
        self.screen.blit(player_title, (panel_x+15, y_offset+10))
        
        stats = [
            f"Cost: {self.player_cost}",
            f"Position: {self.player_pos}",
            f"Checkpoints: {len(self.visited_checkpoints)}/{len(self.checkpoints)}",
        ]
        
        for i, stat in enumerate(stats):
            surf = self.small_font.render(stat, True, TEXT_WHITE)
            self.screen.blit(surf, (panel_x+15, y_offset+40 + i*25))
        
        y_offset += player_card_height + 15
        
        # AI stats card (if in duel mode)
        if self.mode == "ai_duel" or self.show_ai_path:
            ai_card_height = 140
            self.draw_rounded_rect(self.screen, (panel_x, y_offset, INFO_PANEL_WIDTH-20, ai_card_height), LIGHT_BG, 8)
            
            ai_title = self.body_font.render("AI STATS", True, TEXT_GRAY)
            self.screen.blit(ai_title, (panel_x+15, y_offset+10))
            
            ai_stats = [
                f"Path Cost: {self.ai_cost}",
                f"Nodes Explored: {self.nodes_explored}",
                f"Computation: {self.algorithm_time:.2f}ms",
                f"Path Length: {len(self.ai_path)}",
            ]
            
            for i, stat in enumerate(ai_stats):
                surf = self.small_font.render(stat, True, TEXT_WHITE)
                self.screen.blit(surf, (panel_x+15, y_offset+40 + i*25))
            
            if self.mode == "ai_duel":
                ai_pos_text = f"Position: {self.ai_pos}"
                surf = self.small_font.render(ai_pos_text, True, TEXT_WHITE)
                self.screen.blit(surf, (panel_x+15, y_offset+140))
            
            y_offset += ai_card_height + 15
        
        # Controls card
        controls_card_height = 220
        self.draw_rounded_rect(self.screen, (panel_x, y_offset, INFO_PANEL_WIDTH-20, controls_card_height), LIGHT_BG, 8)
        
        controls_title = self.body_font.render("CONTROLS", True, TEXT_GRAY)
        self.screen.blit(controls_title, (panel_x+15, y_offset+10))
        
        controls = [
            "Arrow Keys - Move Player",
            "SPACE - Compute AI Path",
            "V - Toggle Path View",
            "A - Change Algorithm",
            "M - Change Game Mode",
            "R - Reset Game",
            "H - Show Hint"
        ]
        
        for i, control in enumerate(controls):
            surf = self.small_font.render(control, True, TEXT_WHITE)
            self.screen.blit(surf, (panel_x+15, y_offset+40 + i*25))
        
        y_offset += controls_card_height + 15
        
        # Legend card
        legend_card_height = 180
        self.draw_rounded_rect(self.screen, (panel_x, y_offset, INFO_PANEL_WIDTH-20, legend_card_height), LIGHT_BG, 8)
        
        legend_title = self.body_font.render("TERRAIN COSTS", True, TEXT_GRAY)
        self.screen.blit(legend_title, (panel_x+15, y_offset+10))
        
        legend = [
            ("Grass = 1", TERRAIN_COLORS["GRASS"][1]),
            ("Water = 3", TERRAIN_COLORS["WATER"][1]),
            ("Mud = 5", TERRAIN_COLORS["MUD"][1]),
            ("Lava = X", TERRAIN_COLORS["LAVA"][1]),
        ]
        
        for i, (text, color) in enumerate(legend):
            surf = self.small_font.render(text, True, TEXT_WHITE)
            self.screen.blit(surf, (panel_x+15, y_offset+40 + i*30))
            pygame.draw.rect(self.screen, color, (panel_x+120, y_offset+40 + i*30, 20, 15), border_radius=3)
        
        # Game over message
        if self.game_over:
            # Semi-transparent overlay
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            
            # Winner card
            winner_card_width = 400
            winner_card_height = 200
            card_x = (WINDOW_WIDTH - winner_card_width) // 2
            card_y = (WINDOW_HEIGHT - winner_card_height) // 2
            
            self.draw_rounded_rect(self.screen, (card_x, card_y, winner_card_width, winner_card_height), CARD_BG, 16)
            
            winner_text = f"{self.winner} WINS!"
            winner_surf = self.title_font.render(winner_text, True, 
                                              SUCCESS if self.winner == "Player" else DANGER)
            self.screen.blit(winner_surf, (card_x + (winner_card_width - winner_surf.get_width()) // 2, card_y + 50))
            
            restart_text = "Press R to restart"
            restart_surf = self.body_font.render(restart_text, True, TEXT_GRAY)
            self.screen.blit(restart_surf, (card_x + (winner_card_width - restart_surf.get_width()) // 2, card_y + 120))
    
    def run(self):
        """Main game loop"""
        running = True
        ai_move_timer = 0
        
        while running:
            self.clock.tick(60)
            
            # Update animation
            self.animation_progress += 0.05 * self.animation_direction
            if self.animation_progress >= 1.0 or self.animation_progress <= 0.0:
                self.animation_direction *= -1
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        self.move_player(-1, 0)
                    elif event.key == pygame.K_DOWN:
                        self.move_player(1, 0)
                    elif event.key == pygame.K_LEFT:
                        self.move_player(0, -1)
                    elif event.key == pygame.K_RIGHT:
                        self.move_player(0, 1)
                    elif event.key == pygame.K_SPACE:
                        self.compute_ai_path()
                    elif event.key == pygame.K_v:
                        self.show_ai_path = not self.show_ai_path
                    elif event.key == pygame.K_h:
                        # Hint system - show next best move
                        path, _, _ = self.a_star(tuple(self.player_pos), self.goal)
                        if len(path) > 1:
                            self.show_ai_path = True
                            self.ai_path = path
                    elif event.key == pygame.K_m:
                        # Cycle through modes
                        modes = ["explore", "dynamic", "ai_duel"]
                        current_idx = modes.index(self.mode)
                        self.mode = modes[(current_idx + 1) % len(modes)]
                        if self.mode == "ai_duel":
                            self.compute_ai_path()
                    elif event.key == pygame.K_a:
                        # Cycle through algorithms
                        algorithms = ["dijkstra", "astar_manhattan", "astar_euclidean", "bidirectional", "multi_goal"]
                        current_idx = algorithms.index(self.algorithm)
                        self.algorithm = algorithms[(current_idx + 1) % len(algorithms)]
                        print(f"Algorithm changed to: {self.algorithm}")
                    elif event.key == pygame.K_r:
                        self.__init__()
            
            # Dynamic obstacles (in dynamic mode)
            if self.mode == "dynamic":
                self.obstacle_timer += 1
                if self.obstacle_timer >= self.obstacle_interval:
                    self.add_dynamic_obstacle()
                    self.obstacle_timer = 0
            
            # AI movement (in duel mode)
            if self.mode == "ai_duel" and not self.game_over:
                ai_move_timer += 1
                if ai_move_timer >= 30:  # AI moves every 30 frames
                    self.move_ai()
                    ai_move_timer = 0
            
            # Draw everything
            self.screen.fill(DARK_BG)
            self.draw_grid()
            self.draw_info_panel()
            pygame.display.flip()
        
        pygame.quit()

if __name__ == "__main__":
    game = MazeRunner()
    game.run()