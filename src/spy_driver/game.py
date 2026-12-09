"""
Spy Hunter.

This a simple version of the classic Spy Hunter game, implemented in Python
using the Pygame library. The player controls a spy car that must navigate
through traffic, avoid obstacles, and eliminate enemy vehicles while
collecting power-ups.

See https://en.wikipedia.org/wiki/Spy_Hunter

Controls: arrow keys to drive, space to shoot, R to restart,
M to mute.
  Red    = enemy, shoot it for points
  Blue   = civilian, don't shoot it
  Black  = obstacle, dodge it
  Green  = power-up, drive over it for an extra life
"""

import random
from array import array
from pathlib import Path

import pygame

WIDTH, HEIGHT = 400, 600
ROAD = pygame.Rect(60, 0, 280, HEIGHT)
SAMPLE_RATE = 22050

SPRITE_SHEET = Path(__file__).parent / "assets" / "sprites.svg"
# name: (x, y, width, height) region of the sprite sheet.
# Keep in sync with the table at the top of sprites.svg.
SPRITES = {
    "player": (0, 0, 30, 50),
    "enemy": (30, 0, 30, 50),
    "civilian": (60, 0, 30, 50),
    "obstacle": (90, 0, 40, 20),
    "powerup": (130, 0, 20, 20),
}

# kind: (color, width, height, speed, spawn weight)
KINDS = {
    "enemy": ((220, 40, 40), 30, 50, 3, 4),
    "civilian": ((40, 100, 230), 30, 50, 2, 3),
    "obstacle": ((20, 20, 20), 40, 20, 5, 2),
    "powerup": ((40, 220, 80), 20, 20, 5, 1),
}


def tone(start, end, seconds, volume=0.3, noise=False):
    """Return samples for a fading square wave (or noise) sweep."""
    count = int(SAMPLE_RATE * seconds)
    samples = array("h")
    phase = 0.0
    level = 1
    for i in range(count):
        progress = i / count
        phase += (start + (end - start) * progress) / SAMPLE_RATE
        if phase >= 1:
            phase %= 1
            level = random.choice((-1, 1))
        if not noise:
            level = 1 if phase < 0.5 else -1
        samples.append(int(32767 * volume * (1 - progress) * level))
    return samples


def make_sound(samples):
    # The mixer may open with more channels than we asked for.
    channels = pygame.mixer.get_init()[2]
    frames = array("h", (v for v in samples for _ in range(channels)))
    return pygame.mixer.Sound(buffer=frames.tobytes())


def make_music():
    """Build an original four bar bass line that loops."""
    bars = (
        (110, 220, 165, 110, 131, 220, 196, 165),
        (110, 220, 165, 110, 131, 220, 196, 165),
        (87, 175, 131, 87, 110, 175, 165, 131),
        (98, 196, 147, 98, 123, 196, 165, 147),
    )
    samples = array("h")
    for bar in bars:
        for note in bar:
            samples += tone(note, note, 0.15, volume=0.12)
    return make_sound(samples)


def make_effects():
    jingle = array("h")
    for note in (523, 659, 784, 1047):
        jingle += tone(note, note, 0.08)
    return {
        "shoot": make_sound(tone(900, 300, 0.1, volume=0.15)),
        "explosion": make_sound(tone(3000, 500, 0.3, noise=True)),
        "crash": make_sound(tone(800, 100, 0.6, volume=0.5, noise=True)),
        "penalty": make_sound(tone(200, 80, 0.4)),
        "powerup": make_sound(jingle),
    }


def load_sprites():
    """Cut the sprite sheet into one surface per sprite name.

    Call after the display is set up, so the images can be converted to the
    window's pixel format.
    """
    sheet = pygame.image.load(SPRITE_SHEET).convert_alpha()
    return {name: sheet.subsurface(area) for name, area in SPRITES.items()}


