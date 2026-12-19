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
# A cute meow is a little "mew!": HIGH, short and soft. We build one like this:
#   1. a soft wave (a "triangle") is the kitten's voice, and its PITCH swoops up then down
#   2. two filters ("formants") shape it like a tiny mouth, sliding as it opens and closes
#   3. a little wobble (vibrato) makes it sound alive
# Each voice is a recipe of (time, value) keyframes: "at 45% of the way through,
# the pitch should be 1500". Try changing the numbers and listening!
# ---------------------------------------------------------------------------
VOICES = [
    ("Kitten mew", {"wave": "triangle", "length": 0.38, "volume": 0.15, "vib_hz": 7, "vib_depth": 12, "direct": 0.35,
                    "pitch": [(0, 900), (0.18, 1250), (0.45, 1500), (0.75, 1250), (1, 950)],
                    "f1": [(0, 450), (0.3, 700), (0.7, 800), (1, 500)],
                    "f2": [(0, 2800), (0.35, 2400), (0.7, 1900), (1, 1500)],
                    "loud": [(0, 0), (0.08, 0.8), (0.3, 1), (0.75, 0.7), (1, 0)]}),
    ("Squeaky baby", {"wave": "sine", "length": 0.22, "volume": 0.14, "vib_hz": 9, "vib_depth": 10, "direct": 0.4,
                      "pitch": [(0, 1100), (0.3, 1900), (1, 1500)],
                      "f1": [(0, 500), (1, 650)],
                      "f2": [(0, 3200), (1, 2600)],
                      "loud": [(0, 0), (0.1, 1), (0.6, 0.8), (1, 0)]}),
    ("Trill mrrp", {"wave": "triangle", "length": 0.30, "volume": 0.12, "vib_hz": 26, "vib_depth": 70, "direct": 0.35,
                    "pitch": [(0, 650), (0.5, 1000), (1, 1350)],
                    "f1": [(0, 400), (1, 750)],
                    "f2": [(0, 2300), (1, 2000)],
                    "loud": [(0, 0), (0.1, 1), (0.8, 0.9), (1, 0)]}),
    ("Mew-mew", {"wave": "triangle", "length": 0.20, "repeat": 2, "gap": 0.08, "volume": 0.17,
                 "vib_hz": 8, "vib_depth": 10, "direct": 0.35,
                 "pitch": [(0, 1000), (0.4, 1450), (1, 1100)],
                 "f1": [(0, 450), (0.5, 720), (1, 520)],
                 "f2": [(0, 2700), (1, 2100)],
                 "loud": [(0, 0), (0.12, 1), (1, 0)]}),
]
SAD_MEW = {"wave": "triangle", "length": 0.8, "volume": 0.15, "vib_hz": 6, "vib_depth": 14, "direct": 0.35,
           "pitch": [(0, 1300), (0.25, 1500), (0.7, 950), (1, 600)],
           "f1": [(0, 550), (0.3, 750), (0.7, 600), (1, 420)],
           "f2": [(0, 2600), (0.4, 2100), (1, 1400)],
           "loud": [(0, 0), (0.1, 1), (0.6, 0.85), (1, 0)]}
MAKEUP = 4.0        # filters remove a lot of energy, so we turn the volume back up
VOICE_KEY = "pytodo_kitten_voice"


