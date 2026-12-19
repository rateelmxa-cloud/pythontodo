"""
todo.py - a to-do list that looks like an early-2000s search page
with a little digital LCD flavour. Plain Python, nothing to install.

Run it with:   python3 todo.py
Best in a terminal at least 70 columns wide and 30 rows tall.
(On Windows use Windows Terminal; the old cmd.exe window can't draw this.)

Read this file top to bottom: each section introduces new ideas.
"""

# ---------------------------------------------------------------------------
# LESSON 1: Imports
# ---------------------------------------------------------------------------
# Python ships with a "standard library": ready-made tools you borrow with
# `import`. `from X import Y` borrows just one piece of X.
import json      # turn Python data into text (and back) so we can save it
import os        # ask the computer things ("does this file exist?")
import random    # pick random things (for the "lucky" button)
import re        # regular expressions: pattern matching in text
import shutil    # we use it to ask how big the terminal window is
import time      # a stopwatch, for the "(0.00 seconds)" joke
from datetime import date, datetime   # today's date and the current time

# ---------------------------------------------------------------------------
# LESSON 2: Constants
# ---------------------------------------------------------------------------
# A variable is a name pointing at a value. ALL_CAPS is a convention that
# means "I never change this" (a constant).
SAVE_FILE = "tasks.json"
WIDTH = 68            # how many characters wide our "web page" is
MARGIN = "   "        # blank space on the left inside the page

# ---------------------------------------------------------------------------
# LESSON 3: Colours with ANSI escape codes
# ---------------------------------------------------------------------------
# Terminals understand secret text sequences that start with the invisible
# "escape" character (written "\033"). For example:
#     "\033[38;5;27m"  means "set the text colour to number 27 of 256"
#     "\033[48;5;255m" means "set the BACKGROUND colour to number 255"
#     "\033[0m"        means "reset everything back to normal"
# We print them just like any other text, and the terminal obeys.

BLUE, RED, YELLOW, GREEN = 27, 160, 214, 34   # the classic four colours
LINK_BLUE, URL_GREEN, GRAY = 26, 28, 245

PAGE_BG = "\033[48;5;255m"            # near-white background
TEXT = "\033[38;5;238m"               # dark grey text
BASE = PAGE_BG + TEXT                 # "the normal look of our page"
RESET = "\033[0m"

# A regular expression that matches those escape sequences, so we can strip
# them out and count only the characters a human can SEE.
ANSI_PATTERN = re.compile(r"\033\[[0-9;]*[A-Za-z]")


def color(text, code):
    """Wrap text in a foreground colour, then go back to normal text colour."""
    return f"\033[38;5;{code}m{text}{TEXT}"


def bold(text):
    return f"\033[1m{text}\033[22m"


def underline(text):
    return f"\033[4m{text}\033[24m"


def strike(text):
    return f"\033[9m{text}\033[29m"


def chip(text, bg, fg):
    """A little coloured badge (used for buttons and the LCD display)."""
    return f"\033[48;5;{bg}m\033[38;5;{fg}m{text}{BASE}"


def visible_len(text):
    """Length of text as seen on screen (colour codes take up no space)."""
    return len(ANSI_PATTERN.sub("", text))


def card_line(content="", center=False):
    """Make one full-width row of the white page, padded with spaces."""
    padding = max(0, WIDTH - visible_len(content))
    if center:
        left = padding // 2
        return BASE + " " * left + content + " " * (padding - left) + RESET
    return BASE + content + " " * padding + RESET