def new_game():
    return {
        "player": pygame.Rect(WIDTH // 2 - 15, HEIGHT - 80, 30, 50),
        "things": [],  # [kind, rect] pairs
        "bullets": [],
        "score": 0,
        "lives": 3,
        "safe": 0,  # frames of invincibility left after a crash
        "frame": 0,
        "sounds": [],  # names of effects to play this frame
    }


def spawn(game):
    weights = [values[4] for values in KINDS.values()]
    kind = random.choices(list(KINDS), weights=weights)[0]
    _, w, h, _, _ = KINDS[kind]
    rect = pygame.Rect(random.randint(ROAD.left, ROAD.right - w), -h, w, h)
    # Don't spawn on top of something else.
    if rect.collidelist([r for _, r in game["things"]]) == -1:
        game["things"].append([kind, rect])


def crash(game):
    if game["safe"] == 0:
        game["lives"] -= 1
        game["safe"] = 90
        game["sounds"].append("crash")


def update(game, keys):
    game["frame"] += 1
    game["safe"] = max(0, game["safe"] - 1)

    player = game["player"]
    player.x += (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * 5
    player.y += (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * 5
    player.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))
    if player.left < ROAD.left or player.right > ROAD.right:
        crash(game)
        player.clamp_ip(ROAD)

    if game["frame"] % 40 == 0:
        spawn(game)

    for thing in game["things"]:
        thing[1].y += KINDS[thing[0]][3]

    for bullet in game["bullets"][:]:
        bullet.y -= 10
        if bullet.bottom < 0:
            game["bullets"].remove(bullet)
            continue
        for thing in game["things"]:
            kind, rect = thing
            if kind != "powerup" and bullet.colliderect(rect):
                game["bullets"].remove(bullet)
                if kind == "enemy":
                    game["score"] += 100
                    game["sounds"].append("explosion")
                    game["things"].remove(thing)
                elif kind == "civilian":
                    game["score"] -= 200
                    game["sounds"].append("penalty")
                    game["things"].remove(thing)
                break

    for thing in game["things"][:]:
        kind, rect = thing
        if rect.top > HEIGHT:
            game["things"].remove(thing)
        elif rect.colliderect(player):
            if kind == "powerup":
                game["lives"] += 1
                game["sounds"].append("powerup")
            else:
                crash(game)
            game["things"].remove(thing)

    if game["frame"] % 60 == 0:
        game["score"] += 10  # points for surviving


def blit_sprite(window, sprites, name, rect, color):
    """Draw a sprite centred on rect, or a plain rectangle if it's missing."""
    image = sprites.get(name)
    if image is not None:
        window.blit(image, image.get_rect(center=rect.center))
    else:
        pygame.draw.rect(window, color, rect)


def draw(window, font, game, sprites=None):
    sprites = sprites or {}
    window.fill((50, 130, 50))  # grass
    pygame.draw.rect(window, (100, 100, 100), ROAD)
    # Dashed center line, scrolling to give a sense of speed.
    for y in range(game["frame"] * 5 % 60 - 60, HEIGHT, 60):
        pygame.draw.rect(window, (255, 255, 255), (WIDTH // 2 - 3, y, 6, 30))

    for kind, rect in game["things"]:
        blit_sprite(window, sprites, kind, rect, KINDS[kind][0])
    for bullet in game["bullets"]:
        pygame.draw.rect(window, (255, 240, 0), bullet)
    if game["safe"] // 5 % 2 == 0:  # blink while invincible
        blit_sprite(window, sprites, "player", game["player"], (255, 255, 255))

    hud = f"Score: {game['score']}   Lives: {game['lives']}"
    window.blit(font.render(hud, True, (255, 255, 255)), (10, 10))
    if game["lives"] <= 0:
        text = font.render("GAME OVER - press R", True, (255, 255, 0))
        window.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))


def main():
    pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
    pygame.init()
    window = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Spy Hunter")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 32)
    sprites = load_sprites()
    game = new_game()

    # Play silently if there's no audio device.
    effects, music = {}, None
    if pygame.mixer.get_init():
        effects = make_effects()
        music = make_music().play(loops=-1)
    muted = False

    run = True
    while run:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and game["lives"] > 0:
                    player = game["player"]
                    game["bullets"].append(
                        pygame.Rect(player.centerx - 2, player.top - 10, 4, 10)
                    )
                    game["sounds"].append("shoot")
                elif event.key == pygame.K_r:
                    game = new_game()
                elif event.key == pygame.K_m:
                    muted = not muted

        if game["lives"] > 0:
            update(game, pygame.key.get_pressed())

        for name in game["sounds"]:
            if effects and not muted:
                effects[name].play()
        game["sounds"].clear()

        # Music stops when muted or when the game is over.
        if music:
            music.set_volume(0 if muted or game["lives"] <= 0 else 1)

        draw(window, font, game, sprites)
        pygame.display.update()
        clock.tick(60)
    pygame.quit()


if __name__ == "__main__":
    main()
