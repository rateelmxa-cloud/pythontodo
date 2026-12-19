"""
game.py - KITTEN RUN, an endless runner you can play at the bottom of the page.

Controls (click the game first):
  SPACE or UP arrow ... jump over yarn balls and boxes
  DOWN arrow ......... duck under flying birds (in the air it makes you fall faster)
  On a phone: tap the TOP half to jump, press and hold the BOTTOM half to duck.

The further you run, the faster it gets - and the kitten meows along the way.

New Python ideas in this file (compared with main.py):
  * CLASSES      - a blueprint that bundles data and the functions that use it
  * Pixel art    - pictures stored as lists of text, one letter per pixel
  * Game loop    - redrawing the screen ~60 times a second with requestAnimationFrame
  * Physics      - gravity, speed and time steps (dt)
  * Sound        - making noises from nothing but maths (WebAudio), no sound files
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
GRAVITY = 2500.0                # how fast the kitten is pulled down (pixels/sec squared)
FAST_FALL = 2.6                 # gravity multiplier while holding DOWN in the air
JUMP_SPEED = 760.0              # how hard the kitten pushes off the ground
START_SPEED = 300.0             # how fast the world scrolls at the start (pixels/sec)
MAX_SPEED = 1050.0              # top speed. Hold on tight!
ACCELERATION = 16.0             # speed gained every second
BIRD_EXTRA = 70.0               # birds fly this much faster than the ground scrolls
BIRD_Y = 105                    # height of flying birds (low enough to hit a standing kitten)
HI_KEY = "pytodo_kitten_hi"     # name used to save the high score in the browser
MUTE_KEY = "pytodo_kitten_muted"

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

KITTEN_DUCK = [      # crouched low to slide under birds
    "..........o.....o.",
    ".........oFo...oFo",
    ".........oFFFFFFFo",
    ".........oFeFFFeFo",
    ".........oFFwpwFFo",
    "...ooooooooFFFFFo.",
    "..oFFsFFsFFFFwwoo.",
    "ooFFFFFFFFFFFwwo..",
    ".oFFoooooooooFFo..",
    "..oFo.......oFFFo.",
]

BIRD_UP = [        # wings up
    "...o.......o...",
    "..oGo.....oGo..",
    ".oGGGo...oGGGo.",
    ".oGGGGoooGGGGo.",
    "yoGGGGGGGGGGGo.",
    "yyoGeGGGGGGGo..",
    ".oGGGGGGGGGGo..",
    "..oooGGGoooo...",
    "......ooo......",
]
BIRD_DOWN = [      # wings down
    "...............",
    "...............",
    "....ooooooo....",
    "yoooGGGGGGGoo..",
    "yyoGeGGGGGGGGo.",
    "yoGGGGGGGGGGGo.",
    ".oGGGGGGGGGGo..",
    "..oGGoGGGoGGo..",
    "..ooo.ooo.ooo..",
]
BIRD_COLOURS = {"o": "#2f3b52", "G": "#7e8ea8", "e": "#ffffff", "y": "#f2a900"}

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
# SOUND. No sound files at all: we MAKE the noises with maths.
#
# A real meow is a VOWEL that glides as the cat's mouth opens and closes:
#   "mmm-EEE - AAA - OOW"
# We copy that in three steps:
#   1. a buzzy wave (a "sawtooth") is the cat's voice box, and its PITCH rises then falls
#   2. two filters ("formants") only let certain pitches through, like a mouth shape
#   3. we slide those filters over time, so the vowel changes from "ee" to "ow"
# Each recipe below is a set of (time, value) keyframes: "at 35% of the way
# through, the pitch should be 900".
# ---------------------------------------------------------------------------
HAPPY_MEOW = {"length": 0.55, "volume": 0.14,
              "pitch": [(0, 430), (0.12, 600), (0.35, 900), (0.7, 770), (1, 520)],
              "f1":    [(0, 330), (0.15, 420), (0.45, 850), (0.75, 680), (1, 420)],
              "f2":    [(0, 2300), (0.2, 2500), (0.5, 1750), (0.8, 1150), (1, 900)],
              "loud":  [(0, 0), (0.06, 0.35), (0.2, 1), (0.7, 0.85), (1, 0)]}
SAD_MEOW = {"length": 1.0, "volume": 0.15,
            "pitch": [(0, 720), (0.25, 830), (0.6, 520), (1, 300)],
            "f1":    [(0, 480), (0.3, 820), (0.7, 620), (1, 380)],
            "f2":    [(0, 2100), (0.3, 1700), (0.7, 1100), (1, 800)],
            "loud":  [(0, 0), (0.08, 1), (0.6, 0.9), (1, 0)]}
TINY_MEW = {"length": 0.24, "volume": 0.43,
            "pitch": [(0, 820), (0.4, 1150), (1, 860)],
            "f1":    [(0, 420), (0.5, 620), (1, 450)],
            "f2":    [(0, 2700), (0.6, 2300), (1, 1800)],
            "loud":  [(0, 0), (0.12, 1), (1, 0)]}
MAKEUP = 4.0        # filters remove a lot of energy, so we turn the volume back up


class Sound:
    def __init__(self):
        self.ctx = None                 # the browser's audio engine (made on first click)
        try:
            self.muted = window.localStorage.getItem(MUTE_KEY) == "1"
        except Exception:
            self.muted = False

    def unlock(self):
        """Browsers only allow sound after the player has clicked or pressed a key,
        so we start the audio engine the first time they do."""
        if self.ctx is None:
            try:
                maker = window.AudioContext or window.webkitAudioContext
                self.ctx = maker.new()
            except Exception:
                self.ctx = False        # no audio available: stay silent, don't crash
        if self.ctx:
            try:
                if self.ctx.state == "suspended":
                    self.ctx.resume()
            except Exception:
                pass

    def toggle(self):
        self.muted = not self.muted
        try:
            window.localStorage.setItem(MUTE_KEY, "1" if self.muted else "0")
        except Exception:
            pass

    @staticmethod
    def automate(param, keyframes, start, length, scale=1.0):
        """Make a setting (pitch, volume...) follow keyframes over time.
        keyframes: [(0, 430), (0.5, 900), (1, 520)] = value at 0%, 50% and 100% of the sound."""
        first_time, first_value = keyframes[0]
        param.setValueAtTime(first_value * scale, start + first_time * length)
        for when_, value in keyframes[1:]:
            param.linearRampToValueAtTime(value * scale, start + when_ * length)

    def jump_sound(self):
        """A bouncy 'boing': a soft triangle wave sliding up then down."""
        if not self.ctx or self.muted:
            return
        try:
            ctx = self.ctx
            start = ctx.currentTime
            osc = ctx.createOscillator()
            osc.type = "triangle"
            self.automate(osc.frequency, [(0, 260), (0.5, 720), (1, 540)], start, 0.16)
            loudness = ctx.createGain()
            self.automate(loudness.gain, [(0, 0), (0.2, 0.2), (1, 0)], start, 0.16)
            osc.connect(loudness)
            loudness.connect(ctx.destination)       # destination = the speakers
            osc.start(start)
            osc.stop(start + 0.2)
        except Exception:
            pass                                    # a sound glitch must never break the game

    def sing(self, recipe, pitch_scale=1.0):
        """Play a meow from one of the recipes above. pitch_scale makes it
        higher (>1) or lower (<1) so no two meows are quite the same."""
        if not self.ctx or self.muted:
            return
        try:
            ctx = self.ctx
            start = ctx.currentTime
            length = recipe["length"]

            voice_box = ctx.createOscillator()              # step 1: the buzzy voice
            voice_box.type = "sawtooth"
            self.automate(voice_box.frequency, recipe["pitch"], start, length, pitch_scale)

            wobble = ctx.createOscillator()                 # a slow wobble = vibrato
            wobble.frequency.value = 6
            wobble_size = ctx.createGain()
            wobble_size.gain.value = 10
            wobble.connect(wobble_size)
            wobble_size.connect(voice_box.frequency)        # wobble gets ADDED to the pitch

            mix = ctx.createGain()
            # step 2 + 3: two "mouth" filters, both sliding over time
            for name, sharpness, share in (("f1", 6, 1.0), ("f2", 10, 0.7)):
                mouth = ctx.createBiquadFilter()
                mouth.type = "bandpass"                     # lets one band of pitches through
                mouth.Q.value = sharpness
                self.automate(mouth.frequency, recipe[name], start, length)
                amount = ctx.createGain()
                amount.gain.value = share
                voice_box.connect(mouth)
                mouth.connect(amount)
                amount.connect(mix)

            chest = ctx.createBiquadFilter()                # a touch of low "body"
            chest.type = "bandpass"
            chest.frequency.value = 500
            chest.Q.value = 0.5
            chest_amount = ctx.createGain()
            chest_amount.gain.value = 0.12
            voice_box.connect(chest)
            chest.connect(chest_amount)
            chest_amount.connect(mix)

            loudness = ctx.createGain()                     # fade in and out
            keyframes = [(t, v * recipe["volume"] * MAKEUP) for t, v in recipe["loud"]]
            self.automate(loudness.gain, keyframes, start, length)
            mix.connect(loudness)
            loudness.connect(ctx.destination)

            voice_box.start(start)
            wobble.start(start)
            voice_box.stop(start + length + 0.05)
            wobble.stop(start + length + 0.05)
        except Exception:
            pass

    # The sounds the game uses:
    def jump(self):
        self.jump_sound()

    def mew(self):          # tiny meow, when you dodge something
        self.sing(TINY_MEW, random.uniform(0.9, 1.15))

    def meow(self):         # happy meow, at the start and every 100 points
        self.sing(HAPPY_MEOW, random.uniform(0.9, 1.12))

    def sad_meow(self):     # game over
        self.sing(SAD_MEOW)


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
            "duck": make_sprite(KITTEN_DUCK, KITTEN_COLOURS),
            "yarn": make_sprite(YARN, YARN_COLOURS),
            "box": make_sprite(BOX, BOX_COLOURS),
            "bigbox": make_sprite(BIG_BOX, BOX_COLOURS),
            "bird_up": make_sprite(BIRD_UP, BIRD_COLOURS),
            "bird_down": make_sprite(BIRD_DOWN, BIRD_COLOURS),
        }
        self.kitten_w = self.sprites["run"]["w"]
        self.kitten_x = 60

        # Scenery: clouds are [x, y, width]; specks are bits of dirt on the ground.
        self.clouds = [[random.randint(0, WIDTH), random.randint(14, 70), random.randint(40, 70)]
                       for _ in range(4)]            # `_` = "I don't need the counter"
        self.specks = [(random.randint(0, WIDTH), random.randint(170, 194), random.randint(2, 8))
                       for _ in range(26)]

        self.hi = self.load_hi()
        self.last_time = None
        self.status = "ready"                         # "ready", "running" or "over"
        self.duck_key = False                         # is the DOWN key held?
        self.duck_ptr = False                         # is the bottom half of the screen held?
        self.reset()
        self.show_scores()

    # ---- starting over ------------------------------------------------
    def reset(self):
        self.feet = float(GROUND)       # y of the kitten's feet (GROUND = standing on the floor)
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
        self.pose = "tuck"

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
        sound.meow()

    @property
    def ducking(self):
        """True while either the DOWN key or the lower screen half is held.
        (@property lets us write game.ducking instead of game.ducking().)"""
        return self.duck_key or self.duck_ptr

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
        # The legs move faster the faster we run.
        self.anim += dt * (self.speed / START_SPEED)
        if self.status != "running":
            return

        # Speed up over time (but never past MAX_SPEED).
        self.elapsed += dt
        self.speed = min(MAX_SPEED, START_SPEED + ACCELERATION * self.elapsed)
        self.distance += self.speed * dt
        score = int(self.distance / 12)
        if score != self.score:
            if score // 100 > self.score // 100:      # crossed 100, 200, 300 ...
                sound.meow()
            self.score = score
            self.show_scores()

        # Jumping. Physics: gravity changes vertical speed, speed changes position.
        on_ground = self.feet >= GROUND
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        if on_ground and self.jump_buffer > 0:
            self.vy = -JUMP_SPEED
            self.jump_buffer = 0.0
            sound.jump()
        pull = GRAVITY * (FAST_FALL if self.ducking else 1.0)   # holding DOWN = fall faster
        self.vy += pull * dt
        self.feet += self.vy * dt
        if self.feet >= GROUND:                       # landed
            self.feet, self.vy = float(GROUND), 0.0

        # Move obstacles left and throw away the ones that left the screen.
        for o in self.obstacles:
            o["x"] -= (self.speed + (BIRD_EXTRA if o["kind"] == "bird" else 0)) * dt
            if not o["passed"] and o["x"] + o["w"] < self.kitten_x:
                o["passed"] = True                    # dodged it!
                if random.random() < 0.15:
                    sound.mew()
        self.obstacles = [o for o in self.obstacles if o["x"] + o["w"] > -10]

        # Time for a new obstacle? The gap grows with speed so it's always fair.
        self.next_spawn -= self.speed * dt
        if self.next_spawn <= 0:
            self.spawn()
            self.next_spawn = self.speed * random.uniform(0.8, 1.4) + 90

        self.pose = self.choose_pose()
        if self.hit():
            self.game_over()

    def spawn(self):
        # Birds only show up once you've warmed up (score > 30).
        kinds = ["yarn", "yarn", "box", "bigbox"]
        if self.score > 30:
            kinds += ["bird", "bird", "bird"]
        kind = random.choice(kinds)

        if kind == "bird":
            sprite = self.sprites["bird_up"]
            self.obstacles.append({"kind": "bird", "w": sprite["w"], "h": sprite["h"],
                                   "x": WIDTH + 20, "y": BIRD_Y,
                                   "pad_top": 4, "pad_bottom": 4, "passed": False})
            return

        sprite = self.sprites[kind]
        # After a while, sometimes send two in a row.
        count = 2 if (self.score > 60 and random.random() < 0.25) else 1
        for i in range(count):
            self.obstacles.append({"kind": kind, "w": sprite["w"], "h": sprite["h"],
                                   "x": WIDTH + 20 + i * (sprite["w"] + 8),
                                   "y": GROUND - sprite["h"],
                                   "pad_top": 5, "pad_bottom": 0, "passed": False})

    def choose_pose(self):
        """Which picture of the kitten to show right now?"""
        in_air = self.feet < GROUND
        if self.status == "running":
            if in_air:
                return "run"                                   # legs stretched while flying
            if self.ducking:
                return "duck"                                  # crouched
            # Standing on the floor: alternate legs every 0.09 "animation seconds".
            return "run" if int(self.anim / 0.09) % 2 == 0 else "tuck"
        if self.status == "ready":
            return "tuck" if int(self.anim / 0.5) % 2 == 0 else "run"   # gentle idle shuffle
        return self.pose                                        # "over": freeze

    def hit(self):
        """Did the kitten bump into anything? We compare rectangles (a box
        around each thing), shrunk a little so near-misses feel fair."""
        kitten_h = self.sprites[self.pose]["h"]
        top_pad = 3 if self.pose == "duck" else 6
        left, right = self.kitten_x + 12, self.kitten_x + self.kitten_w - 8
        top, bottom = self.feet - kitten_h + top_pad, self.feet - 2
        for o in self.obstacles:
            o_left, o_right = o["x"] + 5, o["x"] + o["w"] - 5
            o_top, o_bottom = o["y"] + o["pad_top"], o["y"] + o["h"] - o["pad_bottom"]
            # Two boxes overlap when they overlap BOTH sideways and up-down.
            if left < o_right and right > o_left and top < o_bottom and bottom > o_top:
                return True
        return False

    def game_over(self):
        self.status = "over"
        self.over_timer = 0.0
        if self.score > self.hi:
            self.hi = self.score
            self.save_hi()
        self.show_scores()
        sound.sad_meow()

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
            if o["kind"] == "bird":                                       # flap every 0.12 s
                frame = "bird_up" if int(self.elapsed / 0.12) % 2 == 0 else "bird_down"
                self.stamp(self.sprites[frame], o["x"], o["y"])
            else:
                self.stamp(self.sprites[o["kind"]], o["x"], o["y"])

        if self.status != "running":
            self.pose = self.choose_pose()
        kitten = self.sprites[self.pose]
        self.stamp(kitten, self.kitten_x, self.feet - kitten["h"])        # feet sit on the floor

        if self.status == "ready":
            self.text("KITTEN RUN", 62, 26, "#2a56c6")
            self.text("UP = jump    DOWN = duck", 90, 14, "#777777")
            self.text("click here, then press SPACE or tap to start", 112, 12, "#999999")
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
sound = Sound()
game = KittenRun()

DUCK_KEYS = ("ArrowDown", "s", "S")
JUMP_KEYS = (" ", "ArrowUp", "w", "W")


@when("keydown", "#game-canvas")
def game_on_key(event):
    if event.key in JUMP_KEYS:
        event.preventDefault()              # stop SPACE from scrolling the page
        if not event.repeat:                # ignore the key auto-repeating when held
            sound.unlock()
            game.press()
    elif event.key in DUCK_KEYS:
        event.preventDefault()
        sound.unlock()
        game.duck_key = True


@when("keyup", "#game-canvas")
def game_on_key_up(event):
    if event.key in DUCK_KEYS:
        game.duck_key = False


@when("blur", "#game-canvas")
def game_on_blur(event):
    game.duck_key = False                   # clicked away: let go of everything
    game.duck_ptr = False


@when("pointerdown", "#game-canvas")
def game_on_pointer(event):
    event.preventDefault()
    game.canvas.focus()                     # so the keyboard works after a click
    sound.unlock()
    in_lower_half = event.offsetY > game.canvas.clientHeight * 0.5
    if game.status == "running" and in_lower_half:
        game.duck_ptr = True                # press and hold the bottom half = duck
    else:
        game.press()


def game_on_pointer_up(event):
    game.duck_ptr = False


# The same function can listen for several events: `when(...)(function)` is the
# long way of writing the @when line above a function.
for event_name in ("pointerup", "pointercancel", "pointerleave"):
    when(event_name, "#game-canvas")(game_on_pointer_up)


@when("click", "#mute-btn")
def game_on_mute(event):
    sound.unlock()
    sound.toggle()
    show_sound_label()
    sound.mew()                             # (silent if we just muted)


@when("click", "#meow-btn")
def game_on_meow(event):
    sound.unlock()
    sound.meow()


def show_sound_label():
    document.querySelector("#mute-btn").textContent = "Sound: off" if sound.muted else "Sound: on"


def game_frame(timestamp):
    game.tick(timestamp)
    window.requestAnimationFrame(game_frame_proxy)   # ask for the next frame: that's the loop


# The browser can't call a plain Python function directly; create_proxy wraps it.
game_frame_proxy = create_proxy(game_frame)
show_sound_label()
window.requestAnimationFrame(game_frame_proxy)
