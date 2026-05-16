import pygame
from pygame import *
from socket import *
from threading import Thread
from math import hypot
from random import randint
import sys


# --- 1. ВХІДНЕ ВІКНО ДЛЯ ІМЕНІ ---
def get_name():
    pygame.init()
    screen = display.set_mode((700, 700))
    display.set_caption("Вхід у гру")
    f_input = font.Font(None, 50)
    user_name = ""
    while True:
        for e in event.get():
            if e.type == QUIT: pygame.quit(); sys.exit()
            if e.type == KEYDOWN:
                if e.key == K_RETURN and user_name != "":
                    return user_name
                elif e.key == K_BACKSPACE:
                    user_name = user_name[:-1]
                else:
                    if len(user_name) < 10 and e.unicode.isprintable():
                        user_name += e.unicode
        screen.fill((30, 30, 30))
        txt = f_input.render(f"Введіть нік: {user_name}", True, (255, 255, 255))
        screen.blit(txt, (350 - txt.get_width() // 2, 330))
        display.update()


my_name = get_name()

# --- 2. ПІДКЛЮЧЕННЯ ТА НАЛАШТУВАННЯ ---
sock = socket(AF_INET, SOCK_STREAM)
try:
    sock.connect(("5.tcp.eu.ngrok.io", 29958))
except:
    print("Сервер не запущений!");
    sys.exit()

# Отримання початкових даних: id, x, y, r
my_data = list(map(int, sock.recv(64).decode().strip().split(',')))
my_id = my_data[0]
my_player = my_data[1:]  # [x, y, r]
sock.setblocking(False)

win = display.set_mode((700, 700))
clock = time.Clock()
f_small = font.Font(None, 25)

all_players = []
running = True
lose = False


def receive_data():
    global all_players, lose
    while running:
        try:
            data = sock.recv(4096).decode().strip()
            if "LOSE" in data:
                lose = True
            elif data:
                parts = data.split('|')
                temp_players = []
                for p in parts:
                    d = p.split(',')
                    if len(d) == 5:  # id, x, y, r, name
                        temp_players.append([int(d[0]), int(d[1]), int(d[2]), int(d[3]), d[4]])
                all_players = temp_players
        except:
            pass


Thread(target=receive_data, daemon=True).start()


class Eat():
    def __init__(self, x, y, r, c):
        self.x, self.y, self.radius, self.color = x, y, r, c

    def check_collision(self, px, py, pr):
        return hypot(self.x - px, self.y - py) <= self.radius + pr


eats = [Eat(randint(-2000, 2000), randint(-2000, 2000), 10,
            (randint(0, 255), randint(0, 255), randint(0, 255))) for i in range(300)]

# --- 3. ГОЛОВНИЙ ЦИКЛ ---
while running:
    for e in event.get():
        if e.type == QUIT: running = False

    win.fill((240, 240, 240))  # Світло-сірий фон
    scale = max(0.2, min(60 / my_player[2], 1.5))

    # Малюємо їжу
    for eat in eats[:]:
        if eat.check_collision(my_player[0], my_player[1], my_player[2]):
            my_player[2] += 1
            eats.remove(eat)
        else:
            ex = int((eat.x - my_player[0]) * scale + 350)
            ey = int((eat.y - my_player[1]) * scale + 350)
            draw.circle(win, eat.color, (ex, ey), int(eat.radius * scale))

    # Малюємо інших гравців
    for p in all_players:
        if p[0] == my_id: continue
        sx = int((p[1] - my_player[0]) * scale + 350)
        sy = int((p[2] - my_player[1]) * scale + 350)
        sr = int(p[3] * scale)
        draw.circle(win, (200, 0, 0), (sx, sy), sr)
        name_txt = f_small.render(p[4], True, (0, 0, 0))
        win.blit(name_txt, (sx - name_txt.get_width() // 2, sy - sr - 20))

    # Малюємо себе
    my_r_scaled = int(my_player[2] * scale)
    draw.circle(win, (0, 150, 0), (350, 350), my_r_scaled)
    my_name_txt = f_small.render(my_name, True, (0, 0, 0))
    win.blit(my_name_txt, (350 - my_name_txt.get_width() // 2, 350 - my_r_scaled - 20))

    # --- МІНІ-КАРТА ---
    m_size = 120
    draw.rect(win, (200, 200, 200), (10, 10, m_size, m_size))  # Рамка
    draw.rect(win, (50, 50, 50), (10, 10, m_size, m_size), 2)


    def to_map(x, y):
        # Перетворення координат -2000...2000 у 0...120
        mx = int((x + 2000) / 4000 * m_size) + 10
        my = int((y + 2000) / 4000 * m_size) + 10
        return mx, my


    # Точки на карті
    for p in all_players:
        mx, my = to_map(p[1], p[2])
        draw.circle(win, (255, 0, 0), (mx, my), 2)
    my_mx, my_my = to_map(my_player[0], my_player[1])
    draw.circle(win, (0, 255, 0), (my_mx, my_my), 3)

    if lose:
        msg = font.Font(None, 100).render("LOSE", True, (255, 0, 0))
        win.blit(msg, (250, 300))

    display.update()
    clock.tick(60)

    # Керування та межі світу
    if not lose:
        keys = key.get_pressed()
        speed = max(2, 10 - my_player[2] // 50)  # Чим більший, тим повільніший
        if keys[K_w]: my_player[1] -= speed
        if keys[K_s]: my_player[1] += speed
        if keys[K_a]: my_player[0] -= speed
        if keys[K_d]: my_player[0] += speed

        # Обмеження карти
        my_player[0] = max(-2000, min(2000, my_player[0]))
        my_player[1] = max(-2000, min(2000, my_player[1]))

        try:
            sock.send(f"{my_id},{my_player[0]},{my_player[1]},{my_player[2]},{my_name}".encode())
        except:
            pass

quit()
