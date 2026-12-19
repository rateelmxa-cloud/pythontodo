"""
game.py - KITTEN RUN, an endless runner you can play at the bottom of the page.

Press SPACE or the UP arrow (after clicking the game), or just tap, to jump over
yarn balls and boxes. The further you run, the faster it gets.

New Python ideas in this file (compared with main.py):
  * CLASSES      - a blueprint that bundles data and the functions that use it
  * Pixel art    - pictures stored as lists of text, one letter per pixel
  * Game loop    - redrawing the screen ~60 times a second with requestAnimationFrame
  * Physics      - gravity, speed and time steps (dt)
"""

import random

from pyscript import document, window, when
from pyscript.ffi import create_proxy      # lets the browser call our Python function

# ---------------------------------------------------------------------------
# Settings. ALL_CAPS = constants. Tweak these to change how the game feels!
# ---------------------------------------------------------------------------
PIXEL = 3                       # each art "pixel" is drawn 3x3 screen pixels big
WIDTH, HEIGHT = 600, 200        # size of the game screen
GROUND = 160                    # y position of the floor (0 is the TOP of the screen)
GRAVITY = 2200.0                # how fast the kitten is pulled down (pixels/sec squared)
JUMP_SPEED = 720.0              # how hard the kitten pushes off the ground
START_SPEED = 240.0             # how fast the world scrolls at the start (pixels/sec)
MAX_SPEED = 640.0
ACCELERATION = 9.0              # speed gained every second
HI_KEY = "pytodo_kitten_hi"     # name used to save the high score in the browser

# ---------------------------------------------------------------------------
# Pixel art. Each picture is a list of text rows. Each letter is one pixel and
# the PALETTE says which colour a letter means. "." means "leave it empty".
# ---------------------------------------------------------------------------
KITTEN_RUN = [      # legs stretched out (used while jumping and mid-stride)
    "..........o.....o.",
    ".........oFo...oFo",
    ".oo......oFFFFFFFo",
    ".oFo.....oFFFFFFFo",
    ".oFo.....oFeFFFeFo",
    ".oFo.....oFFwpwFFo",
    ".oFo......oFFFFFo.",
    ".oFoooooooooooooo.",
    "..oFFsFFsFFFFFFo..",
    "..oFsFFsFFFFFwwo..",
    "..oFFFFFFFFFFwwo..",
    "..oFFFwwwwwwwwwo..",
    "..oooooooooooooo..",
    "..oFo.........oFo.",
    ".oFFo........oFFFo",
]
KITTEN_TUCK = KITTEN_RUN[:13] + [      # legs tucked under the body
    "....oFo....oFo....",
    "....oFFo...oFFo...",
]
KITTEN_COLOURS = {"o": "#3b2a1e", "F": "#f4a23c", "s": "#c9741f",
                  "w": "#fff3e0", "e": "#1d1d1d", "p": "#ff8fa3"}

YARN = [
    "..ooooo..",
    ".oPPpPPo.",
    "oPPpPPPPo",
    "oPpPPPpPo",
    "oPPPPpPPo",
    "oPpPPPPPo",
    ".oPPPpPo.",
    "..ooooo..",
]
YARN_COLOURS = {"o": "#7a2342", "P": "#ff6f91", "p": "#d63a6a"}

BOX = [
    "ooooooooooo",
    "oBBBBtBBBBo",
    "oBBBBtBBBBo",
    "oBBBBBBBBBo",
    "oBbbBBBbbBo",
    "oBBBBBBBBBo",
    "oBBBBBBBBBo",
    "ooooooooooo",
]
BIG_BOX = BOX[:4] + ["oBBBBBBBBBo", "oBbbBBBbbBo"] + ["oBBBBBBBBBo"] * 4 + ["ooooooooooo"]
BOX_COLOURS = {"o": "#5a3a1a", "B": "#c8924f", "b": "#a8733a", "t": "#ecd9a8"}


def make_sprite(rows, colours):
    """Draw pixel art ONCE onto a hidden mini-canvas so we can stamp it
    onto the screen quickly later. Returns a dictionary describing the sprite."""
    height, width = len(rows), len(rows[0])
    image = document.createElement("canvas")
    image.width, image.height = width * PIXEL, height * PIXEL
    paint = image.getContext("2d")
    # Two loops, one inside the other: go through every row (y), then every
    # letter (x) in that row. enumerate() counts as it goes.
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            if letter != ".":
                paint.fillStyle = colours[letter]
                paint.fillRect(x * PIXEL, y * PIXEL, PIXEL, PIXEL)
    return {"image": image, "w": width * PIXEL, "h": height * PIXEL}


