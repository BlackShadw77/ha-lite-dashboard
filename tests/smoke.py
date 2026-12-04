"""Quick check after every change: python tests/smoke.py   (optionally DASH_HTML=other-file.html)"""
import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import harness
from harness import sync_playwright, page, open_dashboard, mkstates

SHOW = ['light.kitchen', 'light.lounge_lamp', 'climate.ac', 'vacuum.robo', 'media_player.lounge', 'select.robo_mop_intensity', 'sensor.temp']
failures = []
def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + ((' - ' + str(detail)) if detail and not ok else ''))
    if not ok: failures.append(name)

with sync_playwright() as p:
    for style in ['std', 'modern', 'glance']:
        harness.calls.clear()
        ls = {'ha_defhid': '1', 'ha_hidden': dict((e, False) for e in SHOW), 'ha_cards': {'vacuum.robo': {'size': 'wide'}, 'climate.ac': {'size': 'wide'}},
              'ha_layout': {'style': style, 'cal': False}}
        b, pg, errs = page(p, ls); open_dashboard(pg)
        check('[%s] page loads and draws tiles' % style, pg.locator('.tile').count() >= 5, pg.locator('.tile').count())
        check('[%s] no script errors' % style, not errs, errs)
        if style != 'glance':
            vac = pg.locator('.tile:has-text("Robo")').first
            if style == 'std': vac.get_by_role('button', name='Start').click()
            else: vac.locator('.rb.pri').click()
            pg.wait_for_timeout(300)
            check('[%s] vacuum Start sends vacuum/start' % style, any(c[0] == 'vacuum/start' for c in harness.calls), harness.calls)
            if style == 'std': vac.get_by_role('button', name='Areas').click()
            else: vac.locator('.rb.sm').nth(0).click()
            pg.wait_for_timeout(1500)
            check('[%s] Clean areas pop-up lists areas' % style, pg.locator('.ach').count() >= 5, pg.locator('.ach').count())
            if style == 'std': check('[std] areas show their Home Assistant icons', pg.locator('.ach .mdi-sofa').count() == 1, pg.locator('.ach i').count())
            pg.locator('.ach').nth(0).click(); pg.locator('#vc_b .btn').click(); pg.wait_for_timeout(500)
            check('[%s] clean_area sent with a cleaning_area_id' % style, any(c[0] == 'vacuum/clean_area' and 'cleaning_area_id' in c[1] for c in harness.calls), harness.calls)
        b.close()
    # area registry refused: the names-only template still fills the Clean areas pop-up
    harness.AREA_REGISTRY_WORKS = False
    ls = {'ha_defhid': '1', 'ha_hidden': {'vacuum.robo': False}, 'ha_cards': {'vacuum.robo': {'size': 'wide'}}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('.tile:has-text("Robo")').first.get_by_role('button', name='Areas').click(); pg.wait_for_timeout(1500)
    check('areas load from the template when the area registry is refused', pg.locator('.ach').count() >= 5, pg.locator('#vc_s').text_content())
    b.close(); harness.AREA_REGISTRY_WORKS = True
    # media player controls survive (a duplicate top-level name once removed them)
    ls = {'ha_defhid': '1', 'ha_hidden': {'media_player.lounge': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    check('media player card has transport buttons', pg.locator('.tile:has-text("Lounge speaker") button').count() >= 2, pg.locator('.tile button').count())
    b.close()
print('\n%d failed' % len(failures) if failures else '\nall passed')
sys.exit(1 if failures else 0)
