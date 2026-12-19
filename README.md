# Pytodo - a retro search-page to-do list in plain Python

Two versions of the same app, both written in Python:

| Version | Files | How to use it |
|---------|-------|---------------|
| **Website** | `index.html`, `style.css`, `main.py` | open https://rateelmxa-cloud.github.io/pythontodo/ (Python runs in your browser via [PyScript](https://pyscript.net)) |
| **Terminal app** | `todo.py` | `python3 todo.py` |
| **Kitten Run game** | `game.py` | at the bottom of the website: click it, press Space or tap to jump |

A command-line to-do app styled like an early-2000s search homepage (white page,
four-colour logo, search box, blue links, green URLs) with a digital LCD clock and
counter. No installs and no libraries: just Python.

![preview](preview.png)

## Run the terminal version

```bash
python3 todo.py
```

Works in any modern terminal (macOS Terminal, Linux, Windows Terminal). Aim for at least
70 columns wide and 24 rows tall; taller shows the big logo and more results.
Tasks are saved to `tasks.json` next to the script.

## Commands (type them in the search box)

| Type this | What happens |
|-----------|--------------|
| `add buy milk` | add a task |
| `done 2` | mark task 2 as finished |
| `del 3` | delete task 3 |
| `find milk` | search your tasks |
| `clear` | remove all finished tasks |
| `lucky` | "I'm Feeling Lucky": picks a random unfinished task |
| `quit` | exit |
| *(just Enter)* | clear the current search |

Typing anything that isn't a command searches your tasks, like a search engine.

## Python concepts used (in the order they appear in `todo.py`)

1. **Imports** - borrowing tools from the standard library (`json`, `os`, `random`, `re`, `shutil`, `time`, `datetime`)
2. **Constants** - `ALL_CAPS` names that never change
3. **ANSI escape codes** - invisible text commands that colour the terminal
4. **Functions, lists and dictionaries** - `def`, parameters, `return`, saving and loading JSON, `try` / `except`
5. **Building strings** - f-strings and format codes (`{done:02d}`, `{now:%H:%M}`), `zip`, `join`, slicing
6. **List comprehensions** and `sum()` with a generator
7. **Parsing commands** - `.split()`, `.strip()`, `.isdigit()`, chained comparisons (`1 <= n <= len(x)`), `if / elif / else`
8. **The main loop** - `while`, `break`-style quitting, catching Ctrl-C with `try` / `except`
9. **`if __name__ == "__main__"`** - run only when started directly

## Ideas to practice with

- Add due dates and sort by them.
- Add an `edit 2 new text` command.
- Add a "priority" field and show high-priority tasks in red.
- Add a `theme` command that switches between a light and a dark page.
- Split the code into two files (display and logic) and `import` one from the other.

## How the website version works

- `index.html` is the page structure and loads PyScript, which runs Python in the browser.
- `style.css` is the look (old search-page style plus a green digital LCD).
- `main.py` is the program. It is the same ideas as `todo.py`, with these new ones: reacting to
  clicks with `@when`, changing the page with `innerHTML`, `escape()` for safe text,
  `async` / `await` for the ticking clock, and `localStorage` instead of a save file.
- Tasks are saved in your own browser, so they are private to you and don't sync between devices.

## Kitten Run (the game)

An endless runner at the bottom of the website, written in Python (`game.py`).

| Control | What it does |
|---------|--------------|
| `Space` or `Up` (tap the top half on a phone) | jump over yarn balls and boxes |
| `Down` (hold the bottom half on a phone) | duck under flying birds; in the air it makes you fall faster |
| `Sound` button | mute / unmute everything |
| `Meow!` button | play a meow, and switch to the next of 4 cute voices (your pick is saved) |

It speeds up the longer you survive, the kitten meows every 100 points and when it
dodges things, and your high score is saved in your browser.

New Python ideas in `game.py`: **classes** (`class KittenRun`, `class Sound`), pixel art stored as
lists of text, a **game loop** (`requestAnimationFrame`), simple **physics** (gravity and speed),
rectangle **collision detection**, and **sound made from maths** (WebAudio, no sound files: a meow is a buzzy wave whose pitch arcs up and down, with two filters sliding from an "ee" vowel to an "ow").
Everything that changes how the game feels is a constant at the top of the file
(`GRAVITY`, `JUMP_SPEED`, `START_SPEED`, `MAX_SPEED`, ...), so it's a good place to experiment.
