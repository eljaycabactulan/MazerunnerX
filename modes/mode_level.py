"""
Level Mode - Side Panel Layout
Handles the side panel rendering specifically for Level mode with progressive difficulty
"""
import pygame


def draw_level_panel(game, screen, panel_x, panel_width, badge_y, badge_height):
    """
    Draw the side panel for Level mode with optimized card heights.
    
    Args:
        game: MazeRunner game instance
        screen: Pygame surface to draw on
        panel_x: X position of the panel
        panel_width: Width of the panel
        badge_y: Y position where badges end
        badge_height: Height of badge section
    """
    from mazerunner_x import WINDOW_HEIGHT, GRID_TOP_PADDING
    
    card_width = panel_width - 30
    content_top = badge_y + badge_height + 15
    # Use dynamic cell size and grid size for Level Mode
    grid_rows = len(game.grid)
    cell_size = game.level_cell_size
    content_bottom = GRID_TOP_PADDING + grid_rows * cell_size
    content_height = content_bottom - content_top
    
    # Level mode layout - increase player height to fit more stats
    # Add extra height when toggle path is active for Algo Speed
    base_player_height = max(100, int(content_height * 0.32))
    player_height = base_player_height
    if game.show_ai_path:
        player_height += 20  # Extra space for Algo Speed
    if getattr(game, "energy_system", False):
        player_height += 25  # Extra space for energy bar
    controls_height = max(90, int(content_height * 0.43))
    terrain_height = content_bottom - (content_top + player_height + controls_height)
    terrain_height = max(65, min(terrain_height, int(content_height * 0.25)))
    
    # Adjust if total exceeds available space
    total = player_height + controls_height + terrain_height
    if total > content_height:
        excess = total - content_height
        terrain_height = max(65, terrain_height - excess)
    
    # Determine level name
    level_names = {1: "EASY", 2: "MEDIUM", 3: "HARD"}
    current_level_name = level_names.get(game.current_level, "EASY")
    
    # Get grid size
    grid_size = f"{len(game.grid)}x{len(game.grid[0])}"
    
    # Get token requirement for current level
    required_tokens = game.level_token_counts.get(game.current_level, 0)
    
    # Draw Player Stats Card
    player_rect = pygame.Rect(panel_x + 15, content_top, card_width, player_height)
    player_lines = [
        f"Level: {current_level_name}",
        f"Grid: {grid_size}",
        f"Progress: {game.current_level}/3",
        f"Position: ({game.player_pos[0]}, {game.player_pos[1]})",
        f"Path Length: {len(game.player_path)}",
        f"Total Cost: {game.player_cost:.1f}"
    ]
    if getattr(game, "energy_system", False):
        player_lines.append(f"Energy: {game.player_energy:.1f}/{game.max_energy:.0f}")
    # Show tokens collected for Medium and Hard levels
    if required_tokens > 0:
        player_lines.insert(3, f"Tokens: {len(game.visited_checkpoints)}/{required_tokens}")
    # Show Algo Speed when toggle path is active
    if game.show_ai_path and game.pathfinding_result:
        algo_speed = game.pathfinding_result.computation_time
        player_lines.append(f"Algo Speed: {algo_speed:.2f}ms")
    game._draw_side_card(player_rect, "PLAYER STATS", player_lines, (188, 104, 48))

    # Draw energy bar if energy system is enabled
    if getattr(game, "energy_system", False):
        game._draw_energy_bar(player_rect, player_lines)
    
    # Draw Controls Card
    controls_y = content_top + player_height
    controls_rect = pygame.Rect(panel_x + 15, controls_y, card_width, controls_height)
    controls_lines = [
        "Arrow Keys - Move",
        "Mouse - Click to move",
        "SPACE - Compute Path",
        "V - Toggle Path",
        "P - Music",
        "A - Change Algorithm",
        "E - Enable Energy Fuel",
        "R - Restart Level",
        "H - Hint",
        "ESC - Pause",
        "F11 - Fullscreen"
    ]
    game._draw_side_card(controls_rect, "CONTROLS", controls_lines, (40, 88, 60))
    
    # Draw Terrain Cost Card
    terrain_y = controls_y + controls_height
    terrain_rect = pygame.Rect(panel_x + 15, terrain_y, card_width, terrain_height)
    terrain_lines = [
        "Grass — cost 1",
        "Water — cost 3",
        "Mud  — cost 5",
        "Lava — impassable"
    ]
    game._draw_side_card(terrain_rect, "TERRAIN COST", terrain_lines, (40, 88, 60))
