import pygame
import random
import sys

# ---------- Configuration ----------
CELL_SIZE = 30
COLUMNS = 10
ROWS = 20
SIDE_PANEL = 6  # in cells for next/score area
WIDTH = CELL_SIZE * (COLUMNS + SIDE_PANEL)
HEIGHT = CELL_SIZE * ROWS
FPS = 60

# Colors
BLACK  = (0, 0, 0)
GRAY   = (50, 50, 50)
WHITE  = (255, 255, 255)
COLORS = [
    (0, 240, 240),   # I - cyan
    (0, 0, 240),     # J - blue
    (240, 160, 0),   # L - orange
    (240, 240, 0),   # O - yellow
    (0, 240, 0),     # S - green
    (160, 0, 240),   # T - purple
    (240, 0, 0)      # Z - red
]

# Shapes: each shape is a list of rotations; each rotation is list of (x,y) coords
SHAPES = {
    "I": [[(0,1),(1,1),(2,1),(3,1)], [(2,0),(2,1),(2,2),(2,3)]],
    "J": [[(0,0),(0,1),(1,1),(2,1)], [(1,0),(2,0),(1,1),(1,2)], [(0,1),(1,1),(2,1),(2,2)], [(1,0),(1,1),(0,2),(1,2)]],
    "L": [[(2,0),(0,1),(1,1),(2,1)], [(1,0),(1,1),(1,2),(2,2)], [(0,1),(1,1),(2,1),(0,2)], [(0,0),(1,0),(1,1),(1,2)]],
    "O": [[(1,0),(2,0),(1,1),(2,1)]],
    "S": [[(1,0),(2,0),(0,1),(1,1)], [(1,0),(1,1),(2,1),(2,2)]],
    "T": [[(1,0),(0,1),(1,1),(2,1)], [(1,0),(1,1),(2,1),(1,2)], [(0,1),(1,1),(2,1),(1,2)], [(1,0),(0,1),(1,1),(1,2)]],
    "Z": [[(0,0),(1,0),(1,1),(2,1)], [(2,0),(1,1),(2,1),(1,2)]]
}
SHAPE_KEYS = list(SHAPES.keys())

# Scoring and speed
LINES_PER_LEVEL = 10
SPEEDS = [800 - (level * 50) for level in range(20)]  # ms per drop (decreases with level)

# ---------- Helper functions ----------
def create_grid(locked_positions=None):
    grid = [[BLACK for _ in range(COLUMNS)] for _ in range(ROWS)]
    if locked_positions:
        for (col, row), color in locked_positions.items():
            if 0 <= row < ROWS and 0 <= col < COLUMNS:
                grid[row][col] = color
    return grid

def convert_shape_format(piece):
    positions = []
    shape_matrix = piece.shape[piece.rotation % len(piece.shape)]
    for x, y in shape_matrix:
        positions.append((piece.x + x, piece.y + y))
    return positions

def valid_space(piece, grid):
    accepted = [[(c, r) for c in range(COLUMNS) if grid[r][c] == BLACK] for r in range(ROWS)]
    accepted = [c for row in accepted for c in row]
    for pos in convert_shape_format(piece):
        if pos not in accepted:
            if pos[1] < 0:
                continue
            return False
    return True

def check_lost(locked_positions):
    for (col, row) in locked_positions:
        if row < 1:
            return True
    return False

def clear_rows(grid, locked):
    # check each row if full; remove and shift above rows down
    rows_to_clear = []
    for r in range(ROWS):
        if BLACK not in grid[r]:
            rows_to_clear.append(r)

    # if one or more rows full, remove them from locked and shift
    if rows_to_clear:
        for r in rows_to_clear:
            for c in range(COLUMNS):
                try:
                    del locked[(c, r)]
                except:
                    pass

        # sort rows and shift down
        rows_to_clear.sort()
        for key in sorted(list(locked), key=lambda x: x[1])[::-1]:
            col, row = key
            shift = sum(1 for cleared in rows_to_clear if row < cleared)
            if shift > 0:
                locked[(col, row + shift)] = locked.pop((col, row))

    return len(rows_to_clear)

def get_shape():
    key = random.choice(SHAPE_KEYS)
    color = COLORS[SHAPE_KEYS.index(key)]
    shape = SHAPES[key]
    # normalize shapes so piece origin aligns roughly to middle
    return Piece(3, -2, shape, color)  # start x offset to center

# ---------- Piece Class ----------
class Piece:
    def __init__(self, x, y, shape, color):
        self.x = x
        self.y = y
        self.shape = shape  # list of rotations each as list of coords
        self.color = color
        self.rotation = 0

