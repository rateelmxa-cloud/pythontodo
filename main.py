"""
main.py - the WEB version of Pytodo. Same idea as todo.py, but this Python
runs inside your browser (thanks to PyScript), and your tasks are saved in the
browser's localStorage instead of a file.

New ideas compared with todo.py are marked NEW.
"""

import asyncio                       # NEW: lets the clock tick without freezing the page
import json
import random
import time
from datetime import date, datetime
from html import escape              # NEW: makes user text safe to put inside HTML

# NEW: `pyscript` is the bridge between Python and the web page.
#   document  = the web page (find elements, change their text)
#   window    = the browser (we use it for localStorage, its built-in notepad)
#   when      = "when this happens to that element, run my function"
from pyscript import document, window, when

STORAGE_KEY = "pytodo_tasks"


# ---------------------------------------------------------------------------
# Saving and loading (localStorage instead of a JSON file)
# ---------------------------------------------------------------------------

def load_tasks():
    try:
        raw = window.localStorage.getItem(STORAGE_KEY)
        return json.loads(raw) if raw else []
    except Exception:                 # broken data or storage blocked: start fresh
        return []


def save_tasks():
    try:
        window.localStorage.setItem(STORAGE_KEY, json.dumps(tasks))
    except Exception:
        pass


tasks = load_tasks()
state = {"query": "", "message": "", "ok": True}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def el(element_id):
    """Find one element on the page by its id."""
    return document.querySelector(f"#{element_id}")


def pretty_date(iso_text):
    try:
        return date.fromisoformat(iso_text).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return ""


def say(text, ok=True):
    state["message"] = text
    state["ok"] = ok


# ---------------------------------------------------------------------------
# Drawing the page. NEW: instead of print(), we build HTML text and put it
# into an element's innerHTML. escape() stops a task like "<b>hi</b>" from
# being treated as real HTML.
# ---------------------------------------------------------------------------

def result_html(number, task):
    title = escape(task["title"])
    added = pretty_date(task.get("created"))
    url = f"pytodo://tasks/{number}" + (f" &middot; added {added}" if added else "")
    done = task["done"]
    css = "title done" if done else "title"
    badge = ' <span class="badge">&#10003; done</span>' if done else ""
    toggle_word = "Mark not done" if done else "Mark done"
    return f"""
    <div class="result">
      <a href="#" class="{css}" data-action="toggle" data-number="{number}">{title}</a>{badge}
      <div class="url">{url}</div>
      <div class="links">
        <a href="#" data-action="toggle" data-number="{number}">{toggle_word}</a> -
        <a href="#" data-action="delete" data-number="{number}">Delete</a>
      </div>
    </div>"""


def render():
    started = time.perf_counter()
    query = state["query"]

    # Same list comprehension as the terminal version.
    matches = [
        (number, task)
        for number, task in enumerate(tasks, start=1)
        if not query or query.lower() in task["title"].lower()
    ]
    elapsed = time.perf_counter() - started

    noun = "task" if len(matches) == 1 else "tasks"
    if query:
        stats = (f'Results for <b>{escape(query)}</b> - about {len(matches)} {noun} '
                 f'({elapsed:.2f} seconds) &nbsp;<a href="#" data-action="show-all">Show all</a>')
    else:
        stats = f"About {len(matches)} {noun} ({elapsed:.2f} seconds)"
    el("stats").innerHTML = stats

    if matches:
        el("results").innerHTML = "".join(result_html(n, t) for n, t in matches)
    elif tasks:
        el("results").innerHTML = ('<p class="empty">Your search did not match any tasks.</p>'
                                   '<p class="hint">Suggestions: make sure all words are spelled correctly, '
                                   'or try fewer keywords.</p>')
    else:
        el("results").innerHTML = ('<p class="empty">No tasks yet.</p>'
                                   '<p class="hint">Type something in the box and press <b>Add Task</b>.</p>')

    # Progress bar and the digital counter.
    total = len(tasks)
    done = sum(1 for task in tasks if task["done"])
    percent = round(100 * done / total) if total else 0
    el("fill").style.width = f"{percent}%"
    el("counter").textContent = f"{done:02d}/{total:02d}"
    el("percent").textContent = f"{percent}% done"

    message = el("message")
    message.textContent = state["message"]          # textContent is always safe
    message.className = "ok" if state["ok"] else "err"


# ---------------------------------------------------------------------------
# Reacting to clicks. NEW: @when("click", "#add-btn") means "when the element
# with id add-btn is clicked, run the function underneath".
# ---------------------------------------------------------------------------

def add_task():
    box = el("box")
    title = box.value.strip()
    if not title:
        say("Type a task in the box first.", ok=False)
    else:
        tasks.append({"title": title, "done": False,
                      "created": date.today().isoformat()})
        save_tasks()
        box.value = ""
        state["query"] = ""
        say(f"Added: {title}")
    render()


@when("click", "#add-btn")
def on_add_click(event):
    add_task()


@when("keydown", "#box")
def on_key(event):
    if event.key == "Enter":
        add_task()


@when("click", "#find-btn")
def on_find_click(event):
    state["query"] = el("box").value.strip()
    say("")
    render()


@when("click", "#lucky-btn")
def on_lucky_click(event):
    todo = [task for task in tasks if not task["done"]]
    if todo:
        say(f"I'm feeling lucky! Do this one: {random.choice(todo)['title']}")
    else:
        say("Nothing left to do. Go outside!")
    render()


@when("click", "#clear-btn")
def on_clear_click(event):
    remaining = [task for task in tasks if not task["done"]]
    count = len(tasks) - len(remaining)
    tasks[:] = remaining
    save_tasks()
    say(f"Cleared {count} finished task(s).")
    render()


# One handler watches the whole results area. That's called "event delegation":
# instead of wiring up every link, we ask "which link was clicked?" afterwards.
@when("click", "#app")
def on_app_click(event):
    link = event.target.closest("[data-action]")
    try:
        action = link.getAttribute("data-action")
    except AttributeError:
        # They clicked something that isn't one of our links. The browser then
        # hands back "null" (not Python's None), so we can't test `link is None`;
        # asking it for an attribute and catching the error works for both.
        return
    event.preventDefault()            # stop the browser jumping to "#"

    if action == "show-all":
        state["query"] = ""
        say("")
    else:
        index = int(link.getAttribute("data-number")) - 1
        if 0 <= index < len(tasks):
            if action == "toggle":
                tasks[index]["done"] = not tasks[index]["done"]   # flip True/False
                say("")
            elif action == "delete":
                removed = tasks.pop(index)
                say(f"Deleted: {removed['title']}")
            save_tasks()
    render()


# ---------------------------------------------------------------------------
# The digital clock. NEW: `async def` + `await` let one function wait (here,
# one second) without freezing everything else on the page.
# ---------------------------------------------------------------------------

async def tick():
    while True:
        now = datetime.now()
        el("clock").textContent = now.strftime("%H:%M:%S")
        el("date").textContent = now.strftime("%a %d %b %Y").upper()
        await asyncio.sleep(1)


# ---------------------------------------------------------------------------
# Start up
# ---------------------------------------------------------------------------

el("year").textContent = str(date.today().year)
say("Welcome! Type a task and press Enter." if not tasks else "")
render()
el("loading").style.display = "none"
asyncio.ensure_future(tick())