# ---------------------------------------------------------------------------
# The game itself, written as a CLASS.
# A class is a blueprint. `KittenRun()` makes one game from it. Inside, `self`
# means "this game", so self.speed is THIS game's speed.
# ---------------------------------------------------------------------------
class KittenRun:
    def __init__(self):                   # __init__ runs once, when the game is made
        self.canvas = document.querySelector("#game-canvas")
        self.ctx = self.canvas.getContext("2d")       # the "pen" we draw with
        self.ctx.imageSmoothingEnabled = False        # keep pixels sharp

        self.sprites = {
            "run": make_sprite(KITTEN_RUN, KITTEN_COLOURS),
            "tuck": make_sprite(KITTEN_TUCK, KITTEN_COLOURS),
            "yarn": make_sprite(YARN, YARN_COLOURS),
            "box": make_sprite(BOX, BOX_COLOURS),
            "bigbox": make_sprite(BIG_BOX, BOX_COLOURS),
        }
        self.kitten_w = self.sprites["run"]["w"]
        self.kitten_h = self.sprites["run"]["h"]
        self.kitten_x = 60
        self.rest_y = GROUND - self.kitten_h          # kitten's y when standing on the floor

        # Scenery: clouds are [x, y, width]; specks are bits of dirt on the ground.
        self.clouds = [[random.randint(0, WIDTH), random.randint(14, 70), random.randint(40, 70)]
                       for _ in range(4)]            # `_` = "I don't need the counter"
        self.specks = [(random.randint(0, WIDTH), random.randint(170, 194), random.randint(2, 8))
                       for _ in range(26)]

        self.hi = self.load_hi()
        self.last_time = None
        self.status = "ready"                         # "ready", "running" or "over"
        self.reset()
        self.show_scores()

    # ---- starting over ------------------------------------------------
    def reset(self):
        self.y = self.rest_y            # kitten's top edge
        self.vy = 0.0                   # vertical speed (negative = going up)
        self.speed = START_SPEED
        self.distance = 0.0             # how far we've run, in pixels
        self.score = 0
        self.elapsed = 0.0
        self.obstacles = []             # a list of dictionaries, one per obstacle
        self.next_spawn = 520.0         # pixels to run until the next obstacle
        self.jump_buffer = 0.0          # remembers a jump press for a split second
        self.over_timer = 0.0
        self.anim = 0.0                 # timer for the leg animation

    # ---- saving the high score ---------------------------------------
    def load_hi(self):
        try:
            return int(window.localStorage.getItem(HI_KEY) or 0)
        except Exception:
            return 0

    def save_hi(self):
        try:
            window.localStorage.setItem(HI_KEY, str(self.hi))
        except Exception:
            pass

    def show_scores(self):
        """Put the numbers into the green LCD displays on the page."""
        document.querySelector("#score").textContent = f"{self.score:05d}"
        document.querySelector("#hi-score").textContent = f"{self.hi:05d}"

    # ---- controls ------------------------------------------------------
    def press(self):
        """Called when the player presses jump / taps."""
        if self.status == "ready":
            self.start()
        elif self.status == "over":
            if self.over_timer > 0.5:   # short pause so a frantic tap doesn't skip "game over"
                self.start()
        else:
            self.jump_buffer = 0.12     # if we're still in the air, jump the moment we land

    def start(self):
        self.reset()
        self.status = "running"
        self.show_scores()

    # ---- one step of the game ------------------------------------------
    def update(self, dt):
        """Move everything forward by dt seconds."""
        # Clouds drift in every state.
        drift = (self.speed if self.status == "running" else 40) * 0.12
        for cloud in self.clouds:
            cloud[0] -= drift * dt
            if cloud[0] + cloud[2] < 0:               # off the left edge? re-enter on the right
                cloud[0] = WIDTH + random.randint(0, 80)
                cloud[1] = random.randint(14, 70)

        if self.status == "over":
            self.over_timer += dt
            return
        self.anim += dt
        if self.status != "running":
            return

        # Speed up over time (but never past MAX_SPEED).
        self.elapsed += dt
        self.speed = min(MAX_SPEED, START_SPEED + ACCELERATION * self.elapsed)
        self.distance += self.speed * dt
        score = int(self.distance / 12)
        if score != self.score:
            self.score = score
            self.show_scores()

        # Jumping. Physics: gravity changes vertical speed, speed changes position.
        on_ground = self.y >= self.rest_y
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        if on_ground and self.jump_buffer > 0:
            self.vy = -JUMP_SPEED
            self.jump_buffer = 0.0
        self.vy += GRAVITY * dt
        self.y += self.vy * dt
        if self.y >= self.rest_y:                     # landed
            self.y, self.vy = self.rest_y, 0.0

        # Move obstacles left and throw away the ones that left the screen.
        for obstacle in self.obstacles:
            obstacle["x"] -= self.speed * dt
        self.obstacles = [o for o in self.obstacles if o["x"] + o["w"] > -10]

        # Time for a new obstacle? The gap grows with speed so it's always fair.
        self.next_spawn -= self.speed * dt
        if self.next_spawn <= 0:
            self.spawn()
            self.next_spawn = self.speed * random.uniform(0.85, 1.5) + 90

        if self.hit():
            self.game_over()

    def spawn(self):
        kind = random.choice(["yarn", "yarn", "box", "bigbox"])
        sprite = self.sprites[kind]
        # After a while, sometimes send two in a row.
        count = 2 if (self.score > 60 and random.random() < 0.25) else 1
        for i in range(count):
            self.obstacles.append({
                "kind": kind, "w": sprite["w"], "h": sprite["h"],
                "x": WIDTH + 20 + i * (sprite["w"] + 8),
                "y": GROUND - sprite["h"],
            })

    def hit(self):
        """Did the kitten bump into anything? We compare rectangles, shrunk a
        little so near-misses feel fair."""
        left, right = self.kitten_x + 12, self.kitten_x + self.kitten_w - 8
        top, bottom = self.y + 8, self.y + self.kitten_h - 2
        for o in self.obstacles:
            o_left, o_right = o["x"] + 5, o["x"] + o["w"] - 5
            o_top = o["y"] + 5
            if left < o_right and right > o_left and top < GROUND and bottom > o_top:
                return True
        return False

    def game_over(self):
        self.status = "over"
        self.over_timer = 0.0
        if self.score > self.hi:
            self.hi = self.score
            self.save_hi()
        self.show_scores()

    # ---- drawing ------------------------------------------------------
    def rect(self, colour, x, y, w, h):
        self.ctx.fillStyle = colour
        self.ctx.fillRect(round(x), round(y), round(w), round(h))

    def stamp(self, sprite, x, y):
        self.ctx.drawImage(sprite["image"], round(x), round(y))

    def text(self, words, y, size, colour):
        self.ctx.fillStyle = colour
        self.ctx.font = f"bold {size}px 'Courier New', monospace"
        self.ctx.textAlign = "center"
        self.ctx.fillText(words, WIDTH / 2, y)

    def draw(self):
        self.rect("#ffffff", 0, 0, WIDTH, HEIGHT)                       # blank white page

        for x, y, w in self.clouds:                                       # clouds
            self.rect("#eceff3", x, y, w, 8)
            self.rect("#eceff3", x + 8, y - 6, w * 0.5, 6)

        self.rect("#8a8a8a", 0, GROUND, WIDTH, 2)                         # the floor
        for x, y, w in self.specks:                                       # dirt, scrolling
            self.rect("#c4c4c4", (x - self.distance) % WIDTH, y, w, 2)

        for o in self.obstacles:                                          # obstacles
            self.stamp(self.sprites[o["kind"]], o["x"], o["y"])

        # Pick the kitten's picture: stretched legs in the air, otherwise
        # alternate between the two every 0.09 seconds to look like running.
        in_air = self.y < self.rest_y
        if self.status == "running" and not in_air:
            pose = "run" if int(self.anim / 0.09) % 2 == 0 else "tuck"
        elif self.status == "ready":
            pose = "tuck" if int(self.anim / 0.5) % 2 == 0 else "run"    # gentle idle shuffle
        else:
            pose = "run" if in_air else "tuck"
        self.stamp(self.sprites[pose], self.kitten_x, self.y)

        if self.status == "ready":
            self.text("KITTEN RUN", 70, 26, "#2a56c6")
            self.text("click here, then press SPACE or tap to start", 98, 13, "#777777")
        elif self.status == "over":
            self.text("GAME OVER", 70, 26, "#cc2a1f")
            self.text("press SPACE or tap to try again", 98, 13, "#777777")

    # ---- the heartbeat -------------------------------------------------
    def tick(self, timestamp):
        """Called by the browser before every screen refresh (~60 times a second)."""
        if self.last_time is None:
            dt = 0.0
        else:
            dt = min(0.05, (timestamp - self.last_time) / 1000)   # seconds since last frame
        self.last_time = timestamp
        self.update(dt)
        self.draw()


# ---------------------------------------------------------------------------
# Wire up the controls and start the loop.
# ---------------------------------------------------------------------------
game = KittenRun()


@when("keydown", "#game-canvas")
def game_on_key(event):
    if event.key in (" ", "ArrowUp", "w", "W"):
        event.preventDefault()              # stop SPACE from scrolling the page
        if not event.repeat:                # ignore the key auto-repeating when held
            game.press()


@when("pointerdown", "#game-canvas")
def game_on_pointer(event):
    event.preventDefault()
    game.canvas.focus()                     # so the keyboard works after a click
    game.press()


def game_frame(timestamp):
    game.tick(timestamp)
    window.requestAnimationFrame(game_frame_proxy)   # ask for the next frame: that's the loop


# The browser can't call a plain Python function directly; create_proxy wraps it.
game_frame_proxy = create_proxy(game_frame)
window.requestAnimationFrame(game_frame_proxy)
