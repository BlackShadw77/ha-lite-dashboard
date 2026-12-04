"""Screenshot every theme, card style, selector type and main pop-up, for before/after comparison.
   python tests/regress.py OUTDIR [REF_OR_FILE]
   REF_OR_FILE: a git ref (HEAD~1, a tag, a commit) to test the dashboard as it was there, or an html file in the repo root.
   Omit it to test the working copy. Compare two runs with tests/compare.py."""
import sys, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness
from harness import sync_playwright, page, serve, mkstates

outdir = sys.argv[1]; what = sys.argv[2] if len(sys.argv) > 2 else None
fname = harness.HTML
if what:
    fname = what if os.path.exists(os.path.join(harness.ROOT, what)) else harness.git_show(what)
os.makedirs(outdir, exist_ok=True)

def states():
    s = mkstates('cleaning')
    s.append({"entity_id": "climate.bed", "state": "off", "attributes": {"friendly_name": "Bedroom AC", "temperature": 21, "current_temperature": 19, "hvac_modes": ["off", "cool", "heat"], "fan_mode": "low", "fan_modes": ["auto", "low", "high"], "supported_features": 393}})
    s.append({"entity_id": "climate.heat", "state": "heat", "attributes": {"friendly_name": "Study heater", "temperature": 23, "current_temperature": 20, "hvac_action": "heating", "hvac_modes": ["off", "heat"], "supported_features": 1}})
    return s
ids = [e['entity_id'] for e in states()]
n = 0
with sync_playwright() as p:
    def make(theme, style, sel=None, accent=None):
        lay = {'style': style, 'theme': theme, 'cal': 'calendar.family', 'calmode': 'head'}
        if sel: lay['sel'] = sel
        if accent: lay['accent'] = accent
        cards = {"vacuum.robo": {"size": "wide"}, "climate.ac": {"size": "wide"}, "climate.bed": {"size": "wide", "style": "modern"}, "media_player.lounge": {"size": "wide"}}
        ls = {'ha_defhid': '1', 'ha_hidden': dict((e, False) for e in ids), 'ha_cards': cards, 'ha_layout': lay, 'ha_groups': ['Living room'], 'ha_gcfg': {'Living room': {'mode': 'box', 'w': 2}}}
        b, pg, errs = page(p, ls, states=states(), fname=fname)
        pg.clock.install(time=datetime.datetime(2026, 12, 4, 10, 0, 0))     # frozen clock: identical pictures run to run
        pg.goto(serve() + fname); pg.wait_for_timeout(2200)
        if errs: print('SCRIPT ERROR', theme, style, errs)
        return b, pg
    for theme in ['dark', 'light', 'map', 'board']:
        for style in ['std', 'modern', 'glance']:
            for sel in [None, 'btns']:
                if style == 'glance' and sel: continue
                b, pg = make(theme, style, sel); pg.screenshot(path='%s/%s_%s_%s.png' % (outdir, theme, style, sel or 'drop'), full_page=True); b.close(); n += 1
    for accent in ['blue', 'green']:
        b, pg = make('dark', 'std', None, accent); pg.screenshot(path='%s/accent_%s.png' % (outdir, accent), full_page=True); b.close(); n += 1
    for theme in ['dark', 'map']:
        b, pg = make(theme, 'std')
        pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(600); pg.screenshot(path='%s/%s_edit.png' % (outdir, theme), full_page=True)
        pg.locator('.tile:has-text("Robo")').first.click(); pg.wait_for_timeout(1500); pg.screenshot(path='%s/%s_cardeditor.png' % (outdir, theme))
        pg.locator('#c_styling').select_option('1'); pg.screenshot(path='%s/%s_cardeditor_custom.png' % (outdir, theme)); b.close(); n += 3
    for theme in ['dark', 'board']:
        b, pg = make(theme, 'std')
        pg.get_by_role('button', name='Areas').click(); pg.wait_for_timeout(1500); pg.locator('.ach').nth(1).click(); pg.screenshot(path='%s/%s_areas.png' % (outdir, theme)); pg.locator('#vc_close').click()
        pg.get_by_role('button', name='Map').click(); pg.wait_for_timeout(1200); pg.screenshot(path='%s/%s_map.png' % (outdir, theme)); b.close(); n += 2
print('%s: %d screenshots in %s' % (fname, n, outdir))