def shorten(text, limit):
    """Cut long text and add an ellipsis. Slicing: text[:5] = first 5 chars."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


# ---------------------------------------------------------------------------
# LESSON 4: Functions, lists and dictionaries, saving to a file
# ---------------------------------------------------------------------------
# A function is a named, reusable chunk of code: define it with `def`,
# run ("call") it later. Our data is a LIST of DICTIONARIES:
#   - a list is an ordered collection:     [a, b, c]
#   - a dictionary holds key/value pairs:  {"title": "Buy milk", "done": False}

def load_tasks():
    """Read tasks from the save file. Return an empty list if there is none."""
    if not os.path.exists(SAVE_FILE):
        return []                     # `return` hands a value back

    with open(SAVE_FILE, "r") as f:   # `with` closes the file for us
        try:
            return json.load(f)
        except json.JSONDecodeError:
            # try/except: if the file is damaged Python raises an error.
            # We catch it instead of crashing.
            return []


def save_tasks(tasks):
    """Write the tasks list to the save file."""
    with open(SAVE_FILE, "w") as f:
        json.dump(tasks, f, indent=2)


def pretty_date(iso_text):
    """'2026-12-19' -> '19 Dec 2026'. Returns '' if the date is missing."""
    try:
        return date.fromisoformat(iso_text).strftime("%d %b %Y")
    except (TypeError, ValueError):   # catch more than one kind of error
        return ""


# ---------------------------------------------------------------------------
# LESSON 5: Building the screen
# ---------------------------------------------------------------------------
# Every function below returns a string (or a list of strings) and prints
# nothing. The main loop does the printing. Keeping "making things" separate
# from "showing things" makes code easier to test and change.

# Pixel font: each letter is 5 rows of text; "█" is a lit pixel. A dictionary
# maps each letter to its list of rows.
FONT = {
    "P": ["████ ", "█   █", "████ ", "█    ", "█    "],
    "y": ["█   █", "█   █", " ████", "    █", " ███ "],
    "t": ["  █  ", "█████", "  █  ", "  █  ", "   ██"],
    "o": [" ███ ", "█   █", "█   █", "█   █", " ███ "],
    "d": ["    █", "    █", " ████", "█   █", " ████"],
}


def logo_rows():
    """The big logo: P y t o d o in the classic blue-red-yellow-blue-green-red."""
    letters = "Pytodo"
    palette = [BLUE, RED, YELLOW, BLUE, GREEN, RED]
    rows = []
    for row_number in range(5):                  # five rows tall
        pieces = [color(FONT[ch][row_number], c) for ch, c in zip(letters, palette)]
        # zip() walks two lists side by side: ("P", BLUE), ("y", RED), ...
        # "  ".join(...) glues the pieces together with two spaces between.
        rows.append("  ".join(pieces))
    return rows


def small_logo():
    """One-line logo, used when the terminal window is too short for the big one."""
    palette = [BLUE, RED, YELLOW, BLUE, GREEN, RED]
    return " ".join(bold(color(ch, c)) for ch, c in zip("Pytodo", palette))


def header_line():
    """Date and a digital LCD clock, pushed to the right-hand side."""
    now = datetime.now()
    # f-string format codes: {now:%H:%M} prints the time as 22:14
    clock = chip(f" {now:%H:%M} ", 234, 46)        # black LCD, green digits
    day = color(now.strftime("%a %d %b %Y").upper(), GRAY)
    right = day + " " + clock + MARGIN
    return " " * (WIDTH - visible_len(right)) + right


def progress_line(tasks):
    """A progress bar plus an LCD-style counter, like  [ 02/05 ]."""
    total = len(tasks)
    # sum() adds up numbers; this form adds 1 for every finished task.
    done = sum(1 for task in tasks if task["done"])
    fraction = done / total if total else 0         # avoid dividing by zero
    filled = round(20 * fraction)
    bar = color("█" * filled, GREEN) + color("░" * (20 - filled), 252)
    counter = chip(f" {done:02d}/{total:02d} ", 234, 46)   # :02d = 2 digits
    return f"{MARGIN}{bar} {counter} {round(fraction * 100)}% done"


def result_rows(matches, page_size):
    """Turn (number, task) pairs into search-result style rows."""
    rows = []
    for number, task in matches[:page_size]:
        title = shorten(task["title"], WIDTH - 22)
        if task["done"]:
            heading = color(strike(title), GRAY) + " " + color("✓ done", GREEN)
        else:
            heading = color(underline(title), LINK_BLUE)

        # .get() reads a dictionary key but returns None (instead of
        # crashing) when the key is missing - handy for older save files.
        added = pretty_date(task.get("created"))
        url = f"pytodo://tasks/{number}"
        if added:
            url += f"  ·  added {added}"

        rows.append(card_line(f"{MARGIN}{number:>2}. {heading}"))
        rows.append(card_line(f"{MARGIN}    {color(url, URL_GREEN)}"))
    return rows


def render(tasks, state):
    """Build the whole screen. Returns (list of lines, row of the search box)."""
    started = time.perf_counter()
    query = state["query"]

    # LESSON 6: list comprehension - build a new list in one line.
    # Read it as: "(number, task) for each numbered task, but only if
    # there is no search OR the search words appear in the title".
    matches = [
        (number, task)
        for number, task in enumerate(tasks, start=1)
        if not query or query.lower() in task["title"].lower()
    ]
    elapsed = time.perf_counter() - started

    # Ask the terminal how tall it is so the page always fits.
    rows_available = shutil.get_terminal_size(fallback=(80, 24)).lines
    compact = rows_available < 32                 # short window? use small logo
    page_size = max(1, min(8, (rows_available - (21 if compact else 28)) // 2))

    inner = WIDTH - 2 * len(MARGIN)               # width inside the margins
    lines = []
    lines.append(card_line())
    lines.append(card_line(header_line()))
    if compact:
        lines.append(card_line(small_logo(), center=True))
    else:
        lines.append(card_line())
        for row in logo_rows():
            lines.append(card_line(row, center=True))
        lines.append(card_line())
        lines.append(card_line(color("Search your tasks. Add new ones. Get things done.", GRAY), center=True))
    lines.append(card_line())

    # The search box. We remember which row has the prompt so main() can
    # put the cursor there.
    lines.append(card_line(MARGIN + color("┌" + "─" * (inner - 2) + "┐", GRAY)))
    prompt_row = len(lines)
    lines.append(card_line(MARGIN + color("│", GRAY) + " " + color("›", BLUE)
                           + " " * (inner - 4) + color("│", GRAY)))
    lines.append(card_line(MARGIN + color("└" + "─" * (inner - 2) + "┘", GRAY)))

    buttons = " ".join(chip(f" {word} ", 253, 238)
                       for word in ["add", "done", "del", "find", "clear", "lucky", "quit"])
    lines.append(card_line(buttons, center=True))
    lines.append(card_line(color("try:  add buy milk  ·  done 2  ·  find milk", GRAY), center=True))
    lines.append(card_line())
    lines.append(card_line(MARGIN + color("━" * inner, BLUE)))

    noun = "task" if len(matches) == 1 else "tasks"
    if query:
        stats = f'Results for "{shorten(query, 30)}" - about {len(matches)} {noun}'
    else:
        stats = f"About {len(matches)} {noun}"
    lines.append(card_line(MARGIN + color(f"{stats} ({elapsed:.2f} seconds)", GRAY)))
    lines.append(card_line())

    if matches:
        lines.extend(result_rows(matches, page_size))
        hidden = len(matches) - page_size
        if hidden > 0:
            lines.append(card_line(MARGIN + color(f"…and {hidden} more. Use find to narrow it down.", GRAY)))
    else:
        lines.append(card_line(MARGIN + "Your search did not match any tasks."))
        lines.append(card_line(MARGIN + color("Suggestions: type  add  and a task to create one.", GRAY)))

    lines.append(card_line())
    lines.append(card_line(progress_line(tasks)))
    if state["message"]:
        lines.append(card_line(MARGIN + color("› " + state["message"], GREEN if state["ok"] else RED)))
    else:
        lines.append(card_line())
    lines.append(card_line())
    footer = f"© {date.today().year} Pytodo  ·  saved to {SAVE_FILE}"
    lines.append(card_line(color(footer, GRAY), center=True))
    lines.append(card_line())
    return lines, prompt_row


# ---------------------------------------------------------------------------
# LESSON 7: Commands
# ---------------------------------------------------------------------------
# Whatever you type is split into a command word and the rest:
#     "add buy milk".split(maxsplit=1)  ->  ["add", "buy milk"]
# `state` is a dictionary shared with render(): it holds the current search
# and the message to show. Dictionaries can be changed inside functions.

def say(state, text, ok=True):
    """Set the message shown under the progress bar. ok=False shows red."""
    state["message"] = text
    state["ok"] = ok


def get_index(rest, tasks, state):
    """Turn the text '2' into list position 1 (lists count from 0).
    Returns None and sets an error message if the text isn't a valid number."""
    if not rest.isdigit():
        say(state, "Give me a task number, like:  done 2", ok=False)
        return None
    number = int(rest)                        # text -> whole number
    if not 1 <= number <= len(tasks):         # chained comparison
        say(state, f"There is no task number {number}.", ok=False)
        return None
    return number - 1