# ---------- Pygame drawing ----------
def draw_text_middle(surface, text, size, color):
    font = pygame.font.SysFont('comicsans', size, bold=True)
    label = font.render(text, True, color)
    surface.blit(label, (WIDTH // 2 - label.get_width() // 2, HEIGHT // 2 - label.get_height() // 2))

def draw_grid(surface, grid):
    for r in range(ROWS):
        for c in range(COLUMNS):
            pygame.draw.rect(surface, grid[r][c],
                             (c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE), 0)
            pygame.draw.rect(surface, GRAY,
                             (c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE), 1)

def draw_side_panel(surface, next_piece, score, level, lines):
    start_x = COLUMNS * CELL_SIZE + 20
    font = pygame.font.SysFont('comicsans', 24)
    # Next piece
    label = font.render("Next:", True, WHITE)
    surface.blit(label, (start_x, 20))
    if next_piece:
        for x, y in next_piece.shape[next_piece.rotation % len(next_piece.shape)]:
            pygame.draw.rect(surface, next_piece.color, (
                start_x + (x) * CELL_SIZE, 60 + y * CELL_SIZE, CELL_SIZE, CELL_SIZE), 0)
            pygame.draw.rect(surface, GRAY, (
                start_x + (x) * CELL_SIZE, 60 + y * CELL_SIZE, CELL_SIZE, CELL_SIZE), 1)

    # Score & Level
    score_label = font.render(f"Score: {score}", True, WHITE)
    surface.blit(score_label, (start_x, 180))
    level_label = font.render(f"Level: {level}", True, WHITE)
    surface.blit(level_label, (start_x, 210))
    lines_label = font.render(f"Lines: {lines}", True, WHITE)
    surface.blit(lines_label, (start_x, 240))

# ---------- Main Game ----------
def main(win):
    locked_positions = {}  # (x,y):(r,g,b)
    grid = create_grid(locked_positions)

    change_piece = False
    run = True
    current_piece = get_shape()
    next_piece = get_shape()
    clock = pygame.time.Clock()
    fall_time = 0
    fall_speed = 800  # milliseconds per cell drop initial
    level = 0
    score = 0
    lines_cleared = 0
    paused = False

    while run:
        grid = create_grid(locked_positions)
        dt = clock.tick(FPS)
        fall_time += dt

        # Dynamic fall speed based on level
        fall_speed = SPEEDS[min(level, len(SPEEDS)-1)]

        # handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    paused = not paused
                if paused:
                    continue

                if event.key == pygame.K_LEFT:
                    current_piece.x -= 1
                    if not valid_space(current_piece, grid):
                        current_piece.x += 1
                elif event.key == pygame.K_RIGHT:
                    current_piece.x += 1
                    if not valid_space(current_piece, grid):
                        current_piece.x -= 1
                elif event.key == pygame.K_DOWN:
                    current_piece.y += 1
                    if not valid_space(current_piece, grid):
                        current_piece.y -= 1
                elif event.key == pygame.K_UP:
                    current_piece.rotation = (current_piece.rotation + 1) % len(current_piece.shape)
                    if not valid_space(current_piece, grid):
                        current_piece.rotation = (current_piece.rotation - 1) % len(current_piece.shape)
                elif event.key == pygame.K_SPACE:  # hard drop
                    while valid_space(current_piece, grid):
                        current_piece.y += 1
                    current_piece.y -= 1
                    change_piece = True

        if paused:
            win.fill(BLACK)
            draw_text_middle(win, "Paused - Press P to resume", 30, WHITE)
            pygame.display.update()
            continue

        # automatic fall
        if fall_time >= fall_speed:
            fall_time = 0
            current_piece.y += 1
            if not valid_space(current_piece, grid):
                current_piece.y -= 1
                change_piece = True

        # place piece if needed
        for pos in convert_shape_format(current_piece):
            x, y = pos
            if y >= 0:
                grid[y][x] = current_piece.color

        if change_piece:
            # lock piece
            for pos in convert_shape_format(current_piece):
                x, y = pos
                if y >= 0:
                    locked_positions[(x, y)] = current_piece.color
            # spawn next
            current_piece = next_piece
            next_piece = get_shape()
            change_piece = False

            # clear rows and update score
            cleared = clear_rows(grid, locked_positions)
            if cleared > 0:
                # scoring: single=100, double=300, triple=500, tetris=800 (classic)
                scoring = {1:100, 2:300, 3:500, 4:800}
                score += scoring.get(cleared, cleared*200)
                lines_cleared += cleared
                level = lines_cleared // LINES_PER_LEVEL

        # check loss
        if check_lost(locked_positions):
            run = False

        # draw
        win.fill(BLACK)
        draw_grid(win, grid)
        draw_side_panel(win, next_piece, score, level, lines_cleared)

        # draw border between playfield and side panel
        pygame.draw.rect(win, WHITE, (0, 0, COLUMNS * CELL_SIZE, ROWS * CELL_SIZE), 4)

        pygame.display.update()

    # Game over screen
    try:
        pygame.mixer.music.stop()      # stop background music
    except Exception:
        pass

    # play game over sound if available; ignore errors if mixer/file not present
    try:
        game_over_sound = pygame.mixer.Sound("game_over.wav")
        game_over_sound.set_volume(0.7)
        game_over_sound.play()
    except Exception:
        pass

    win.fill(BLACK)
    draw_text_middle(win, "GAME OVER", 60, WHITE)
    small = pygame.font.SysFont('comicsans', 24)
    score_label = small.render(f"Final Score: {score}", True, WHITE)
    win.blit(score_label, (WIDTH // 2 - score_label.get_width() // 2, HEIGHT//2 + 50))
    pygame.display.update()
    pygame.time.delay(2000)
    pygame.quit()
    sys.exit()

def main_menu():

    pygame.mixer.init()
    pygame.mixer.music.load("music.mp3")
    pygame.mixer.music.set_volume(0.5)  # 0.0 to 1.0 volume
    pygame.mixer.music.play(-1)  # -1 means LOOP forever

    pygame.init()
    win = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Tetris - Simple")
    run = True
    clock = pygame.time.Clock()

    while run:
        win.fill(BLACK)
        draw_text_middle(win, "Press Any Key to Start", 40, WHITE)
        pygame.display.update()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                main(win)

        clock.tick(FPS)

if __name__ == "__main__":
    main_menu()