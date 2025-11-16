import pygame, sys
from button import Button
import mazerunner_x

def get_font(size): # Returns Press-Start-2P in the desired size
    return pygame.font.Font("assets/font.ttf", size)

class HomeScreen:
    def __init__(self, screen):
        self.screen = screen

    def main_menu(self, screen):
        pygame.display.set_caption("Maze")

        while True:
            screen.fill(mazerunner_x.DARK_BG)

            menu_mouse_pos = pygame.mouse.get_pos()

            menu_text = get_font(100).render("MAZE", True, "#b6b2cf")

            menu_rect = menu_text.get_rect(center=(630, 250))

            play_button = Button(image=pygame.image.load("assets/Play Rect.png"), pos=(630, 450), 
                            text_input="PLAY", font=get_font(70), base_color="#d7fcd4", hovering_color="White")
            quit_button = Button(image=pygame.image.load("assets/Quit Rect.png"), pos=(630, 600), 
                            text_input="QUIT", font=get_font(70), base_color="#d7fcd4", hovering_color="White")
            
            screen.blit(menu_text, menu_rect)

            for button in [play_button, quit_button]:
                button.changeColor(menu_mouse_pos)
                button.update(screen)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if play_button.checkForInput(menu_mouse_pos):
                        return  # Exit menu to start game
                    if quit_button.checkForInput(menu_mouse_pos):
                        pygame.quit()
                        sys.exit()

            pygame.display.update()

    def mode_menu(self, screen):
        
        pygame.display.set_caption("Modes")
        
        while True:
            screen.fill(mazerunner_x.DARK_BG)

            menu_mouse_pos = pygame.mouse.get_pos()

            menu_text = get_font(80).render("MODES", True, "#b6b2cf")

            menu_rect = menu_text.get_rect(center=(630, 120))

            explore_button = Button(image=pygame.image.load("assets/Mode Rect.png"), pos=(630, 255), 
                                text_input="EXPLORE", font=get_font(60), base_color="#d7fcd4", hovering_color="White")
            dynamic_button = Button(image=pygame.image.load("assets/Mode Rect.png"), pos=(630, 365), 
                                text_input="DYNAMIC", font=get_font(60), base_color="#d7fcd4", hovering_color="White")
            multi_goal_button = Button(image=pygame.image.load("assets/Mode Rect.png"), pos=(630, 475), 
                                text_input="MULTI GOAL", font=get_font(60), base_color="#d7fcd4", hovering_color="White")
            ai_duel_button = Button(image=pygame.image.load("assets/Mode Rect.png"), pos=(630, 585), 
                                text_input="VS AI", font=get_font(60), base_color="#d7fcd4", hovering_color="White")
            back_button = Button(image=pygame.image.load("assets/Quit Rect.png"), pos=(630, 700), 
                                text_input="BACK", font=get_font(40), base_color="#d7fcd4", hovering_color="White")
            screen.blit(menu_text, menu_rect)

            for button in [explore_button, dynamic_button, multi_goal_button, ai_duel_button, back_button]:
                button.changeColor(menu_mouse_pos)
                button.update(screen)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if back_button.checkForInput(menu_mouse_pos):
                        return "back"
                    if explore_button.checkForInput(menu_mouse_pos):
                        return "explore"
                    if dynamic_button.checkForInput(menu_mouse_pos):
                        return "dynamic"
                    if multi_goal_button.checkForInput(menu_mouse_pos):
                        return "multi_goal"
                    if ai_duel_button.checkForInput(menu_mouse_pos):
                        return "ai_duel"

            pygame.display.update()