def handle_command(raw, tasks, state):
    """Do what the user typed. Returns False when it's time to quit."""
    parts = raw.strip().split(maxsplit=1)
    if not parts:                             # they just pressed Enter
        state["query"] = None
        say(state, "")
        return True

    word = parts[0].lower()
    rest = parts[1].strip() if len(parts) > 1 else ""

    if word == "add":
        if not rest:
            say(state, "Add what? Try:  add buy milk", ok=False)
        else:
            tasks.append({"title": rest, "done": False,
                          "created": date.today().isoformat()})
            save_tasks(tasks)
            state["query"] = None
            say(state, f"Added: {shorten(rest, 40)}")

    elif word in ("done", "finish"):
        index = get_index(rest, tasks, state)
        if index is not None:
            tasks[index]["done"] = True
            save_tasks(tasks)
            say(state, f"Nice! Finished: {shorten(tasks[index]['title'], 40)}")

    elif word in ("del", "delete", "rm"):
        index = get_index(rest, tasks, state)
        if index is not None:
            removed = tasks.pop(index)        # remove it AND get it back
            save_tasks(tasks)
            say(state, f"Deleted: {shorten(removed['title'], 40)}")

    elif word == "clear":
        remaining = [task for task in tasks if not task["done"]]
        count = len(tasks) - len(remaining)
        tasks[:] = remaining                  # change the SAME list in place
        save_tasks(tasks)
        say(state, f"Cleared {count} finished task(s).")

    elif word == "find":
        state["query"] = rest or None
        say(state, "")

    elif word == "lucky":
        todo = [task for task in tasks if not task["done"]]
        if todo:
            pick = random.choice(todo)
            say(state, f"I'm feeling lucky! Do this one: {shorten(pick['title'], 34)}")
        else:
            say(state, "Nothing left to do. Go outside!")

    elif word in ("quit", "exit", "q"):
        return False

    else:
        # Anything else is treated like a search - just like a search engine.
        state["query"] = raw.strip()
        say(state, "Not a command, so I searched. Press Enter to see everything.")

    return True


