
import pygame
import sys
import math
import os
import random

from utils.button import Button
import mazerunner_x


def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and PyInstaller exe."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # Running as script: resolve from project root (one level above utils/)
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
    return os.path.join(base_path, relative_path)


def get_font(size):  # Returns Press-Start-2P in the desired size with fallback
    try:
        return pygame.font.Font(resource_path("assets/font.ttf"), size)
    except Exception:
        return pygame.font.SysFont("freesansbold", size)

class HomeScreen:
    def __init__(self, screen):
        self.w, self.h = screen.get_size()
        self.base_width = self.w
        self.base_height = self.h
        self.display_surface = screen
        self.render_surface = pygame.Surface((self.w, self.h)).convert_alpha()
        self.screen = self.render_surface
        self.fullscreen = getattr(mazerunner_x, "current_fullscreen", False)
        default_windowed = getattr(mazerunner_x, "current_window_size", (self.base_width, self.base_height))
        self.windowed_size = (max(self.base_width, default_windowed[0]),
                              max(self.base_height, default_windowed[1]))

        # Music settings
        # Accept several candidate filenames or any audio file placed in `assets/music/`
        self.music_dir = resource_path(os.path.join("assets", "music"))
        self.music_path = None
        self.music_available = False
        try:
            self._init_music()
        except Exception:
            self.music_available = False

        # Load assets once (safe fallbacks)
        try:
            self.play_img = pygame.image.load(resource_path("assets/Play Rect.png")).convert_alpha()
        except Exception:
            self.play_img = None
        try:
            self.quit_img = pygame.image.load(resource_path("assets/Quit Rect.png")).convert_alpha()
        except Exception:
            self.quit_img = None
        try:
            mode_img_raw = pygame.image.load(resource_path("assets/Mode Rect.png")).convert_alpha()
            # Scale down the mode button image to prevent overlapping (reduce height)
            new_width = int(mode_img_raw.get_width() * 0.85)
            new_height = int(mode_img_raw.get_height() * 0.65)
            self.mode_img = pygame.transform.smoothscale(mode_img_raw, (new_width, new_height))
        except Exception:
            self.mode_img = None
        try:
            back_img_raw = pygame.image.load(resource_path("assets/Quit Rect.png")).convert_alpha()
            # Scale down the back button image
            new_width = int(back_img_raw.get_width() * 0.75)
            new_height = int(back_img_raw.get_height() * 0.65)
            self.back_img = pygame.transform.smoothscale(back_img_raw, (new_width, new_height))
        except Exception:
            self.back_img = None

        # Precompute gradient surfaces to avoid per-frame work
        self._create_gradients()

        # Load a menu background image if available, otherwise generate placeholder
        try:
            # Prefer a dedicated menu background, fallback to generic background
            bg_path = resource_path("assets/menu_background.png")
            if not os.path.exists(bg_path):
                bg_path = resource_path("assets/background.png")

            if os.path.exists(bg_path):
                bg_img = pygame.image.load(bg_path).convert()
                self.menu_background = pygame.transform.smoothscale(bg_img, (self.w, self.h))
            else:
                self.menu_background = self._create_menu_placeholder()
        except Exception:
            self.menu_background = self._create_menu_placeholder()

        # Animated background elements (blobs/streaks) that are drawn on top
        try:
            self._init_animated_background()
        except Exception:
            self._animated_blobs = []
            self._animated_streaks = []

        # Create persistent buttons (positions are relative to current screen size)
        cx = self.w // 2
        self.play_button = Button(image=self.play_img, pos=(cx, 460),
                                  text_input="PLAY", font=get_font(56),
                                  base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                  toggle=True)
        self.quit_button = Button(image=self.quit_img, pos=(cx, 580),
                                  text_input="QUIT", font=get_font(56),
                                  base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.DANGER,
                                  toggle=True)

        # Mode menu buttons (adjusted spacing to fit within window)
        self.explore_button = Button(image=self.mode_img, pos=(cx, 210),
                                     text_input="EXPLORE", font=get_font(35),
                                     base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                     toggle=True)
        self.dynamic_button = Button(image=self.mode_img, pos=(cx, 280),
                                     text_input="DYNAMIC", font=get_font(35),
                                     base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                     toggle=True)
        self.multi_goal_button = Button(image=self.mode_img, pos=(cx, 350),
                                        text_input="MULTI GOAL", font=get_font(35),
                                        base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                        toggle=True)
        self.level_button = Button(image=self.mode_img, pos=(cx, 420),
                                   text_input="LEVEL MODE", font=get_font(35),
                                   base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                   toggle=True)
        self.ai_duel_button = Button(image=self.mode_img, pos=(cx, 490),
                                     text_input="VS AI", font=get_font(35),
                                     base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                     toggle=True)
        self.back_button = Button(image=self.back_img, pos=(cx, 580),
                                  text_input="BACK", font=get_font(30),
                                  base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.TEXT_GRAY,
                                  toggle=True)

        # AI duel variant buttons (adjusted spacing)
        self.duel_normal_button = Button(image=self.mode_img, pos=(cx, 380),
                                         text_input="NORMAL DUEL", font=get_font(35),
                                         base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                         toggle=True)
        self.duel_blind_button = Button(image=self.mode_img, pos=(cx, 480),
                                        text_input="BLIND DUEL", font=get_font(35),
                                        base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.ACCENT,
                                        toggle=True)
        self.duel_back_button = Button(image=self.back_img, pos=(cx, 590),
                                       text_input="BACK", font=get_font(30),
                                       base_color=mazerunner_x.TEXT_WHITE, hovering_color=mazerunner_x.TEXT_GRAY,
                                       toggle=True)

    def _sync_display_surface(self):
        current = pygame.display.get_surface()
        if current is not None:
            self.display_surface = current
        self.fullscreen = getattr(mazerunner_x, "current_fullscreen", self.fullscreen)
        current_size = getattr(mazerunner_x, "current_window_size", self.windowed_size)
        self.windowed_size = (max(self.base_width, current_size[0]),
                              max(self.base_height, current_size[1]))

    def _scale_factors(self):
        out_w, out_h = self.display_surface.get_size()
        return out_w / self.base_width, out_h / self.base_height

    def _normalized_mouse_pos(self):
        scale_x, scale_y = self._scale_factors()
        mx, my = pygame.mouse.get_pos()
        base_x = mx / scale_x if scale_x else mx
        base_y = my / scale_y if scale_y else my
        return (int(base_x), int(base_y))

    def _present_frame(self):
        scaled = pygame.transform.smoothscale(self.render_surface, self.display_surface.get_size())
        self.display_surface.blit(scaled, (0, 0))
        pygame.display.flip()

    def _handle_window_resize(self, width, height):
        min_w, min_h = self.base_width, self.base_height
        width = max(min_w, width)
        height = max(min_h, height)
        if not self.fullscreen:
            self.windowed_size = (width, height)
            mazerunner_x.current_window_size = self.windowed_size
        self.display_surface = pygame.display.set_mode((width, height), pygame.RESIZABLE)

    def _toggle_fullscreen(self):
        if self.fullscreen:
            width, height = self.windowed_size
            width = max(self.base_width, width)
            height = max(self.base_height, height)
            self.display_surface = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            self.fullscreen = False
            mazerunner_x.current_window_size = (width, height)
        else:
            self.windowed_size = self.display_surface.get_size()
            mazerunner_x.current_window_size = (max(self.base_width, self.windowed_size[0]),
                                                max(self.base_height, self.windowed_size[1]))
            self.display_surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            self.fullscreen = True
        mazerunner_x.current_fullscreen = self.fullscreen

    def _create_gradients(self):
        """Create simple gradient backgrounds - ultra fast version"""
        print("Starting gradient creation...")
        w, h = self.w, self.h
        print(f"Screen size: {w}x{h}")
        
        # Create simple solid color surfaces instead of complex gradients
        # This is instant and won't hang
        self.main_gradient = pygame.Surface((w, h), pygame.SRCALPHA)
        self.main_gradient.fill((0, 0, 0, 0))  # Transparent
        
        self.mode_gradient = pygame.Surface((w, h), pygame.SRCALPHA)
        self.mode_gradient.fill((0, 0, 0, 0))  # Transparent
        
        print("All gradients complete!")

    def _init_animated_background(self):
        """Prepare animated blob and streak parameters for the menu background."""
        rnd = random.Random(1234)
        # Overall transparency for decorative blobs (0.0 - 1.0)
        self.blob_alpha = 0.45
        self._animated_blobs = []
        # Create several blobs with base positions, radius, and autonomous motion params
        for i in range(12):
            cx = rnd.random() * self.w
            cy = rnd.random() * self.h
            # Vary sizes more for a lively scatter — reduce base sizes to avoid crowding
            radius = int(min(self.w, self.h) * (0.02 + rnd.random() * 0.10))
            amp_x = rnd.uniform(12.0, 120.0)
            amp_y = rnd.uniform(8.0, 90.0)
            speed = rnd.uniform(0.2, 1.8)
            phase = rnd.random() * math.pi * 2

            drift_speed = rnd.uniform(0.03, 0.8)
            drift_amp = rnd.uniform(6.0, 48.0)
            # animated blobs will be white
            col = (255, 255, 255)
            # give blobs a gentle velocity so they can bounce with Pac-Men
            vx = rnd.uniform(-56.0, 56.0)
            vy = rnd.uniform(-36.0, 36.0)
            self._animated_blobs.append({
                'cx': cx, 'cy': cy, 'radius': radius,
                'amp_x': amp_x, 'amp_y': amp_y, 'speed': speed, 'phase': phase,
                'drift_speed': drift_speed, 'drift_amp': drift_amp, 'col': col,
                'vx': vx, 'vy': vy
            })

        # Create streak parameters
        self._animated_streaks = []
        for i in range(18):
            x = rnd.uniform(-self.w * 0.25, self.w * 1.25)
            y = rnd.uniform(-self.h * 0.5, self.h * 1.2)
            w_st = int(self.w * (0.03 + rnd.random() * 0.10))
            h_st = int(self.h * (0.15 + rnd.random() * 0.7))
            # slower, varied vertical speeds so streaks drift naturally
            speed = rnd.uniform(4.0, 18.0)
            angle = rnd.uniform(-0.8, 0.8)
            alpha = int(8 + rnd.random() * 56)
            # add a small horizontal drift so these blobs don't align vertically
            vx = rnd.uniform(-6.0, 6.0)
            self._animated_streaks.append({'x': x, 'y': y, 'w': w_st, 'h': h_st, 'speed': speed, 'angle': angle, 'alpha': alpha, 'vx': vx})

        # Surface caches for rendering blobs and streaks (we may regen per-frame for color shifts)
        self._blob_surfs = [None] * len(self._animated_blobs)
        self._streak_surf = None

        # Parallax strength (pixels) for mouse movement - keep small, but we will not use mouse input
        self._parallax_strength = 4.0

        # Particles (small drifting sparkles)
        self._particles = []
        for i in range(int(self.w * self.h * 0.00045)):
            self._particles.append({
                'x': random.random() * self.w,
                'y': random.random() * self.h,
                'vx': (random.random() - 0.5) * 6.0,
                'vy': - (0.2 + random.random() * 0.6),
                'size': random.randint(1, 3),
                'alpha': random.randint(24, 100)
            })

        # Solid white blobs (static obstacles) that Pac-Men will bounce off
        self._solid_blobs = []
        for i in range(5):
            sb_r = int(min(self.w, self.h) * (0.045 + rnd.random() * 0.03))
            sb_x = rnd.random() * (self.w - 2 * sb_r) + sb_r
            sb_y = rnd.random() * (self.h - 2 * sb_r) + sb_r
            # give solid blobs a gentle velocity so they move like Pac-Men (slower)
            sb_vx = rnd.uniform(-80.0, 80.0)
            sb_vy = rnd.uniform(-50.0, 50.0)
            # translucency parameters: core alpha (more defined than decorative blobs),
            # outline alpha for a crisp rim, and glow alpha for a soft bloom
            core_alpha = int(180 + rnd.random() * 40)  # ~180-220
            outline_alpha = int(200)
            glow_alpha = int(36 + rnd.random() * 48)  # ~36-84
            glow_radius_mult = 2.6  # how much larger the glow is relative to core radius
            self._solid_blobs.append({
                'cx': sb_x, 'cy': sb_y, 'radius': sb_r, 'col': (255, 255, 255),
                'vx': sb_vx, 'vy': sb_vy,
                'core_alpha': core_alpha, 'outline_alpha': outline_alpha,
                'glow_alpha': glow_alpha, 'glow_mult': glow_radius_mult
            })

        # Bouncing Pac-Man elements (scattered to occupy spaces)
        self._pacmen = []
        pac_count = 10
        min_gap = int(min(self.w, self.h) * 0.08)  # desired minimal gap between pacmen/blobs

        def is_far_enough(x, y, r):
            # ensure not too close to other pacmen
            for p in self._pacmen:
                d = math.hypot(p['x'] - x, p['y'] - y)
                if d < (p['r'] + r + min_gap * 0.2):
                    return False
            # ensure not overlapping large blobs
            for b in self._animated_blobs:
                d = math.hypot(b['cx'] - x, b['cy'] - y)
                if d < (b['radius'] + r + min_gap * 0.2):
                    return False
            # ensure not overlapping solid blobs
            for sb in getattr(self, '_solid_blobs', []):
                d = math.hypot(sb['cx'] - x, sb['cy'] - y)
                if d < (sb['radius'] + r + min_gap * 0.2):
                    return False
            # otherwise OK
            return True

        for k in range(pac_count):
            # All pacmen small: make them visibly smaller to reduce crowding
            pac_r = int(min(self.w, self.h) * (0.035 + rnd.random() * 0.02))

            # try to find a non-overlapping spot, fall back to random after retries
            px = None
            py = None
            tries = 0
            while tries < 120:
                cand_x = rnd.random() * self.w
                cand_y = rnd.random() * self.h
                if is_far_enough(cand_x, cand_y, pac_r):
                    px, py = cand_x, cand_y
                    break
                tries += 1

            if px is None:
                # fallback: use spaced grid-like placement
                px = (k + 1) * self.w / (pac_count + 1)
                py = (k % 2) * (self.h * 0.4) + self.h * 0.3

            # Small pacmen move relatively fast
            pvx = rnd.uniform(140.0, 320.0) * (1 if rnd.random() < 0.5 else -1)
            pvy = rnd.uniform(80.0, 220.0) * (1 if rnd.random() < 0.5 else -1)
            self._pacmen.append({
                'x': px,
                'y': py,
                'vx': pvx,
                'vy': pvy,
                'r': pac_r,
                'color': (255, 220, 40),
                'phase': rnd.random() * math.pi * 2
            })

    def _draw_animated_background(self, screen: pygame.Surface):
        """Draw the menu background plus animated blobs/streaks on `screen`.
        Uses current pygame time for animation.
        """
        # Blit base background first
        try:
            screen.blit(self.menu_background, (0, 0))
        except Exception:
            screen.fill(mazerunner_x.DARK_BG)
            screen.blit(self.main_gradient, (0, 0))

        t = pygame.time.get_ticks() / 1000.0

        # frame delta for animations and timers
        now = t
        dt = now - getattr(self, '_last_bg_time', now)
        self._last_bg_time = now

        # Draw animated blobs with simple physics so they can bounce with Pac-Men
        for idx, blob in enumerate(self._animated_blobs):
            # update position using velocity
            r = int(blob['radius'] * (0.95 + 0.06 * math.sin(t * (0.5 + blob.get('speed', 0.8)))))
            blob['cx'] += blob.get('vx', 0.0) * dt
            blob['cy'] += blob.get('vy', 0.0) * dt

            # bounce off screen edges
            if blob['cx'] - r < 0:
                blob['cx'] = r
                blob['vx'] = abs(blob.get('vx', 0.0))
            if blob['cx'] + r > self.w:
                blob['cx'] = self.w - r
                blob['vx'] = -abs(blob.get('vx', 0.0))
            if blob['cy'] - r < 0:
                blob['cy'] = r
                blob['vy'] = abs(blob.get('vy', 0.0))
            if blob['cy'] + r > self.h:
                blob['cy'] = self.h - r
                blob['vy'] = -abs(blob.get('vy', 0.0))

            cx = blob['cx']
            cy = blob['cy']
            base_col = blob.get('col', (255, 255, 255))

            # generate blob surface each frame (soft white blob)
            surf = pygame.Surface((max(2, r*2), max(2, r*2)), pygame.SRCALPHA)
            for rradius in range(r, 0, -1):
                # scale per-radius alpha by overall blob_alpha for transparency
                a = int(90 * (rradius / max(1, r)) ** 1.6 * getattr(self, 'blob_alpha', 1.0))
                cr = int(base_col[0] * (0.6 + 0.4 * (rradius / max(1, r))))
                cg = int(base_col[1] * (0.6 + 0.4 * (rradius / max(1, r))))
                cb = int(base_col[2] * (0.6 + 0.4 * (rradius / max(1, r))))
                pygame.draw.circle(surf, (cr, cg, cb, a), (surf.get_width()//2, surf.get_height()//2), rradius)

            pos = (int(cx - surf.get_width() // 2), int(cy - surf.get_height() // 2))
            # wrap position so blobs re-enter on the other side when drifting
            pos_x = pos[0]
            pos_y = pos[1]
            if pos_x < -surf.get_width():
                pos_x += self.w + surf.get_width()
            if pos_x > self.w:
                pos_x -= self.w + surf.get_width()
            if pos_y < -surf.get_height():
                pos_y += self.h + surf.get_height()
            if pos_y > self.h:
                pos_y -= self.h + surf.get_height()

            # Use normal alpha compositing so blobs respect transparency
            screen.blit(surf, (pos_x, pos_y))

        # Draw animated streaks (move vertically and wrap)
        if self._streak_surf is None:
            self._streak_surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)

        # small transient overlay for streaks (draw translucent, respect blob_alpha)
        streak_overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for s in self._animated_streaks:
            # move along y direction and wrap, add small horizontal drift
            y = (s['y'] + (t * s['speed'])) % (self.h * 1.5) - self.h * 0.25
            x = (s['x'] + s.get('vx', 0.0) * math.sin(t * 0.2 + s['angle']) + math.sin(t * 0.15 + s['angle']) * 18)
            # Draw as round blob instead of ellipse
            radius = max(2, min(s['w'], s['h']) // 2)
            cx = int(x + s['w'] / 2)
            cy = int(y + s['h'] / 2)
            alpha = int(s.get('alpha', 20) * getattr(self, 'blob_alpha', 0.45))
            alpha = max(0, min(255, alpha))
            pygame.draw.circle(streak_overlay, (255, 255, 255, alpha), (cx, cy), radius)

        # Blit normally (no additive blending) so streaks remain translucent
        screen.blit(streak_overlay, (0, 0))

        # Draw solid white blobs (obstacles) so Pac-Men can bounce off them
        try:
            for sb in getattr(self, '_solid_blobs', []):
                # update position like Pac-Men
                sb_r = int(sb.get('radius', 8))
                sb['cx'] += sb.get('vx', 0.0) * dt
                sb['cy'] += sb.get('vy', 0.0) * dt

                # bounce off edges
                if sb['cx'] - sb_r < 0:
                    sb['cx'] = sb_r
                    sb['vx'] = abs(sb.get('vx', 0.0))
                if sb['cx'] + sb_r > self.w:
                    sb['cx'] = self.w - sb_r
                    sb['vx'] = -abs(sb.get('vx', 0.0))
                if sb['cy'] - sb_r < 0:
                    sb['cy'] = sb_r
                    sb['vy'] = abs(sb.get('vy', 0.0))
                if sb['cy'] + sb_r > self.h:
                    sb['cy'] = self.h - sb_r
                    sb['vy'] = -abs(sb.get('vy', 0.0))

                # Draw a soft glow, then a translucent core, then a crisp outline
                glow_mult = sb.get('glow_mult', 2.6)
                glow_r = int(max(1, sb_r * glow_mult))
                surf_sz = glow_r * 2 + 4
                sb_s = pygame.Surface((surf_sz, surf_sz), pygame.SRCALPHA)
                center = (surf_sz // 2, surf_sz // 2)

                # Soft radial glow (concentric circles with decreasing alpha)
                glow_alpha = int(sb.get('glow_alpha', 48))
                for g in range(glow_r, 0, -1):
                    # quadratic falloff for smoother bloom
                    fa = (g / max(1, glow_r)) ** 2
                    a = int(glow_alpha * fa)
                    if a <= 0:
                        continue
                    pygame.draw.circle(sb_s, (255, 255, 255, a), center, g)

                # Translucent core (more defined than decorative blobs)
                core_alpha = int(sb.get('core_alpha', 200))
                core_col = (255, 255, 255, max(0, min(255, core_alpha)))
                pygame.draw.circle(sb_s, core_col, center, sb_r)

                # Crisp rim/outline (slightly desaturated to read better)
                outline_alpha = int(sb.get('outline_alpha', 200))
                outline_col = (220, 220, 220, max(0, min(255, outline_alpha)))
                pygame.draw.circle(sb_s, outline_col, center, sb_r, 2)

                # Blit using normal alpha compositing so translucency is preserved
                screen.blit(sb_s, (int(sb['cx'] - surf_sz // 2), int(sb['cy'] - surf_sz // 2)))
        except Exception:
            pass

        # Draw bouncing Pac-Men (large yellow) on top of blobs but behind particles
        try:
            for p in getattr(self, '_pacmen', []):
                # Steering: repel from other Pac-Men and from blobs to seek empty space
                # Tunable parameters
                r = max(6, int(p['r']))
                repulse_radius_pac = r * 3.0
                repulse_strength_pac = 220.0

                steer_x = 0.0
                steer_y = 0.0

                # Repel from other pacmen
                for other in getattr(self, '_pacmen', []):
                    if other is p:
                        continue
                    dx = p['x'] - other['x']
                    dy = p['y'] - other['y']
                    dist = math.hypot(dx, dy)
                    if dist <= 0:
                        continue
                    if dist < repulse_radius_pac:
                        # normalized away vector
                        nx = dx / dist
                        ny = dy / dist
                        factor = (1.0 - (dist / repulse_radius_pac))
                        steer_x += nx * repulse_strength_pac * factor
                        steer_y += ny * repulse_strength_pac * factor

                # Pac-Men should pass through decorative blobs — no steering away from blobs

                # Apply steering as acceleration (scale by dt)
                p['vx'] += steer_x * dt
                p['vy'] += steer_y * dt

                # Clamp speed to reasonable range
                speed = math.hypot(p['vx'], p['vy'])
                max_speed = 320.0
                min_speed = 30.0
                if speed > max_speed and speed > 0:
                    scale = max_speed / speed
                    p['vx'] *= scale
                    p['vy'] *= scale
                elif speed < min_speed and speed > 0:
                    scale = min_speed / speed
                    p['vx'] *= scale
                    p['vy'] *= scale

                # Update positions using the real frame delta so motion matches blobs
                p['x'] += p['vx'] * dt
                p['y'] += p['vy'] * dt

                r = max(6, int(p['r']))
                # bounce off edges
                if p['x'] - r < 0:
                    p['x'] = r
                    p['vx'] = abs(p['vx'])
                if p['x'] + r > self.w:
                    p['x'] = self.w - r
                    p['vx'] = -abs(p['vx'])
                if p['y'] - r < 0:
                    p['y'] = r
                    p['vy'] = abs(p['vy'])
                if p['y'] + r > self.h:
                    p['y'] = self.h - r
                    p['vy'] = -abs(p['vy'])

                # Collision with solid blobs: positional correction + velocity reflection
                for sb in getattr(self, '_solid_blobs', []):
                    dx = p['x'] - sb['cx']
                    dy = p['y'] - sb['cy']
                    dist = math.hypot(dx, dy)
                    min_dist = r + sb.get('radius', 0)
                    if dist <= 0:
                        dist = 0.001
                    if dist < min_dist:
                        nx = dx / dist
                        ny = dy / dist
                        overlap = (min_dist - dist) + 0.1
                        p['x'] += nx * overlap
                        p['y'] += ny * overlap
                        # reflect velocity along normal (restitution)
                        vel_along = p['vx'] * nx + p['vy'] * ny
                        if vel_along < 0:
                            e = 0.8
                            p['vx'] -= (1 + e) * vel_along * nx
                            p['vy'] -= (1 + e) * vel_along * ny

                # mouth animation (open/close)
                mouth_open = 0.28 + 0.22 * abs(math.sin((t + p.get('phase', 0)) * 6.0))
                face_angle = math.atan2(p['vy'], p['vx'])

                # Create pacman surface
                pac_s = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
                # body
                pygame.draw.circle(pac_s, p['color'], (r, r), r)
                # mouth wedge (black)
                a1 = face_angle - mouth_open
                a2 = face_angle + mouth_open
                p1 = (r, r)
                p2 = (r + int(r * math.cos(a1)), r + int(r * math.sin(a1)))
                p3 = (r + int(r * math.cos(a2)), r + int(r * math.sin(a2)))
                pygame.draw.polygon(pac_s, (0, 0, 0, 220), [p1, p2, p3])
                # eye (small black dot placed opposite the mouth)
                eye_angle = face_angle + math.pi * 0.5
                ex = r + int(r * 0.32 * math.cos(eye_angle))
                ey = r + int(r * 0.32 * math.sin(eye_angle))
                pygame.draw.circle(pac_s, (0, 0, 0, 220), (ex, ey), max(2, r//8))

                # Draw Pac-Man normally (no additive blend) so color remains consistent
                screen.blit(pac_s, (int(p['x'] - r), int(p['y'] - r)))
        except Exception:
            pass

        # Particles (small drifting points) with wrap-around
        part_surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for p in self._particles:
            p['x'] += p['vx'] * (1 + 0.3 * math.sin(t * 0.6))
            p['y'] += p['vy']
            if p['x'] < -10:
                p['x'] += self.w + 20
            if p['x'] > self.w + 10:
                p['x'] -= self.w + 20
            if p['y'] < -10:
                p['y'] += self.h + 20
            if p['y'] > self.h + 10:
                p['y'] -= self.h + 20
            pygame.draw.circle(part_surf, (255, 255, 255, p['alpha']), (int(p['x']), int(p['y'])), p['size'])
        screen.blit(part_surf, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    def _init_music(self):
        """Initialize mixer and start background music if a file is present.
        The audio file should be placed at `assets/music/menu_music.mp3` (or .ogg).
        This function is intentionally tolerant: it won't raise if audio can't be played.
        """
        try:
            # Initialize the mixer if not already
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init()
                except Exception:
                    # Some environments (headless) may not support audio
                    return

            # Find a suitable audio file: prefer menu_music.mp3, then bg_music.mp3, then any mp3/ogg
            candidates = []
            try:
                if os.path.isdir(self.music_dir):
                    for name in os.listdir(self.music_dir):
                        lower = name.lower()
                        if lower.endswith('.mp3') or lower.endswith('.ogg') or lower.endswith('.wav'):
                            candidates.append(os.path.join(self.music_dir, name))
            except Exception:
                candidates = []

            preferred = [os.path.join(self.music_dir, 'menu_music.mp3'),
                         os.path.join(self.music_dir, 'bg_music.mp3'),
                         os.path.join(self.music_dir, 'menu_music.ogg')]

            chosen = None
            for p in preferred:
                if os.path.exists(p):
                    chosen = p
                    break

            if not chosen and candidates:
                # pick the first candidate
                chosen = candidates[0]

            if chosen:
                try:
                    pygame.mixer.music.load(chosen)
                    pygame.mixer.music.set_volume(0.25)
                    pygame.mixer.music.play(-1)  # loop indefinitely
                    self.music_path = chosen
                    self.music_available = True
                except Exception:
                    self.music_available = False
            else:
                self.music_available = False
        except Exception:
            self.music_available = False

    def _draw_button_overlay(self, screen: pygame.Surface, rect: pygame.Rect):
        """Draw a subtle semi-transparent rounded overlay behind a button to improve legibility."""
        try:
            overlay_w = rect.width + 12
            overlay_h = rect.height + 12
            overlay_surf = pygame.Surface((overlay_w, overlay_h), pygame.SRCALPHA)
            # Slightly lighter center and darker edges to mimic subtle blur/contrast
            overlay_surf.fill((10, 12, 18, 160))
            # Rounded corners
            pygame.draw.rect(overlay_surf, (10, 12, 18, 160), (0, 0, overlay_w, overlay_h), border_radius=14)
            # Inner soft highlight for depth
            inner = pygame.Surface((overlay_w-8, overlay_h-8), pygame.SRCALPHA)
            inner.fill((255, 255, 255, 6))
            overlay_surf.blit(inner, (4, 4), special_flags=pygame.BLEND_RGBA_ADD)

            # Blit centered behind the button rect
            screen.blit(overlay_surf, (rect.x - 6, rect.y - 6))
        except Exception:
            # Fallback: draw a simple semi-transparent rect
            try:
                pygame.draw.rect(screen, (0, 0, 0, 140), rect)
            except Exception:
                pass

    def _create_menu_placeholder(self):
        """Generate a colorful diagonal gradient background with blobs and sparkles."""
        # Create a colorful diagonal gradient with blobs and sparkles
        surf = pygame.Surface((self.w, self.h)).convert_alpha()

        # Use blob alpha if available, otherwise default to a sensible value
        placeholder_alpha = getattr(self, 'blob_alpha', 0.45)

        # Base diagonal gradient (three colors)
        cols = [mazerunner_x.ACCENT, mazerunner_x.ACCENT_LIGHT, (236, 200, 72)]
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            # mix between colors with slight diagonal offset
            dx = int((t * 0.5) * self.w)
            for x in range(self.w):
                tx = (x + dx) / max(1, self.w - 1)
                # blend three-way
                a = max(0.0, min(1.0, 1.0 - abs(tx - 0.25) * 2.5))
                b = max(0.0, min(1.0, 1.0 - abs(tx - 0.5) * 2.5))
                c = max(0.0, min(1.0, 1.0 - abs(tx - 0.75) * 2.5))
                r = int(cols[0][0] * a + cols[1][0] * b + cols[2][0] * c)
                g = int(cols[0][1] * a + cols[1][1] * b + cols[2][1] * c)
                bcol = int(cols[0][2] * a + cols[1][2] * b + cols[2][2] * c)
                # Clamp to valid 0-255 range to avoid invalid color errors
                r = max(0, min(255, r))
                g = max(0, min(255, g))
                bcol = max(0, min(255, bcol))
                surf.set_at((x, y), (r, g, bcol, 255))

        # Add soft radial blobs for interest (use transparency instead of additive brightening)
        rnd = random.Random(1234)
        for i in range(6):
            cx = int(rnd.random() * self.w)
            cy = int(rnd.random() * self.h)
            radius = int(min(self.w, self.h) * (0.06 + rnd.random() * 0.08))
            # base alpha scaled by placeholder_alpha
            base_alpha = int(80 * placeholder_alpha)
            blob = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            for r in range(radius, 0, -1):
                alpha = int(base_alpha * (r / max(1, radius)) ** 1.8)
                alpha = max(0, min(255, alpha))
                color = (255, 255, 255, alpha)
                pygame.draw.circle(blob, color, (radius, radius), r)
            # Blit using normal alpha compositing so blobs appear translucent
            surf.blit(blob, (cx - radius, cy - radius))

        # Add subtle sparkles/dust
        dust = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for _ in range(int(self.w * self.h * 0.0014)):
            x = rnd.randrange(0, self.w)
            y = rnd.randrange(0, self.h)
            a = rnd.randrange(16, 64)
            pygame.draw.circle(dust, (255, 255, 255, a), (x, y), rnd.randrange(1, 3))
        surf.blit(dust, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

        # Diagonal rounded blobs for motion (use circles, translucent)
        streak = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        streak_alpha = int(18 * placeholder_alpha)
        for i in range(14):
            w_st = int(self.w * (0.05 + rnd.random() * 0.12))
            h_st = int(self.h * (0.2 + rnd.random() * 0.4))
            x = rnd.randrange(-self.w // 2, self.w)
            y = rnd.randrange(-self.h // 2, self.h)
            col = (255, 255, 255, streak_alpha)
            # Draw a rounded blob as a circle with radius based on size
            radius = max(2, min(w_st, h_st) // 2)
            cx = x + w_st // 2
            cy = y + h_st // 2
            pygame.draw.circle(streak, col, (cx, cy), radius)
        # Blit with normal alpha so these rounded blobs are translucent
        surf.blit(streak, (0, 0))

        # Vignette to focus center
        vignette = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        for i in range(int(max(self.w, self.h) * 0.6), 0, -1):
            alpha = int(160 * (1 - (i / (max(self.w, self.h) * 0.6))))
            pygame.draw.circle(vignette, (0, 0, 0, alpha), (self.w // 2, self.h // 2), i)
        surf.blit(vignette, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)

        return surf

    def set_active_mode(self, mode: str):
        """Set the toggled state so only the selected mode button is active."""
        try:
            self.explore_button.toggled = (mode == 'explore')
            self.dynamic_button.toggled = (mode == 'dynamic')
            self.multi_goal_button.toggled = (mode == 'multi_goal')
            self.level_button.toggled = (mode == 'level')
            self.ai_duel_button.toggled = (mode == 'ai_duel')
        except Exception:
            pass

    def main_menu(self, screen):
        print("Entering main_menu...")
        pygame.display.set_caption("Maze")
        self._sync_display_surface()
        screen = self.render_surface

        while True:
            # Background + animated overlays
            try:
                self._draw_animated_background(screen)
            except Exception:
                try:
                    screen.fill(mazerunner_x.DARK_BG)
                    screen.blit(self.main_gradient, (0, 0))
                except Exception:
                    screen.fill((0, 0, 0))
            
            # subtle overlay band for texture
            w, h = screen.get_size()
            band = pygame.Surface((w, h), pygame.SRCALPHA)
            band.fill((*mazerunner_x.LIGHT_BG, 18))
            screen.blit(band, (0, 0))

            menu_mouse_pos = self._normalized_mouse_pos()

            # Animated pulsing title
            ticks = pygame.time.get_ticks() / 1000.0
            pulse = 1.0 + 0.04 * math.sin(ticks * 2.0)
            title_font = get_font(int(96 * pulse))
            menu_text = title_font.render("MAZE", True, mazerunner_x.ACCENT_LIGHT)

            # Shadow for depth
            shadow_text = title_font.render("MAZE", True, (0, 0, 0, 160))
            menu_rect = menu_text.get_rect(center=(screen.get_width() // 2, 220))
            shadow_rect = shadow_text.get_rect(center=(screen.get_width() // 2 + 4, 224))

            # Draw title shadow then title
            screen.blit(shadow_text, shadow_rect)
            screen.blit(menu_text, menu_rect)

            for button in [self.play_button, self.quit_button]:
                # Draw subtle overlay behind each button for legibility
                try:
                    self._draw_button_overlay(screen, button.rect)
                except Exception:
                    pass
                button.changeColor(menu_mouse_pos)
                button.update(screen)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.VIDEORESIZE:
                    self._handle_window_resize(event.w, event.h)
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                    continue
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if self.play_button.checkForInput(menu_mouse_pos):
                        return  # Exit menu to start game
                    if self.quit_button.checkForInput(menu_mouse_pos):
                        pygame.quit()
                        sys.exit()

            self._present_frame()

    def mode_menu(self, screen):
        pygame.display.set_caption("Modes")
        self._sync_display_surface()
        screen = self.render_surface
        while True:
            # Background + animated overlays
            try:
                self._draw_animated_background(screen)
            except Exception:
                try:
                    screen.fill(mazerunner_x.DARK_BG)
                    screen.blit(self.mode_gradient, (0, 0))
                except Exception:
                    screen.fill((0, 0, 0))

            menu_mouse_pos = self._normalized_mouse_pos()

            # Title with smaller pulse
            ticks = pygame.time.get_ticks() / 1000.0
            pulse = 1.0 + 0.02 * math.sin(ticks * 2.5)
            title_font = get_font(int(64 * pulse))
            menu_text = title_font.render("MODES", True, mazerunner_x.ACCENT_LIGHT)
            menu_rect = menu_text.get_rect(center=(screen.get_width() // 2, 110))

            # Draw title with shadow
            shadow = title_font.render("MODES", True, (0, 0, 0, 150))
            screen.blit(shadow, (menu_rect.x + 4, menu_rect.y + 4))
            screen.blit(menu_text, menu_rect)

            for button in [self.explore_button, self.dynamic_button, self.multi_goal_button, 
                          self.level_button, self.ai_duel_button, self.back_button]:
                # Draw subtle overlay behind each button (mode menu)
                try:
                    self._draw_button_overlay(screen, button.rect)
                except Exception:
                    pass
                button.changeColor(menu_mouse_pos)
                button.update(screen)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.VIDEORESIZE:
                    self._handle_window_resize(event.w, event.h)
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                    continue
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if self.back_button.checkForInput(menu_mouse_pos):
                        return "back"
                    if self.explore_button.checkForInput(menu_mouse_pos):
                        # Set active mode and return
                        self.set_active_mode('explore')
                        return "explore"
                    if self.dynamic_button.checkForInput(menu_mouse_pos):
                        self.set_active_mode('dynamic')
                        return "dynamic"
                    if self.multi_goal_button.checkForInput(menu_mouse_pos):
                        self.set_active_mode('multi_goal')
                        return "multi_goal"
                    if self.level_button.checkForInput(menu_mouse_pos):
                        self.set_active_mode('level')
                        return "level"
                    if self.ai_duel_button.checkForInput(menu_mouse_pos):
                        variant = self.ai_duel_menu(screen)
                        if variant in ("normal", "blind"):
                            self.set_active_mode('ai_duel')
                            return f"ai_duel_{variant}"
            self._present_frame()

    def ai_duel_menu(self, screen):
        """Display submenu for AI Duel variants."""
        pygame.display.set_caption("AI Duel Variants")
        self._sync_display_surface()
        screen = self.render_surface
        while True:
            try:
                self._draw_animated_background(screen)
            except Exception:
                try:
                    screen.fill(mazerunner_x.DARK_BG)
                    screen.blit(self.mode_gradient, (0, 0))
                except Exception:
                    screen.fill((0, 0, 0))

            menu_mouse_pos = self._normalized_mouse_pos()

            ticks = pygame.time.get_ticks() / 1000.0
            pulse = 1.0 + 0.02 * math.sin(ticks * 2.7)
            title_font = get_font(int(62 * pulse))
            subtitle_font = get_font(28)

            title_text = title_font.render("AI DUEL", True, mazerunner_x.ACCENT_LIGHT)
            title_rect = title_text.get_rect(center=(screen.get_width() // 2, 120))
            shadow = title_font.render("AI DUEL", True, (0, 0, 0, 150))
            screen.blit(shadow, (title_rect.x + 4, title_rect.y + 4))
            screen.blit(title_text, title_rect)

            # Subtitle with shadow and background for better visibility
            subtitle_text = "CHOOSE YOUR DUEL STYLE"
            subtitle = subtitle_font.render(subtitle_text, True, mazerunner_x.TEXT_WHITE)
            subtitle_rect = subtitle.get_rect(center=(screen.get_width() // 2, 190))
            # Add semi-transparent dark background
            bg_rect = subtitle_rect.inflate(20, 10)
            bg_surf = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            bg_surf.fill((0, 0, 0, 120))
            screen.blit(bg_surf, bg_rect)
            # Add shadow for better contrast
            subtitle_shadow = subtitle_font.render(subtitle_text, True, (0, 0, 0))
            screen.blit(subtitle_shadow, (subtitle_rect.x + 2, subtitle_rect.y + 2))
            screen.blit(subtitle, subtitle_rect)

            # Descriptions with improved visibility
            desc_font = get_font(26)
            # Use brighter white with shadows instead of gray
            normal_text = "NORMAL: CLASSIC RACE AGAINST THE AI."
            blind_text = "BLIND: LIMITED VISION FOR AN INTENSE DUEL."
            
            normal_desc = desc_font.render(normal_text, True, mazerunner_x.TEXT_WHITE)
            normal_rect = normal_desc.get_rect(center=(screen.get_width() // 2, 255))
            # Add semi-transparent dark background
            normal_bg_rect = normal_rect.inflate(20, 8)
            normal_bg_surf = pygame.Surface((normal_bg_rect.width, normal_bg_rect.height), pygame.SRCALPHA)
            normal_bg_surf.fill((0, 0, 0, 120))
            screen.blit(normal_bg_surf, normal_bg_rect)
            normal_shadow = desc_font.render(normal_text, True, (0, 0, 0))
            screen.blit(normal_shadow, (normal_rect.x + 2, normal_rect.y + 2))
            screen.blit(normal_desc, normal_rect)
            
            blind_desc = desc_font.render(blind_text, True, mazerunner_x.TEXT_WHITE)
            blind_rect = blind_desc.get_rect(center=(screen.get_width() // 2, 295))
            # Add semi-transparent dark background
            blind_bg_rect = blind_rect.inflate(20, 8)
            blind_bg_surf = pygame.Surface((blind_bg_rect.width, blind_bg_rect.height), pygame.SRCALPHA)
            blind_bg_surf.fill((0, 0, 0, 120))
            screen.blit(blind_bg_surf, blind_bg_rect)
            blind_shadow = desc_font.render(blind_text, True, (0, 0, 0))
            screen.blit(blind_shadow, (blind_rect.x + 2, blind_rect.y + 2))
            screen.blit(blind_desc, blind_rect)

            for button in [self.duel_normal_button, self.duel_blind_button, self.duel_back_button]:
                try:
                    self._draw_button_overlay(screen, button.rect)
                except Exception:
                    pass
                button.changeColor(menu_mouse_pos)
                button.update(screen)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.VIDEORESIZE:
                    self._handle_window_resize(event.w, event.h)
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                    continue
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if self.duel_back_button.checkForInput(menu_mouse_pos):
                        return "back"
                    if self.duel_normal_button.checkForInput(menu_mouse_pos):
                        return "normal"
                    if self.duel_blind_button.checkForInput(menu_mouse_pos):
                        return "blind"

            self._present_frame()
