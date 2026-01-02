"""
AI Duel Mode - Side Panel Layout
Handles the side panel rendering specifically for AI Duel mode
"""
import pygame


def draw_ai_duel_panel(game, screen, panel_x, panel_width, badge_y, badge_height):
    """
    Draw the side panel for AI Duel mode with optimized card heights.
    
    Args:
        game: MazeRunner game instance
        screen: Pygame surface to draw on
        panel_x: X position of the panel
        panel_width: Width of the panel
        badge_y: Y position where badges end
        badge_height: Height of badge section
    """
    from mazerunner_x import WINDOW_HEIGHT, GRID_TOP_PADDING, GRID_ROWS, CELL_SIZE
    
    card_width = panel_width - 30
    content_top = badge_y + badge_height + 15
    content_bottom = GRID_TOP_PADDING + GRID_ROWS * CELL_SIZE
    content_height = content_bottom - content_top
    
    # AI Duel mode: Player, AI, Controls, Terrain
    ratios = (0.22, 0.14, 0.28, 0.36)
    mins = (60, 50, 70, 120)
    
    raw_player = int(content_height * ratios[0])
    raw_ai = int(content_height * ratios[1])
    raw_controls = int(content_height * ratios[2])
    raw_terrain = content_height - (raw_player + raw_ai + raw_controls)
    
    player_height = max(mins[0], raw_player)
    ai_height = max(mins[1], raw_ai)
    controls_height = max(mins[2], raw_controls)
    terrain_height = max(mins[3], raw_terrain)
    
    # Ensure total height doesn't exceed available space
    used = player_height + ai_height + controls_height + terrain_height
    if used > content_height:
        overflow = used - content_height
        terrain_height = max(mins[3], terrain_height - overflow)
    
    # Draw Player Stats Card
    player_rect = pygame.Rect(panel_x + 15, content_top, card_width, player_height)
    # Get algorithm computation time
    algo_speed = 0.0
    if game.pathfinding_result and hasattr(game.pathfinding_result, 'computation_time'):
        algo_speed = game.pathfinding_result.computation_time
    player_lines = [
        f"Position: ({game.player_pos[0]}, {game.player_pos[1]})",
        f"Path Length: {len(game.player_path)}",
        f"Total Cost: {game.player_cost:.1f}",
        f"Algo Speed: {algo_speed:.2f}ms",
        f"Checkpoints: {len(game.visited_checkpoints)}/{len(game.checkpoints)}",
        f"Duel: {'Blind' if game.blind_duel else 'Normal'}"
    ]
    game._draw_side_card(player_rect, "PLAYER STATS", player_lines, (188, 104, 48))
    
    # Draw AI Stats Card
    ai_y = content_top + player_height
    ai_rect = pygame.Rect(panel_x + 15, ai_y, card_width, ai_height)
    ai_lines = [
        f"Position: ({game.ai_pos[0]}, {game.ai_pos[1]})",
        f"Path Length: {len(game.ai_path)}",
        f"Total Cost: {game.ai_cost:.1f}",
        f"Checkpoints: {len(game.ai_visited_checkpoints)}/{len(game.checkpoints)}"
    ]
    game._draw_side_card(ai_rect, "AI STATS", ai_lines, (85, 85, 180))
    
    # Draw Controls Card
    controls_y = ai_y + ai_height
    controls_rect = pygame.Rect(panel_x + 15, controls_y, card_width, controls_height)
    controls_lines = [
        "Arrow Keys - Move",
        "Mouse - Click to move",
        "SPACE - Compute Path",
        "V - Toggle Path",
        "P - Music",
        "A - Change Algorithm",
        "R - Restart",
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