class Sound:
    def __init__(self):
        self.ctx = None                 # the browser's audio engine (made on first click)
        try:
            self.muted = window.localStorage.getItem(MUTE_KEY) == "1"
        except Exception:
            self.muted = False
        try:
            self.voice = int(window.localStorage.getItem(VOICE_KEY) or 0) % len(VOICES)
        except Exception:
            self.voice = 0              # which of the VOICES the kitten uses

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

    def next_voice(self):
        """Switch to the next voice (wrapping around to the first) and remember it."""
        self.voice = (self.voice + 1) % len(VOICES)     # % wraps 4 back round to 0
        try:
            window.localStorage.setItem(VOICE_KEY, str(self.voice))
        except Exception:
            pass

    @property
    def voice_name(self):
        return VOICES[self.voice][0]

    @staticmethod
    def automate(param, keyframes, start, length, scale=1.0):
        """Make a setting (pitch, volume...) follow keyframes over time.
        keyframes: [(0, 900), (0.5, 1500), (1, 950)] = value at 0%, 50% and 100% of the sound."""
        first_time, first_value = keyframes[0]
        param.setValueAtTime(first_value * scale, start + first_time * length)
        for when_, value in keyframes[1:]:
            param.linearRampToValueAtTime(value * scale, start + when_ * length)

    def jump_sound(self):
        """A bouncy little 'boing'."""
        if not self.ctx or self.muted:
            return
        try:
            ctx = self.ctx
            start = ctx.currentTime
            osc = ctx.createOscillator()
            osc.type = "triangle"
            self.automate(osc.frequency, [(0, 420), (0.5, 1000), (1, 760)], start, 0.12)
            loudness = ctx.createGain()
            self.automate(loudness.gain, [(0, 0), (0.2, 0.18), (1, 0)], start, 0.12)
            osc.connect(loudness)
            loudness.connect(ctx.destination)       # destination = the speakers
            osc.start(start)
            osc.stop(start + 0.16)
        except Exception:
            pass                                    # a sound glitch must never break the game

    def sing(self, recipe, pitch_scale=1.0, volume_scale=1.0):
        """Play one meow from a recipe. pitch_scale makes it higher (>1) or lower
        (<1) so no two meows are exactly alike. Recipes with "repeat" play more than once."""
        if not self.ctx or self.muted:
            return
        for i in range(recipe.get("repeat", 1)):
            gap = recipe.get("gap", 0.0)
            self.sing_once(recipe, pitch_scale, volume_scale, i * (recipe["length"] + gap))

    def sing_once(self, recipe, pitch_scale, volume_scale, delay):
        try:
            ctx = self.ctx
            start = ctx.currentTime + delay
            length = recipe["length"]

            voice_box = ctx.createOscillator()              # step 1: the voice
            voice_box.type = recipe["wave"]
            self.automate(voice_box.frequency, recipe["pitch"], start, length, pitch_scale)

            wobble = ctx.createOscillator()                 # a wobble = vibrato
            wobble.frequency.value = recipe["vib_hz"]
            wobble_size = ctx.createGain()
            wobble_size.gain.value = recipe["vib_depth"]
            wobble.connect(wobble_size)
            wobble_size.connect(voice_box.frequency)        # the wobble gets ADDED to the pitch

            mix = ctx.createGain()
            for name, sharpness, share in (("f1", 4, 1.0), ("f2", 6, 0.7)):   # step 2: tiny mouth
                mouth = ctx.createBiquadFilter()
                mouth.type = "bandpass"                     # lets one band of pitches through
                mouth.Q.value = sharpness
                self.automate(mouth.frequency, recipe[name], start, length)
                amount = ctx.createGain()
                amount.gain.value = share
                voice_box.connect(mouth)
                mouth.connect(amount)
                amount.connect(mix)

            clear = ctx.createBiquadFilter()                # keep some of the pure, clear tone
            clear.type = "lowpass"
            clear.frequency.value = 4000
            clear_amount = ctx.createGain()
            clear_amount.gain.value = recipe["direct"]
            voice_box.connect(clear)
            clear.connect(clear_amount)
            clear_amount.connect(mix)

            loudness = ctx.createGain()                     # fade in and out
            volume = recipe["volume"] * MAKEUP * volume_scale
            self.automate(loudness.gain, [(t, v * volume) for t, v in recipe["loud"]], start, length)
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

    def mew(self):          # tiny, quiet mew when you dodge something
        self.sing(VOICES[self.voice][1], random.uniform(0.92, 1.15), 0.6)

    def meow(self):         # at the start and every 100 points
        self.sing(VOICES[self.voice][1], random.uniform(0.95, 1.1))

    def sad_meow(self):     # game over
        self.sing(SAD_MEW)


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
    sound.next_voice()                      # each press = the next voice
    show_voice_label()
    sound.meow()


def show_voice_label():
    number = f"{sound.voice + 1}/{len(VOICES)}"
    document.querySelector("#meow-btn").textContent = f"Meow! {number}"
    document.querySelector("#voice-name").textContent = f"voice {number}: {sound.voice_name}"


def show_sound_label():
    document.querySelector("#mute-btn").textContent = "Sound: off" if sound.muted else "Sound: on"


def game_frame(timestamp):
    game.tick(timestamp)
    window.requestAnimationFrame(game_frame_proxy)   # ask for the next frame: that's the loop


# The browser can't call a plain Python function directly; create_proxy wraps it.
game_frame_proxy = create_proxy(game_frame)
show_sound_label()
show_voice_label()
window.requestAnimationFrame(game_frame_proxy)
