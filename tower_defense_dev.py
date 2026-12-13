import os
import pygame
import random
import math
from collections import deque
try:
    from check import observe, observe_each
except Exception:
    def observe(*args, **kwargs):
        pass
    def observe_each(*args, **kwargs):
        pass
import numpy as np
try:
    from sound import click, hit, coin, error, win
    _SFX_OK = True
except Exception:
    _SFX_OK = False
def make_chinese_font(size):
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
    ]
    for path in font_paths:
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)
CELL = 35
BOARD_LEFT = 15
BOARD_TOP = 30
TOOL_LEFT = 10
TOOL_TOP = 296
COLS = 6
ROWS = 6
TOOL_CELL = 40
WIDTH = 240
HEIGHT = 280
TOTAL_LEVELS = 40
ENEMY_SPEED = 1.05
TOWER_SHOOT_INTERVAL = 30
ENEMY_BASE_HP = 5
HP_STEP_KILL = 5
HP_ADD = 2
TOWER_COST = [3, 6, 15]
ROUND_SEC = 180
BOSS_MAX_HP = 10
START_BASE_KILL = 8
START_KILL_PER_LEVEL = 3
RAMP_SEC = 15
RAMP_HP = 8
RAMP_FAST = 10
IMG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
road_cells = set()
ENTRANCE = (0, 0)
EXIT = (0, 0)
def cell_px(c, r):
    return (BOARD_LEFT + c * CELL, BOARD_TOP + r * CELL)
def build_round_map(level):
    global road_cells, ENTRANCE, EXIT
    def rand_col(side):
        mid = COLS // 2
        if side == 'left':
            return random.randint(1, max(1, mid - 2))
        return random.randint(min(mid + 1, COLS - 3), COLS - 2)
    split_side_down = random.choice(['down_left_first', 'down_right_first'])
    first = rand_col('left' if split_side_down == 'down_left_first' else 'right')
    route = [(first, 0)]
    rows_iter = list(range(0, ROWS - 1, 2))
    cur = first
    going_left = not (split_side_down == 'down_left_first')
    for ri, rr in enumerate(rows_iter):
        want = 'left' if going_left else 'right'
        xn = rand_col(want)
        step_i = 1 if xn >= cur else -1
        for cp in range(cur, xn + step_i, step_i):
            route.append((cp, rr))
        cur = xn
        if ri < len(rows_iter) - 1:
            route.append((cur, rr + 1))
        going_left = not going_left
    seen = set()
    clean = []
    for pt in route:
        if pt not in seen:
            seen.add(pt)
            clean.append(pt)
    route = clean
    if not route:
        route = [(rand_col('left'), 0), (rand_col('right'), ROWS - 2)]
    road_cells = set(route)
    step_seq = [pt for pt in route]
    ENTRANCE = step_seq[0]
    EXIT = step_seq[-1]
    return road_cells, step_seq
def bfs_path():
    prev = {ENTRANCE: None}
    q = deque([ENTRANCE])
    while q:
        cur = q.popleft()
        if cur == EXIT:
            break
        cx, cy = cur
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (cx + dc, cy + dr)
            if nb in road_cells and nb not in prev:
                prev[nb] = cur
                q.append(nb)
    if EXIT not in prev:
        return None
    path = []
    node = EXIT
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()
    return path
def can_stay_connected(extra_cell):
    saved = road_cells.copy()
    road_cells.add(extra_cell)
    ok = bfs_path() is not None
    road_cells.clear()
    road_cells.update(saved)
    return ok
def can_remove_and_stay_connected(cell):
    if cell not in road_cells:
        return True
    saved = road_cells.copy()
    road_cells.discard(cell)
    ok = bfs_path() is not None
    road_cells.clear()
    road_cells.update(saved)
    return ok
def road_path_px():
    p = bfs_path()
    if not p:
        return None
    pts = []
    for (c, rd) in p:
        px, py2 = cell_px(c, rd)
        pts.append((px + CELL / 2, py2 + CELL / 2))
    return pts
