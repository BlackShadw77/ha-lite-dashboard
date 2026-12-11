"""Theme review: the same 11 screens (dashboard, menu, media, queue, timers, group, month, Add event, vacuum areas,
Edit, card editor) in all six themes, plus one sheet per screen with the six side by side (3 on top, 3 below).
Run from the repo root:  python tests/themes.py [theme ...]  (names limit the run to those themes)      Output: tests/out/themes/sheet_<screen>.png (git-ignored)
In Christmas the countdown takes the calendar bubble's place, so month and Add event are not taken there."""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, page, serve, mkstates, HTML
from PIL import Image

OUT = os.path.join(harness.ROOT, 'tests', 'out', 'themes')
os.makedirs(OUT, exist_ok=True)
THEMES = ['dark', 'light', 'map', 'board', 'xmas', 'yard']
if sys.argv[1:]: THEMES = sys.argv[1:]
THUMB_W, THUMB_H = 683, 512

def states():
    all_states = mkstates('cleaning')
    all_states.append({"entity_id": "climate.bed", "state": "off", "attributes": {"friendly_name": "Bedroom AC", "temperature": 21, "current_temperature": 19, "hvac_modes": ["off", "cool", "heat"], "supported_features": 393}})
    return all_states

entity_ids = [e['entity_id'] for e in states()]
cards = {"vacuum.robo": {"size": "wide"}, "climate.ac": {"size": "wide"}, "media_player.lounge": {"size": "wide"},
         "sensor.temp": {"size": "badge"}, "light.lounge_lamp": {"size": "badge", "group": "Tile"}, "cover.blinds": {"group": "Tile"}}

# each screen: the clicks (selectors) and waits (milliseconds) that open it
SCREENS = [
    ('dashboard', []),
    ('menu', ['#menu', 400]),
    ('media', ['#bub .bb[aria-label="Media"]', 800]),
    ('queue', ['#bub .bb[aria-label="Media"]', 800, '#mpl .mqn button:has-text("Queue")', 600]),
    ('timers', ['#bub .bb[aria-label="Timers"]', 400]),
    ('group', ['.gtile:has-text("Tile")', 500]),
    ('month', ['#bub .bb[aria-label="Calendar"]', 500]),
    ('addevent', ['#bub .bb[aria-label="Calendar"]', 500, '#calm_add', 400]),
    ('areas', ['button:has-text("Areas")', 1500]),
    ('edit', ['#menu', '#edit', 700]),
    ('cardeditor', ['#menu', '#edit', 700, '.tile:has-text("Robo")', 1500]),
    ('settings', ['#menu', '#gear', 500, '#cfg_tabs [data-tab=look]', 300]),
]

def open_screen(pg, steps):
    for step in steps:
        if isinstance(step, int): pg.wait_for_timeout(step)
        else: pg.locator(step).first.click(timeout=5000)

with sync_playwright() as p:
    for screen, steps in SCREENS:
        thumbs = []
        for theme in THEMES:
            layout = {'style': 'std', 'theme': theme, 'cal': 'calendar.family', 'calmode': 'head', 'mbPlayers': ['media_player.lounge', 'media_player.tv']}
            storage = {'ha_defhid': '1', 'ha_hidden': dict((e, False) for e in entity_ids), 'ha_cards': cards, 'ha_layout': layout,
                       'ha_groups': ['Living room', 'Tile'], 'ha_gcfg': {'Living room': {'mode': 'box', 'w': 2}, 'Tile': {'mode': 'tile'}}}
            browser, pg, errors = page(p, storage, states=states())
            pg.clock.install(time=datetime.datetime(2026, 12, 4, 10, 0, 0))     # frozen clock: identical pictures run to run
            pg.goto(serve() + HTML); pg.wait_for_timeout(2200)
            try: open_screen(pg, steps)
            except Exception as e: print('could not open', screen, 'in', theme, '-', str(e).split('\n')[0][:100])
            path = os.path.join(OUT, '%s_%s.png' % (screen, theme)); pg.screenshot(path=path)
            if errors: print('SCRIPT ERROR', screen, theme, errors)
            thumbs.append(Image.open(path).resize((THUMB_W, THUMB_H))); browser.close()
        sheet = Image.new('RGB', (THUMB_W * 3, THUMB_H * 2), 'white')
        for i, thumb in enumerate(thumbs): sheet.paste(thumb, ((i % 3) * THUMB_W, (i // 3) * THUMB_H))
        sheet.save(os.path.join(OUT, 'sheet_%s.png' % screen))
    print('theme sheets in', OUT)