# ---------------------------------------------------------------------------
# LESSON 8: The main loop
# ---------------------------------------------------------------------------
# `while` repeats as long as its condition is True. Each trip around:
#   1. draw the screen   2. wait for input   3. act on it

def main():
    if os.name == "nt":
        os.system("")          # a known trick that switches on colours on Windows

    tasks = load_tasks()
    state = {"query": None, "ok": True,
             "message": "Welcome! Type  add  followed by a task to begin."}

    running = True
    while running:
        lines, prompt_row = render(tasks, state)
        print("\033[2J\033[H", end="")              # clear screen, cursor to top
        print("\n".join(lines))

        # Jump the cursor back up into the search box:
        #   "\033[<n>A" = move up n lines,   "\033[8G" = go to column 8
        print(f"\033[{len(lines) - prompt_row}A\033[8G{BASE}", end="", flush=True)

        try:
            raw = input()
        except (EOFError, KeyboardInterrupt):       # Ctrl-D or Ctrl-C
            break
        print(RESET, end="")
        running = handle_command(raw, tasks, state)

    print("\033[2J\033[H" + RESET, end="")
    print(f"Bye! Your tasks are saved in {SAVE_FILE}.")


# ---------------------------------------------------------------------------
# LESSON 9: if __name__ == "__main__"
# ---------------------------------------------------------------------------
# Run directly, Python sets __name__ to "__main__". If another file imports
# this one, __name__ is "todo" instead. This line means: "only start the app
# if I was run directly, not if someone just borrowed my functions."
if __name__ == "__main__":
    main()