class Assets:
    def __init__(self):
        try:
            self.bg = load_img("背景.png")
            self.bg_keep_ratio()
        except Exception:
            self.bg = None
        self.road = prep_tile("通路砖块.png", CELL)
        self.tower_card_img = [prep_sq(n, TOOL_CELL) for n in
                               ("防御塔_卡牌.png", "防御塔2_卡牌.png", "防御塔3_卡牌.png")]
        self.tower_body_img = [prep_tower(n) for n in
                               ("防御塔.png", "防御塔_2.png", "防御塔_3.png")]
        self.shovel = load_img("铲子.png")
        if self.shovel:
            iw, ih = self.shovel.get_size()
            s = TOOL_CELL / max(iw, ih) * 0.9
            self.shovel = pygame.transform.smoothscale(self.shovel,
                        (max(1, int(iw * s)), max(1, int(ih * s))))
        self.enemy_dir = {}
        for d, nm in (('up', '敌人_向上.png'), ('down', '敌人_向下.png'),
                      ('left', '敌人_向左.png'), ('right', '敌人_向右.png')):
            try:
                self.enemy_dir[d] = prep_enemy(nm)
            except Exception:
                pass
        self.bg_blit_xy = (0, 0)
    def bg_keep_ratio(self):
        bw, bh = self.bg.get_size()
        scale = max(WIDTH / bw, HEIGHT / bh)
        nw = max(1, int(bw * scale))
        nh = max(1, int(bh * scale))
        self.bg = pygame.transform.smoothscale(self.bg, (nw, nh))
def load_img(name):
    return pygame.image.load(os.path.join(IMG_DIR, name)).convert_alpha()
