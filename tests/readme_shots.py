"""README screenshots (docs/img): the overview in Standard and Glance, the Light, Parchment and Whiteboard themes, and
Edit mode, with mock data and a frozen clock. Run from the repo root:  python tests/readme_shots.py
Then look at each picture before committing. login.png and media-popup.png are not taken here."""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, page, serve, HTML

OUT = os.path.join(harness.ROOT, 'docs', 'img')
on_page = ['light.bedroom', 'light.kitchen', 'switch.coffee', 'lock.front', 'vacuum.robo', 'scene.movie', 'sensor.temp',
           'light.lounge_lamp', 'cover.blinds', 'climate.ac', 'media_player.lounge']
cards = {'vacuum.robo': {'size': 'wide'}, 'light.lounge_lamp': {'group': 'Living room'}, 'cover.blinds': {'group': 'Living room'},
         'climate.ac': {'group': 'Living room'}, 'media_player.lounge': {'group': 'Living room', 'size': 'wide'}}
pages = [{'name': 'Home', 'icon': 'mdi:home', 'items': ['light.bedroom', 'light.kitchen', 'switch.coffee', 'lock.front', 'vacuum.robo', 'scene.movie', 'sensor.temp',
          {'group': 'Living room', 'mode': 'box', 'w': 2, 'items': ['light.lounge_lamp', 'cover.blinds', 'climate.ac', 'media_player.lounge']}]},
         {'name': 'Lounge', 'icon': 'mdi:sofa', 'items': ['light.lounge_lamp']}]
# picture name: theme, card style, Edit mode
SHOTS = [('overview-standard', 'dark', 'std', False), ('overview-glance', 'dark', 'glance', False), ('theme-light', 'light', 'std', False),
         ('theme-parchment', 'map', 'std', False), ('theme-whiteboard', 'board', 'std', False), ('edit-mode', 'dark', 'std', True)]

with sync_playwright() as p:
    for name, theme, style, editing in SHOTS:
        layout = {'style': style, 'theme': theme, 'cal': True, 'calmode': 'head'}
        storage = {'ha_defhid': '1', 'ha_hidden': dict((e, False) for e in on_page), 'ha_cards': cards, 'ha_layout': layout, 'ha_pages': pages}
        browser, pg, errors = page(p, storage)
        pg.clock.install(time=datetime.datetime(2026, 12, 4, 2, 48, 0))
        pg.goto(serve() + HTML); pg.wait_for_timeout(2200)
        if editing:
            pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
        print(name, errors or 'ok')
        browser.close()
