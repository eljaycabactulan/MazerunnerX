import pygame
import math
import os
from typing import Optional, Tuple

def _to_color(col) -> pygame.Color:
    try:
        return pygame.Color(col)
    except Exception:
        return pygame.Color(255, 255, 255)


class Button:
    """Improved button with rounded-rect fallback, shadow, hover tint and subtle scaling.

    API kept compatible with previous usage:
      Button(image, pos, text_input, font, base_color, hovering_color)
    If `image` is None, the button will draw a rounded rect using `base_color`.
    """
    def __init__(self, image: Optional[pygame.Surface], pos: Tuple[int, int], text_input: str,
                 font: pygame.font.Font, base_color, hovering_color, toggle: bool = False):
        self.image = image
        self.x_pos, self.y_pos = pos
        self.font = font
        self.base_color = _to_color(base_color)
        self.hovering_color = _to_color(hovering_color)
        self.text_input = text_input
        self.toggle_enabled = bool(toggle)
        self.toggled = False

        # Pre-render text in default color; we'll re-render on hover
        self.text = self.font.render(self.text_input, True, self.base_color)

        # Internal state
        self._pressed = False

        # If no image provided, create a rounded rect surface that can fit the text
        if self.image is None:
            padding_x = 44
            padding_y = 20
            text_rect = self.text.get_rect()
            surf_w = text_rect.width + padding_x
            surf_h = text_rect.height + padding_y

            # Base surface for button (transparent)
            surf = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)

            # Draw soft drop shadow behind the button by drawing a semi-transparent rounded rect offset
            shadow_surf = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
            for i, a in enumerate((24, 18, 12)):
                offset = i + 2
                pygame.draw.rect(shadow_surf, (0, 0, 0, a), (offset, offset, surf_w - 4, surf_h - 4), border_radius=14)
            surf.blit(shadow_surf, (0, 0))

            # Gradient background for the button (top -> bottom)
            grad = pygame.Surface((surf_w - 8, surf_h - 8), pygame.SRCALPHA)
            top_col = self.base_color
            # Slightly brighter top
            try:
                top = pygame.Color(top_col)
                top = (min(255, top.r + 12), min(255, top.g + 12), min(255, top.b + 12))
            except Exception:
                top = self.base_color
            bottom = self.base_color
            for y in range(grad.get_height()):
                t = y / max(1, grad.get_height() - 1)
                r = int(top[0] * (1 - t) + bottom[0] * t)
                g = int(top[1] * (1 - t) + bottom[1] * t)
                b = int(top[2] * (1 - t) + bottom[2] * t)
                pygame.draw.line(grad, (r, g, b), (0, y), (grad.get_width(), y))

            # Rounded rect for background
            bg = pygame.Surface((surf_w - 8, surf_h - 8), pygame.SRCALPHA)
            pygame.draw.rect(bg, (255, 255, 255, 0), (0, 0, bg.get_width(), bg.get_height()), border_radius=12)
            bg.blit(grad, (0, 0))

            # Slight inner border
            border_col = (max(0, self.base_color.r - 24), max(0, self.base_color.g - 24), max(0, self.base_color.b - 24))
            pygame.draw.rect(bg, border_col, (0, 0, bg.get_width(), bg.get_height()), width=2, border_radius=12)

            surf.blit(bg, (4, 4))

            # Sheen highlight at top
            sheen = pygame.Surface((grad.get_width(), int(grad.get_height() * 0.45)), pygame.SRCALPHA)
            for y in range(sheen.get_height()):
                a = int(80 * (1 - (y / max(1, sheen.get_height() - 1))))
                pygame.draw.line(sheen, (255, 255, 255, a), (0, y), (sheen.get_width(), y))
            surf.blit(sheen, (4, 6), special_flags=pygame.BLEND_RGBA_ADD)

            self.image = surf

        self.rect = self.image.get_rect(center=(self.x_pos, self.y_pos))
        self.text_rect = self.text.get_rect(center=(self.x_pos, self.y_pos))
        self._hover = False
        self._hover_anim = 0.0
        # Sound effects (optional). Place WAV files in assets/sfx/
        self.hover_sound = None
        try:
            # Import resource_path from mazerunner_x if available, otherwise define locally
            try:
                from mazerunner_x import resource_path
            except ImportError:
                def resource_path(relative_path: str) -> str:
                    import sys
                    try:
                        base_path = sys._MEIPASS
                    except Exception:
                        import os
                        # Resolve from project root (one level above utils/)
                        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
                    return os.path.join(base_path, relative_path)
            
            sfx_dir = resource_path(os.path.join('assets', 'sfx'))
            hover_path = resource_path(os.path.join('assets', 'sfx', 'button_hover.wav'))
            # Initialize mixer if not already
            try:
                if not pygame.mixer.get_init():
                    pygame.mixer.init()
            except Exception:
                # If mixer can't be initialized, silently ignore sfx
                pass

            if os.path.exists(hover_path) and pygame.mixer.get_init():
                try:
                    self.hover_sound = pygame.mixer.Sound(hover_path)
                except Exception:
                    self.hover_sound = None
        except Exception:
            self.hover_sound = None

    def update(self, screen: pygame.Surface):
        # Smooth hover animation: interpolate hover progress per-frame
        # Hover animation steps per frame (larger = snappier)
        step = 0.12
        if self._hover and not self._pressed:
            self._hover_anim = min(1.0, self._hover_anim + step)
        else:
            self._hover_anim = max(0.0, self._hover_anim - step)

        # Base scale interpolates from 1.0 -> 1.04
        base_scale = 1.0 + 0.04 * self._hover_anim

        # Pressed reduces size slightly
        if self._pressed:
            scale = base_scale * 0.98
        else:
            scale = base_scale

        img = self.image
        if scale != 1.0:
            w = int(img.get_width() * scale)
            h = int(img.get_height() * scale)
            img = pygame.transform.smoothscale(img, (w, h))
            rect = img.get_rect(center=(self.x_pos, self.y_pos))
        else:
            rect = self.rect

        # Draw toggle indicator (inner border) if toggled
        if self.toggled:
            border_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            hc = self.hovering_color
            pygame.draw.rect(border_surf, (*hc[:3], 90), (0, 0, rect.width, rect.height), width=3, border_radius=12)
            screen.blit(border_surf, rect.topleft)

        screen.blit(img, rect)

        # Render text with appropriate color
        color = self.hovering_color if self._hover or self.toggled else self.base_color
        # Slight glow for hovered text
        if self._hover:
            self.text = self.font.render(self.text_input, True, color)
        else:
            self.text = self.font.render(self.text_input, True, color)
        text_rect = self.text.get_rect(center=(self.x_pos, self.y_pos))
        screen.blit(self.text, text_rect)

    def checkForInput(self, position: Tuple[int, int]) -> bool:
        hit = self.rect.collidepoint(position)
        if hit:
            # register a quick pressed state for visual feedback
            self._pressed = True
            # Play hover sound for click as well (stop/restart to avoid overlap)
            try:
                if self.hover_sound:
                    try:
                        self.hover_sound.stop()
                    except Exception:
                        pass
                    self.hover_sound.play()
            except Exception:
                pass
            if self.toggle_enabled:
                self.toggled = not self.toggled
        return hit

    def changeColor(self, position: Tuple[int, int]):
        hovered = self.rect.collidepoint(position)
        # Hover edge: trigger sound when entering hover state
        prev = self._hover
        self._hover = hovered
        if self._hover and not prev:
            try:
                if self.hover_sound:
                    self.hover_sound.play()
            except Exception:
                pass
        # reset pressed state when mouse moves away
        if not hovered:
            self._pressed = False