def prep_sq(name, size):
    img = pygame.image.load(os.path.join(IMG_DIR, name)).convert_alpha()
    iw, ih = img.get_size()
    scale = (size - 2) / max(iw, ih)
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    img = pygame.transform.smoothscale(img, (nw, nh))
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    surf.blit(img, ((size - nw) // 2, (size - nh) // 2))
    return surf
def prep_tile(name, size):
    img = pygame.image.load(os.path.join(IMG_DIR, name)).convert_alpha()
    iw, ih = img.get_size()
    scale = size / max(iw, ih)
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    img = pygame.transform.smoothscale(img, (nw, nh))
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    surf.blit(img, ((size - nw) // 2, (size - nh) // 2))
    return surf
def knock_out_bg(img):
    img = img.convert_alpha()
    rgb = pygame.surfarray.array3d(img)
    a = pygame.surfarray.array_alpha(img)
    bgmask = ((rgb[:, :, 0] > 240) & (rgb[:, :, 1] > 240) & (rgb[:, :, 2] > 240)) | \
             ((rgb[:, :, 0] < 18) & (rgb[:, :, 1] < 18) & (rgb[:, :, 2] < 18))
    newa = np.where(bgmask, 0, a)
    pygame.surfarray.pixels_alpha(img)[:, :] = newa
    return img
def prep_enemy(name):
    img = pygame.image.load(os.path.join(IMG_DIR, name)).convert_alpha()
    iw, ih = img.get_size()
    target = CELL - 6
    scale = target / max(iw, ih)
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    img = pygame.transform.smoothscale(img, (nw, nh))
    return knock_out_bg(img)
def prep_tower(name):
    img = pygame.image.load(os.path.join(IMG_DIR, name)).convert_alpha()
    img = knock_out_white(img)
    iw, ih = img.get_size()
    target_h = int(CELL * 1.5)
    scale = target_h / ih
    nw, nh = max(1, int(iw * scale)), target_h
    return pygame.transform.smoothscale(img, (nw, nh))
def knock_out_white(img):
    img = img.convert_alpha()
    rgb = pygame.surfarray.array3d(img)
    a = pygame.surfarray.array_alpha(img)
    whm = (rgb[:, :, 0] > 244) & (rgb[:, :, 1] > 244) & (rgb[:, :, 2] > 244)
    newa = np.where(whm, 0, a)
    try:
        pygame.surfarray.pixels_alpha(img)[:, :] = newa
    except Exception:
        pass
    return img
class Enemy:
    def __init__(self, path_px, max_hp):
        self.path_px = path_px
        self.idx = 0
        self.x, self.y = path_px[0]
        self.speed = ENEMY_SPEED
        self.max_hp = max_hp
        self.hp = max_hp
        self.reached = False
        self.dir = 'right'
    def move(self):
        if self.reached or self.idx >= len(self.path_px) - 1:
            self.reached = self.reached or (self.idx >= len(self.path_px) - 1)
            return
        tx, ty = self.path_px[self.idx + 1]
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)
        if dist <= self.speed:
            self.x, self.y = tx, ty
            self.idx += 1
        else:
            if abs(dx) >= abs(dy):
                self.dir = 'right' if dx > 0 else 'left'
            else:
                self.dir = 'down' if dy > 0 else 'up'
            self.x += dx / dist * self.speed
            self.y += dy / dist * self.speed
DAMAGE_FRAC = [1.0 / 5.0, 1.0 / 3.0, 1.0 / 2.0]
class Tower:
    def __init__(self, c, r, level):
        self.c, self.r = c, r
        self.level = level
        self.cx, self.cy = cell_px(c, r)[0] + CELL / 2, cell_px(c, r)[1] + CELL / 2
        self.radius = CELL * 2.1
        self.timer = 0
    def in_radius_of_enemy(self, en):
        return math.hypot(self.cx - en.x, self.cy - en.y) <= self.radius
class Bullet:
    def __init__(self, sx, sy, tx, ty):
        self.x, self.y = sx, sy
        self.tx, self.ty = tx, ty
        dx, dy = tx - sx, ty - sy
        d = math.hypot(dx, dy)
        self.speed = 7.0
        self.vx = dx / d * self.speed if d else 0
        self.vy = dy / d * self.speed if d else 0
        self.dead = False
    def move(self):
        self.x += self.vx
        self.y += self.vy
        if math.hypot(self.tx - self.x, self.ty - self.y) < self.speed:
            self.dead = True
def level_params(level):
    base_hp = ENEMY_BASE_HP + (level - 1) * 2
    if level == 1:
        spawn_range = (52, 104)
    elif level == 2:
        spawn_range = (44, 90)
    elif level == 3:
        spawn_range = (36, 76)
    else:
        spawn_range = (max(18, 60 - (level - 3) * 5),
                       max(34, 110 - (level - 3) * 7))
    money = START_BASE_KILL + (level - 1) * START_KILL_PER_LEVEL
    return base_hp, spawn_range, money
def main():
    pygame.init()
    pygame.key.stop_text_input()
    screen = pygame.display.set_mode((240, 280))
    pygame.display.set_caption("塔防·保卫BOSS · 开发测试版")
    clock = pygame.time.Clock()
    big = make_chinese_font(13)
    sm = make_chinese_font(11)
    def tool_rect(i):
        return pygame.Rect(TOOL_LEFT + i * (TOOL_CELL + 6), HEIGHT - 40, TOOL_CELL, TOOL_CELL)
    def play_round(level):
        global road_cells, ENTRANCE, EXIT, COLS, ROWS, WIDTH, HEIGHT, BOARD_LEFT, BOARD_TOP
        build_round_map(level)
        board = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(f"塔防·保卫BOSS · 第{level}关 {COLS}x{ROWS} (DEV)")
        bigf = make_chinese_font(14)
        smf = make_chinese_font(12)
        stf = make_chinese_font(11)
        try:
            assets = Assets()
        except Exception as e:
            print("素材加载失败(退回画方块):", e)
            assets = None
        enemies = []
        towers = []
        bullets = []
        spawn_timer = 0
        total_kills = 0
        base_hp, spawn_rng, score = level_params(level)
        dragging = False
        drag_level = 0
        drag_x, drag_y = 0, 0
        tool = 0
        started = False
        paused = False
        next_spawn_delay = random.randint(*spawn_rng)
        toast = ""
        toast_timer = 0
        boss_hp = BOSS_MAX_HP
        round_sec = 0.0
        outcome = None
        cooldown = 0
        def pause_rect():
            return pygame.Rect((WIDTH - 52) // 2 - 10, 1, 52, 18)
        def start_rect():
            return pygame.Rect(WIDTH // 2 - 40, HEIGHT // 2 - 14, 80, 28)
        while True:
            dt = clock.tick(30)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return 'quit'
                elif event.type == pygame.KEYDOWN and not started:
                    if event.key == pygame.K_SPACE:
                        started = True
                    elif event.key in (pygame.K_q, pygame.K_ESCAPE):
                        return 'quit'
                    elif pygame.K_1 <= event.key <= pygame.K_9:
                        target = event.key - pygame.K_0
                        return ('jump', max(1, target))
                    elif event.key == pygame.K_F1:
                        outcome = 'win'; cooldown = 80
                        toast = "[DEV] 一键胜利"; toast_timer = 60
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_q, pygame.K_ESCAPE):
                        return 'quit'
                    elif event.key == pygame.K_F1:
                        if outcome is None:
                            outcome = 'win'; cooldown = 80
                            toast = "[DEV] 一键胜利"; toast_timer = 60
                    elif event.key == pygame.K_F2:
                        if outcome is None:
                            score += 50
                            toast = f"[DEV] 击杀币+50，现 {score}"; toast_timer = 60
                    elif event.key == pygame.K_F3:
                        if started and outcome is None:
                            path_px = road_path_px()
                            if path_px:
                                for _k in range(2):
                                    enemies.append(Enemy(path_px, base_hp))
                            toast = "[DEV] 刷了2只敌人"; toast_timer = 60
                    elif event.key == pygame.K_F4:
                        if started and outcome is None:
                            boss_hp = max(0, boss_hp - 1)
                            toast = f"[DEV] 模拟漏怪 → BOSS {boss_hp}/{BOSS_MAX_HP}"; toast_timer = 60
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not started:
                    if start_rect().collidepoint(event.pos):
                        started = True
                        if _SFX_OK:
                            click()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and started:
                    mx, my = event.pos
                    if pause_rect().collidepoint(mx, my):
                        if outcome is None:
                            paused = not paused
                            if paused:
                                dragging = False
                                toast = "已暂停"
                            else:
                                toast = "继续!"
                            toast_timer = 60
                        continue
                    if tool_rect(3).collidepoint(mx, my):
                        tool = 3
                        toast = "铲子:点塔拆除 / 点空地修路"
                        toast_timer = 60
                        continue
                    picked_card = False
                    for i in range(3):
                        if tool_rect(i).collidepoint(mx, my):
                            picked_card = True
                            if score >= TOWER_COST[i]:
                                tool = i
                                toast = f"已选第{i+1}塔,点空地放置"
                            else:
                                toast = f"击杀不够:第{i+1}塔需 {TOWER_COST[i]}"
                            toast_timer = 60
                            break
                    if picked_card:
                        continue
                    c = int((mx - BOARD_LEFT) // CELL)
                    r = int((my - BOARD_TOP) // CELL)
                    on_board = 0 <= c < COLS and 0 <= r < ROWS
                    if on_board and tool in (0, 1, 2):
                        if (c, r) not in road_cells \
                           and not any(t.c == c and t.r == r for t in towers):
                            if score >= TOWER_COST[tool]:
                                towers.append(Tower(c, r, tool))
                                score -= TOWER_COST[tool]
                                if _SFX_OK:
                                    click()
                                observe("花击杀数买到并放下一座塔",
                                        level=tool + 1, cost=TOWER_COST[tool], score=score)
                            else:
                                toast = f"击杀不够,攒够 {TOWER_COST[tool]} 再放"; toast_timer = 60
                        else:
                            toast = "这里不能放塔(路上 / 已有塔)"; toast_timer = 60
                    elif on_board and tool == 3:
                        hit_tower = next((t for t in towers if t.c == c and t.r == r), None)
                        if hit_tower:
                            refund = TOWER_COST[hit_tower.level] // 2
                            score += refund
                            towers.remove(hit_tower)
                            toast = f"拆塔,返还 {refund} 杀"
                            click() if _SFX_OK else None
                        elif (c, r) in road_cells:
                            if (c, r) == ENTRANCE or (c, r) == EXIT:
                                toast = "入口 / 出口不能铲"
                            elif can_remove_and_stay_connected((c, r)):
                                road_cells.discard((c, r))
                                toast = "铲掉一段路!"
                                click() if _SFX_OK else None
                            else:
                                toast = "铲了路就断了,不让铲"
                        elif not any(t.c == c and t.r == r for t in towers) \
                             and (c, r) != ENTRANCE and (c, r) != EXIT:
                            if can_stay_connected((c, r)):
                                road_cells.add((c, r))
                                toast = "修好一段路!"
                                click() if _SFX_OK else None
                            else:
                                toast = "这会把路修断,不让修"
                        toast_timer = 60
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and not paused:
                    pass
            if started and not paused and outcome is None:
                round_sec += (30.0 / 1000.0)
                ramp_cur = int(round_sec // RAMP_SEC)
                spawn_timer += 1
                delay_lo = max(10, spawn_rng[0] - ramp_cur * RAMP_FAST)
                delay_hi = max(delay_lo + 6, spawn_rng[1] - ramp_cur * RAMP_FAST)
                if spawn_timer > next_spawn_delay:
                    spawn_timer = 0
                    next_spawn_delay = random.randint(delay_lo, delay_hi)
                    path_px = road_path_px()
                    if path_px:
                        extra = (total_kills // HP_STEP_KILL) * HP_ADD
                        hp2 = base_hp + extra + ramp_cur * RAMP_HP
                        enemies.append(Enemy(path_px, hp2))
                for e in enemies:
                    e.move()
                for t in towers:
                    targets = [e for e in enemies if not e.reached and e.hp > 0
                               and t.in_radius_of_enemy(e)]
                    if not targets:
                        t.timer = 0
                        continue
                    targets.sort(key=lambda e: (-e.idx,
                                                math.hypot(e.x - t.cx, e.y - t.cy)))
                    target = targets[0]
                    t.timer += 1
                    if t.timer >= TOWER_SHOOT_INTERVAL:
                        t.timer = 0
                        bullets.append(Bullet(t.cx, t.cy, target.x, target.y))
                        frac = DAMAGE_FRAC[t.level]
                        dmg = max(1, int(math.ceil(target.max_hp * frac)))
                        target.hp -= dmg
                        observe("敌人被打掉命(依塔档次)", enemy_hp=max(target.hp, 0),
                                max=target.max_hp, level=t.level + 1)
                        if target.hp <= 0:
                            score += 1
                            total_kills += 1
                            observe("敌人血扣到0会消失并＋1击杀", kills=total_kills, score=score)
                            coin() if _SFX_OK else None
                            enemies.remove(target)
                        hit() if _SFX_OK else None
                    t.timer %= TOWER_SHOOT_INTERVAL
                for e in enemies[:]:
                    if e.reached:
                        boss_hp -= 1
                        observe("敌人漏到终点,咬BOSS一口", boss_hp=max(boss_hp, 0))
                        error() if _SFX_OK else None
                        enemies.remove(e)
                observe_each("本关进行时间", second=int(round_sec))
                if boss_hp <= 0:
                    outcome = 'lose'
                    observe("BOSS 被漏倒,本关失败", boss_hp=boss_hp)
                    cooldown = 80
                elif round_sec >= ROUND_SEC:
                    outcome = 'win'
                    observe("坚持满180秒,本关守住了", boss_hp=boss_hp, level=level)
                    win() if _SFX_OK else None
                    cooldown = 80
            board.fill((52, 96, 66))
            if assets:
                board.blit(assets.bg, assets.bg_blit_xy)
            h1 = make_chinese_font(13)
            board.blit(h1.render(f"第{level}关 {COLS}x{ROWS}", True, (255, 224, 90)),
                       (5, 0))
            left_sec = max(0, int(ROUND_SEC - round_sec))
            board.blit(h1.render(f"BOSS {boss_hp}/{BOSS_MAX_HP}  剩{left_sec}s",
                                 True, (255, 255, 255)), (5, 15))
            jf = make_chinese_font(25)
            jtxt = jf.render(f"击杀:{score}", True, (255, 235, 120))
            board.blit(jtxt, (WIDTH - jtxt.get_width() - 30, -3))
            if started and outcome is None:
                pb = pause_rect()
                pygame.draw.rect(board, (120, 120, 120), pb)
                pygame.draw.rect(board, (240, 240, 240), pb, 2)
                txt = "继续" if paused else "暂停"
                pbf = make_chinese_font(12)
                out = pbf.render(txt, True, (250, 250, 250))
                if paused:
                    pygame.draw.rect(board, (60, 150, 60), pb)
                board.blit(out, (pb.centerx - out.get_width() // 2,
                                 pb.centery - out.get_height() // 2))
            for i in [0, 1, 2]:
                pygame.draw.rect(board, (70, 40, 20), tool_rect(i), 2)
            pygame.draw.rect(board, (70, 40, 20), tool_rect(3), 2)
            for i in range(3):
                rect = tool_rect(i)
                if assets:
                    board.blit(assets.tower_card_img[i], rect.topleft)
                else:
                    cols = [(240, 150, 60), (150, 90, 220), (60, 60, 230)]
                    pygame.draw.rect(board, cols[i], rect)
                lbl = make_chinese_font(11).render(f"{TOWER_COST[i]}杀", True, (255, 220, 60))
                board.blit(lbl, (rect.left + 2, rect.bottom - 14))
            if assets and assets.shovel:
                sr = tool_rect(3)
                sw2, sh2 = assets.shovel.get_size()
                board.blit(assets.shovel,
                           (sr.left + (sr.w - sw2) // 2, sr.top + (sr.h - sh2) // 2))
            else:
                sr = tool_rect(3)
                pygame.draw.circle(board, (205, 205, 205),
                                   (sr.centerx, sr.centery), TOOL_CELL // 3)
            pygame.draw.rect(board, (255, 255, 255), tool_rect(tool), 3)
            for r2 in range(ROWS):
                for c2 in range(COLS):
                    px, py2 = cell_px(c2, r2)
                    if (c2, r2) in road_cells:
                        if assets:
                            board.blit(assets.road, (px, py2))
                        else:
                            pygame.draw.rect(board, (205, 205, 205),
                                             (px, py2, CELL, CELL))
            for r2 in range(ROWS):
                for c2 in range(COLS):
                    if (c2, r2) not in road_cells:
                        px, py2 = cell_px(c2, r2)
                        pygame.draw.rect(board, (120, 200, 120),
                                         (px + 2, py2 + 2, CELL - 4, CELL - 4), 1)
            bpx, bpy = cell_px(*EXIT)
            bcx, bcy = bpx + CELL / 2, bpy + CELL / 2
            pygame.draw.circle(board, (255, 205, 90), (int(bcx), int(bcy)), 9, 2)
            pygame.draw.circle(board, (255, 90, 90), (int(bcx), int(bcy)), 5)
            bw_full = CELL - 4
            pygame.draw.rect(board, (90, 40, 40),
                             (bpx + 2, bpy + 2, bw_full, 7))
            bh_ratio = max(0.0, boss_hp / BOSS_MAX_HP)
            pygame.draw.rect(board, (230, 60, 50),
                             (bpx + 2, bpy + 2, bw_full * bh_ratio, 7))
            for e in enemies:
                if assets:
                    img = assets.enemy_dir.get(e.dir) or assets.enemy_dir['right']
                    iw, ih = img.get_size()
                    board.blit(img, (int(e.x - iw / 2), int(e.y - ih / 2)))
                else:
                    pygame.draw.rect(board, (50, 170, 60),
                                     (e.x - (CELL - 12) / 2, e.y - (CELL - 12) / 2,
                                      CELL - 12, CELL - 12))
                bar_w = CELL - 4; bar_h = 4
                bx, by = e.x - bar_w / 2, e.y - CELL / 2 - 6
                pygame.draw.rect(board, (70, 70, 70), (bx, by, bar_w, bar_h))
                rrat = max(0.0, min(1.0, e.hp / e.max_hp))
                pygame.draw.rect(board, (220, 45, 45), (bx, by, bar_w * rrat, bar_h))
            for t in sorted(towers, key=lambda t: (t.r, t.c)):
                if assets:
                    img = assets.tower_body_img[t.level]
                    iw, ih = img.get_size()
                    gx, gy = cell_px(t.c, t.r)
                    top = gy + CELL - ih
                    left = gx + (CELL - iw) / 2
                    board.blit(img, (int(left), int(top)))
                else:
                    cols = [(230, 140, 50), (140, 90, 220), (60, 90, 230)]
                    pygame.draw.rect(board, cols[t.level],
                                     (cell_px(t.c, t.r)[0],
                                      cell_px(t.c, t.r)[1], CELL, CELL))
            for b in bullets:
                pygame.draw.circle(board, (255, 214, 60), (int(b.x), int(b.y)), 5)
            if not started and outcome is None:
                sb = start_rect()
                pygame.draw.rect(board, (60, 160, 90), sb, border_radius=6)
                pygame.draw.rect(board, (240, 255, 240), sb, 2, border_radius=6)
                sb_txt = make_chinese_font(15).render("开始", True, (255, 255, 255))
                board.blit(sb_txt, (sb.centerx - sb_txt.get_width() // 2,
                                    sb.centery - sb_txt.get_height() // 2))
                tf = make_chinese_font(10)
                board.blit(tf.render("[DEV] 数字跳关", True, (255, 226, 120)),
                           (5, BOARD_TOP - 18))
                board.blit(tf.render("F1胜 F2钱 F3怪 F4漏", True, (255, 226, 120)),
                           (5, BOARD_TOP - 6))
            if outcome in ('win', 'lose'):
                txt = ("守住了!下一关!" if outcome == 'win'
                       else "失败:BOSS被漏倒")
                col = (120, 240, 120) if outcome == 'win' else (255, 90, 90)
                of = make_chinese_font(15).render(txt, True, col)
                board.blit(of, ((WIDTH - of.get_width()) // 2, BOARD_TOP + 20))
                sf = make_chinese_font(11).render("空格:重开本关", True, (255, 255, 255))
                board.blit(sf, ((WIDTH - sf.get_width()) // 2, BOARD_TOP + 44))
            pygame.display.flip()
            if outcome:
                cooldown -= 1
                if cooldown <= 0:
                    return outcome
    level = 1
    while True:
        res = play_round(level)
        if res == 'quit' or res is None:
            break
        elif isinstance(res, tuple) and res and res[0] == 'jump':
            level = max(1, min(TOTAL_LEVELS, int(res[1])))
        elif res == 'win':
            level += 1
            if level > TOTAL_LEVELS:
                level = 1
    pygame.quit()
if __name__ == "__main__":
    main()
_sig = "zzxkkjzp · 张正轩 · 2026 科技节作品"