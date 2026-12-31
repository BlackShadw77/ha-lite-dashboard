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

def page_cards(page):
    """every card id on a stored page (badges, then each column's groups), in order"""
    out = list(page.get('badges', []))
    def walk(items):
        for item in items:
            if isinstance(item, str): out.append(item)
            elif isinstance(item, dict): walk(item.get('items', []))
    for column in page.get('columns', []): walk(column.get('items', []))
    return out

def find_group(page, name):
    """a group anywhere on a stored page, nested ones too"""
    found = []
    def walk(items):
        for item in items:
            if isinstance(item, dict):
                if item.get('group') == name: found.append(item)
                walk(item.get('items', []))
    for column in page.get('columns', []): walk(column.get('items', []))
    return found[0] if found else None

with sync_playwright() as p:
    for style in ['std', 'modern', 'glance']:
        harness.calls.clear()
        ls = {'ha_defhid': '1', 'ha_hidden': dict((e, False) for e in SHOW), 'ha_cards': {'vacuum.robo': {'size': 'wide'}, 'climate.ac': {'size': 'wide'}},
              'ha_layout': {'style': style, 'cal': False}}
        b, pg, errs = page(p, ls); open_dashboard(pg)
        check('[%s] page loads and draws tiles' % style, pg.locator('.tile').count() >= 5, pg.locator('.tile').count())
        check('[%s] no script errors' % style, not errs, errs)
        robo_text = pg.locator('.tile:has-text("Robo")').first.text_content()
        if style != 'glance': check('[%s] vacuum shows battery and current room' % style, '85%' in robo_text and 'Kitchen' in robo_text, robo_text)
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
    # Christmas: asked once on 1 December, theme switches on, countdown on the clock line; asked to switch off in January
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': True, 'theme': 'light'}, 'ha_xmas': {}}
    b, pg, errs = page(p, ls); pg.clock.install(time='2026-12-01T09:00:00'); open_dashboard(pg); pg.wait_for_timeout(500)
    check('December asks about the Christmas theme', pg.locator('#xm').is_visible())
    pg.locator('#xm_yes').click(); pg.wait_for_timeout(300)
    check('Switch on applies the Christmas theme', 'xmas' in (pg.evaluate('document.documentElement.className')), pg.evaluate('document.documentElement.className'))
    check('countdown tile replaces the calendar bubble', pg.locator('#bub .xflip').count() == 1 and '24' in pg.locator('#bub .xflip').text_content() and pg.locator('#bub .bb[aria-label="Calendar"]').count() == 0, pg.locator('#bub').inner_html())
    check('no countdown on the clock line while bubbles show', 'Christmas' not in pg.locator('#date').text_content(), pg.locator('#date').text_content())
    pg.locator('#bub .xflip').click(); pg.wait_for_timeout(300)
    check('countdown tile opens the calendar', pg.locator('#calm').is_visible()); pg.locator('#calm_close').click()
    pg.evaluate("var L = JSON.parse(localStorage.getItem('ha_layout')); L.bside = 'off'; localStorage.setItem('ha_layout', JSON.stringify(L));"); pg.reload(); open_dashboard(pg); pg.wait_for_timeout(500)
    check('with bubbles hidden the countdown is a line under the date', "24 days \u2019til Christmas" in pg.locator('#date').text_content(), pg.locator('#date').text_content())
    check('no countdown tile when bubbles are hidden', pg.locator('#bub .xflip').count() == 0)
    pg.reload(); open_dashboard(pg); pg.wait_for_timeout(500)
    check('December question asked only once', not pg.locator('#xm').is_visible())
    pg.clock.set_system_time('2027-01-01T09:00:00'); pg.reload(); open_dashboard(pg); pg.wait_for_timeout(500)
    check('January asks to switch the theme off', pg.locator('#xm').is_visible())
    pg.locator('#xm_yes').click(); pg.wait_for_timeout(300)
    check('Switch off goes back to the previous theme', pg.evaluate('document.documentElement.className').split(' ')[0] == 'light', pg.evaluate('document.documentElement.className'))
    check('no script errors with the Christmas theme', not errs, errs)
    b.close()
    # calendar bubble opens the month; Add event sends calendar.create_event
    harness.calls.clear()
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': True}}
    b, pg, errs = page(p, ls); open_dashboard(pg); pg.wait_for_timeout(800)
    pg.locator('#bub .bb[aria-label="Calendar"]').click(); pg.wait_for_timeout(300)
    check('calendar bubble opens the month pop-up', pg.locator('#calm').is_visible())
    pg.locator('#calm_add').click()
    pg.locator('#cae_save').click()
    check('Add event asks for a title', 'title' in pg.locator('#cae_msg').text_content())
    pg.fill('#cae_title', 'Dentist'); pg.fill('#cae_start', '10:00'); pg.fill('#cae_end', '11:00'); pg.locator('#cae_save').click(); pg.wait_for_timeout(500)
    sent = [(c[0], json.loads(c[1])) for c in harness.calls if c[0] == 'calendar/create_event']
    check('Add event sends calendar.create_event', sent and sent[0][1].get('summary') == 'Dentist' and sent[0][1].get('start_date_time', '').endswith('10:00:00'), harness.calls)
    check('Add event pop-up closes after saving', not pg.locator('#cae').is_visible())
    pg.locator('#calm_add').click(); pg.fill('#cae_title', 'Holiday'); pg.select_option('#cae_allday', '1'); pg.locator('#cae_save').click(); pg.wait_for_timeout(500)
    sent = [(c[0], json.loads(c[1])) for c in harness.calls if c[0] == 'calendar/create_event']
    check('all-day event ends the next day', len(sent) == 2 and sent[1][1].get('start_date') and sent[1][1].get('end_date') > sent[1][1].get('start_date'), sent)
    check('no script errors with Add event', not errs, errs)
    b.close()
    # area registry refused: the names-only template still fills the Clean areas pop-up
    harness.AREA_REGISTRY_WORKS = False
    ls = {'ha_defhid': '1', 'ha_hidden': {'vacuum.robo': False}, 'ha_cards': {'vacuum.robo': {'size': 'wide'}}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('.tile:has-text("Robo")').first.get_by_role('button', name='Areas').click(); pg.wait_for_timeout(1500)
    check('areas load from the template when the area registry is refused', pg.locator('.ach').count() >= 5, pg.locator('#vc_s').text_content())
    b.close(); harness.AREA_REGISTRY_WORKS = True
    # layouts saved in Home Assistant: save, overwrite (two taps), load (two taps), delete (two taps)
    harness.USER_DATA.clear()
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'theme': 'dark'}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.locator('#setbtn').click(); pg.locator('#cfg_tabs [data-tab=bk]').click(); pg.wait_for_timeout(800)
    check('saved layouts list loads', 'Nothing saved yet' in pg.locator('#hcfg_list').text_content(), pg.locator('#hcfg_msg').text_content())
    pg.fill('#hcfg_name', 'iPad landscape'); pg.click('#hcfg_save'); pg.wait_for_timeout(800)
    saved = (harness.USER_DATA.get('ha_lite_dashboard') or {}).get('configs', {}).get('iPad landscape')
    check('Save stores the layout in Home Assistant', bool(saved) and saved['data']['layout']['theme'] == 'dark', harness.USER_DATA)
    check('saved layout holds no login', 'ha_token' not in json.dumps(harness.USER_DATA) and '"token"' not in json.dumps(harness.USER_DATA))
    check('saved layout is listed', pg.locator('.hcfg_row').count() == 1, pg.locator('#hcfg_list').text_content())
    first_time = saved['saved'] if saved else 0
    pg.wait_for_timeout(20); pg.click('#hcfg_save'); pg.wait_for_timeout(500)
    check('Save over an existing name asks first', pg.locator('#hcfg_save').text_content() == 'Tap again to overwrite' and harness.USER_DATA['ha_lite_dashboard']['configs']['iPad landscape']['saved'] == first_time)
    pg.click('#hcfg_save'); pg.wait_for_timeout(800)
    check('second tap overwrites', harness.USER_DATA['ha_lite_dashboard']['configs']['iPad landscape']['saved'] != first_time)
    pg.evaluate("localStorage.setItem('ha_layout', JSON.stringify({style:'std', cal:false, theme:'light'}))"); pg.reload(); pg.wait_for_timeout(2000)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.locator('#setbtn').click(); pg.locator('#cfg_tabs [data-tab=bk]').click(); pg.wait_for_timeout(800)
    load = pg.locator('.hcfg_row').first.get_by_role('button', name='Load'); load.click(); pg.wait_for_timeout(300)
    check('Load asks first', 'light' in (pg.evaluate("document.documentElement.className") or ''))
    pg.locator('.hcfg_row').first.locator('button').first.click(); pg.wait_for_timeout(800)
    check('second tap on Load applies the saved layout', 'light' not in (pg.evaluate("document.documentElement.className") or ''), pg.evaluate("document.documentElement.className"))
    delete = pg.locator('.hcfg_row').first.get_by_role('button', name='Delete'); delete.click(); pg.wait_for_timeout(300)
    check('Delete asks first', 'iPad landscape' in harness.USER_DATA['ha_lite_dashboard']['configs'])
    pg.locator('.hcfg_row').first.locator('button').nth(1).click(); pg.wait_for_timeout(800)
    check('second tap on Delete removes it', 'iPad landscape' not in harness.USER_DATA['ha_lite_dashboard']['configs'] and 'Nothing saved yet' in pg.locator('#hcfg_list').text_content())
    check('no script errors with saved layouts', not errs, errs)
    b.close()
    # media player controls survive (a duplicate top-level name once removed them)
    ls = {'ha_defhid': '1', 'ha_hidden': {'media_player.lounge': False}, 'ha_cards': {'media_player.lounge': {'size': '2x1'}}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    check('media player card has transport buttons', pg.locator('.tile.mcard button').count() >= 3, pg.locator('.tile button').count())
    b.close()
    # media pop-up: opened from the bubble, cover art, progress, shuffle and repeat
    harness.calls.clear()
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge', 'media_player.tv']}}
    b, pg, errs = page(p, ls); open_dashboard(pg); pg.wait_for_timeout(500)
    pg.locator('#bub .bb[aria-label="Media"]').click(); pg.wait_for_timeout(800)
    check('media pop-up shows the playing player with cover art', pg.locator('#mpl .mpx-art img').count() == 1 and 'Golden Hour' in pg.locator('#mpl .mpx-title').text_content())
    check('media pop-up has a tab per player', pg.locator('#mpl_tabs .tab').count() == 2, pg.locator('#mpl_tabs').text_content())
    check('progress bar is filled', pg.locator('#mpl .mpx-fill').evaluate('n => parseFloat(n.style.width)') > 0)
    check('no cover-art tint', pg.locator('#mpl_box').evaluate('n => n.style.background') == '')
    pg.locator('#mpl [aria-label="Shuffle is off"]').click(); pg.wait_for_timeout(300)
    check('shuffle button sends shuffle_set', any(c[0] == 'media_player/shuffle_set' and json.loads(c[1]).get('shuffle') is True for c in harness.calls), harness.calls)
    pg.locator('#mpl [aria-label="Repeat: off"]').click(); pg.wait_for_timeout(300)
    check('repeat button sends repeat_set all', any(c[0] == 'media_player/repeat_set' and json.loads(c[1]).get('repeat') == 'all' for c in harness.calls), harness.calls)
    pg.wait_for_timeout(500)
    check('Music Assistant player gets a Search button', pg.locator('#mpl .mpx-more .btn[aria-label="Search"]').count() == 1)
    pg.locator('#mpl .mpx-more .btn[aria-label="Search"]').click(); pg.fill('#ms_q', 'kacey'); pg.locator('#ms_go').click(); pg.wait_for_timeout(500)
    sent = [json.loads(c[1]) for c in harness.calls if c[0].startswith('music_assistant/search')]
    check('search asks Music Assistant beyond the library', sent and sent[0].get('library_only') is False and sent[0].get('config_entry_id') == 'mass_entry_1', sent)
    check('search lists songs, artists and radio', pg.locator('#ms_l .mbr').count() == 4, pg.locator('#ms_l').text_content())
    pg.locator('#ms_l .mbr').nth(0).locator('.mbp.go').click(); pg.wait_for_timeout(300)
    sent = [json.loads(c[1]) for c in harness.calls if c[0] == 'music_assistant/play_media']
    check('Play sends music_assistant.play_media', sent and sent[0].get('media_id') == 'spotify://track/1' and sent[0].get('enqueue') == 'play', sent)
    pg.locator('#ms_close').click()
    pg.locator('#mpl .mqn button:has-text("Queue")').click(); pg.wait_for_timeout(500)
    check('queue pop-up lists the queue', pg.locator('#mq_list .mqi').count() == 3, pg.locator('#mq_list').text_content())
    pg.locator('#mq_clear').click(); pg.wait_for_timeout(200)
    check('Clear queue asks first', not any(c[0] == 'media_player/clear_playlist' for c in harness.calls) and 'Tap again' in pg.locator('#mq_clear').text_content())
    pg.locator('#mq_clear').click(); pg.wait_for_timeout(300)
    check('second tap sends media_player.clear_playlist', any(c[0] == 'media_player/clear_playlist' and json.loads(c[1]).get('entity_id') == 'media_player.lounge' for c in harness.calls), harness.calls)
    pg.locator('#mq_close').click(); pg.locator('#mpl_tabs .tab').nth(1).click(); pg.wait_for_timeout(500)
    check('other players get no Search button', pg.locator('#mpl .mpx-more .btn[aria-label="Search"]').count() == 0)
    check('no script errors in the media pop-up', not errs, errs)
    b.close()
    # timers on this device (no helpers picked): bubble, pop-up, start, pause, resume, two-tap cancel, and the done pop-up
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    check('timer bubble shows', pg.locator('#bub .bb[aria-label="Timers"]').count() == 1)
    pg.locator('#bub .bb[aria-label="Timers"]').click(); pg.wait_for_timeout(300)
    def wheel(part): return pg.locator('#timers_wheel_%s .sel' % part).text_content()
    check('the wheels open at 5 minutes', (wheel('hours'), wheel('minutes'), wheel('seconds')) == ('00', '05', '00'))
    pg.locator('#timers_quick .btn:has-text("15 min")').click(); pg.wait_for_timeout(300)
    check('a preset turns the wheels', wheel('minutes') == '15' and pg.locator('#timers_wheel_minutes').evaluate('w => w.scrollTop') == 15 * 40)
    pg.locator('#timers_wheel_minutes [data-value="0"]').click(); pg.wait_for_timeout(300)
    check('Start is greyed out under 10 seconds', pg.locator('#timers_start').is_disabled())
    pg.locator('#timers_wheel_seconds [data-value="10"]').click(); pg.wait_for_timeout(300)
    check('Start is back at 10 seconds', not pg.locator('#timers_start').is_disabled())
    pg.locator('#timers_wheel_minutes [data-value="15"]').click(); pg.wait_for_timeout(300)
    pg.locator('#timers_wheel_seconds').evaluate('w => { w.scrollTop = 12 * 40 + 13; }'); pg.wait_for_timeout(400)
    check('a scrolled wheel snaps to a row and reads it', wheel('seconds') == '12' and pg.locator('#timers_wheel_seconds').evaluate('w => w.scrollTop') == 12 * 40)
    pg.locator('#timers_start').click(); pg.wait_for_timeout(1300)
    check('a running timer is listed', pg.locator('#timers_running .timers-row').count() == 1)
    check('the bubble becomes a pill with the time', pg.locator('#bub .timers-pill-time').text_content() in ('15:11', '15:10'), pg.locator('#bub').text_content())
    pg.locator('#timers_running .btn:has-text("Pause")').click(); pg.wait_for_timeout(200)
    check('Pause pauses it', pg.locator('#timers_running .timers-row.paused').count() == 1)
    pg.locator('#timers_running .btn:has-text("Resume")').click(); pg.wait_for_timeout(200)
    pg.locator('#timers_running .btn:has-text("Cancel")').click(); pg.wait_for_timeout(200)
    check('Cancel asks first', pg.locator('#timers_running .timers-row').count() == 1 and pg.locator('#timers_running .btn.armed').count() == 1)
    pg.locator('#timers_running .btn.armed').click(); pg.wait_for_timeout(300)
    check('second tap cancels it', pg.locator('#timers_running .timers-row').count() == 0 and pg.locator('#bub .timers-pill').count() == 0)
    pg.locator('#timers_close').click()
    pg.evaluate("localStorage.setItem('ha_timers_local', JSON.stringify([{state: 'active', endsAt: Date.now() + 1500}])); location.reload()"); pg.wait_for_timeout(4000)
    check('a finished timer shows the done pop-up', pg.locator('#timers_done').is_visible() and 'Timer 1 finished' in pg.locator('#timers_done_list').text_content())
    check('no script errors with timers on this device', not errs, errs)
    b.close()
    # a finished timer started with "Play on" ticked: the chime as a Music Assistant announcement, or a spoken message
    for sound, service in (('chime', 'music_assistant/play_announcement'), ('speech', 'tts/speak')):
        harness.calls.clear()
        ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'timerSpeaker': 'media_player.lounge', 'timerSound': sound}}
        b, pg, errs = page(p, ls); open_dashboard(pg)
        pg.locator('#bub .bb[aria-label="Timers"]').click(); pg.wait_for_timeout(300)
        check('[%s] the pop-up offers the speaker' % sound, pg.locator('#timers_speaker_wrap').is_visible() and 'Lounge speaker' in pg.locator('#timers_speaker_wrap').text_content())
        pg.locator('#timers_wheel_minutes [data-value="0"]').click(); pg.locator('#timers_wheel_seconds [data-value="10"]').click()   # the shortest: 10 seconds
        pg.locator('#timers_start').click(); pg.locator('#timers_close').click(); pg.wait_for_timeout(11500)
        sent = [json.loads(c[1]) for c in harness.calls if c[0] == service]
        check('[%s] the speaker gets %s' % (sound, service), len(sent) == 1 and (sent[0].get('url', '').endswith('/lite-dash-timer.mp3') or sent[0].get('message') == 'Timer 1 finished'), harness.calls)
        check('[%s] no script errors' % sound, not errs, errs)
        b.close()
    # timers with Home Assistant helpers
    harness.calls.clear()
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'timerHelpers': ['timer.kitchen', 'timer.oven']}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    check('a running helper shows in the pill', pg.locator('#bub .timers-pill-time').text_content().startswith('3:5'), pg.locator('#bub').text_content())
    pg.locator('#bub .bb[aria-label="Timers"]').click(); pg.wait_for_timeout(300)
    check('the running helper is listed by name', 'Oven timer' in pg.locator('#timers_running').text_content())
    pg.locator('#timers_start').click(); pg.wait_for_timeout(300)
    sent = [json.loads(c[1]) for c in harness.calls if c[0] == 'timer/start']
    check('Start sends timer.start to the free helper', sent and sent[0] == {'entity_id': 'timer.kitchen', 'duration': '00:05:00'}, sent)
    pg.locator('#timers_running .btn:has-text("+1 min")').click(); pg.wait_for_timeout(300)
    sent = [json.loads(c[1]) for c in harness.calls if c[0] == 'timer/start']
    check('+1 min restarts the helper with a minute more', len(sent) == 2 and sent[1]['entity_id'] == 'timer.oven' and sent[1]['duration'].startswith('00:04:5'), sent)
    check('no script errors with timer helpers', not errs, errs)
    b.close()
    # group pop-up: no average sliders; "Open all / Close all" for a group of only covers
    ls = {'ha_defhid': '1', 'ha_hidden': {'cover.blinds': False}, 'ha_cards': {'cover.blinds': {'group': 'Blinds'}}, 'ha_groups': ['Blinds'], 'ha_gcfg': {'Blinds': {'mode': 'tile'}}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('.gtile:has-text("Blinds")').click(); pg.wait_for_timeout(400)
    check('covers-only group says Open all / Close all', 'Open all' in pg.locator('#grp_c').text_content() and 'Close all' in pg.locator('#grp_c').text_content(), pg.locator('#grp_c').text_content())
    check('group pop-up has no average sliders', pg.locator('#grp_c input[type=range]').count() == 0)
    check('no script errors in the group pop-up', not errs, errs)
    b.close()
    # a stopped player that still shows a song offers Play
    st = mkstates()
    for e in st:
        if e['entity_id'] == 'media_player.lounge': e['state'] = 'idle'
    ls = {'ha_defhid': '1', 'ha_hidden': {'media_player.lounge': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge']}}
    b, pg, errs = page(p, ls, states=st); open_dashboard(pg)
    check('stopped player card offers Play', pg.locator('.tile:has-text("Lounge speaker") [title="Play"]').count() == 1, pg.locator('.tile:has-text("Lounge speaker")').inner_html()[:300])
    pg.locator('#bub .bb[aria-label="Media"]').click(); pg.wait_for_timeout(500)
    check('stopped player pop-up offers Play', pg.locator('#mpl [aria-label="Play"]').count() == 1)
    check('no script errors with a stopped player', not errs, errs)
    b.close()
    # badges: a strip for loose ones, a row in a group box, a row in a group tile's pop-up; never in a stack on their own
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False, 'light.lounge_lamp': False, 'sensor.temp': False}, 'ha_groups': ['Box', 'Tile'],
          'ha_gcfg': {'Tile': {'mode': 'tile'}}, 'ha_stacks': ['s1'], 'ha_layout': {'style': 'std', 'cal': False},
          'ha_cards': {'light.kitchen': {'size': 'badge', 'stack': 's1'}, 'sensor.temp': {'size': 'badge', 'group': 'Box', 'gname': 'hide'}, 'light.lounge_lamp': {'size': 'badge', 'group': 'Tile'}}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    check('loose badge sits in the strip (an old stack does not take it)', pg.locator('#bpstrip .bpill').count() == 1 and pg.locator('.gcol .bpill').count() == 1)
    check('badge sits under its group header', pg.locator('.gbox .bprow .bpill').count() == 1)
    check('badge with Hide the name shows no name', pg.locator('.gbox .bpill .bpn').count() == 0 and pg.locator('#bpstrip .bpill .bpn').count() == 1)
    harness.calls.clear(); pg.locator('#bpstrip .bpill').click(); pg.wait_for_timeout(300)
    check('tapping a badge does the card action', any(c[0] == 'homeassistant/toggle' for c in harness.calls), harness.calls)
    pg.locator('.gtile').click(); pg.wait_for_timeout(400)
    check('group tile pop-up shows its badge under the title', pg.locator('#grp_bp .bpill').count() == 1)
    pg.locator('#grp_close').click()
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(500)
    check('Edit mode keeps badges as pills', pg.locator('#bpstrip .bpill').count() == 1 and pg.locator('.gbox .bprow .bpill').count() == 1)
    harness.calls.clear(); pg.locator('#bpstrip .bpill').click(); pg.wait_for_timeout(300)
    check('tapping a badge in Edit opens its settings, not its action', pg.locator('#ced').is_visible() and not harness.calls, harness.calls)
    check('the card editor has no Stack option', pg.locator('#c_swrap, #c_stack').count() == 0)
    check('Badge size shows Hide the name, not the Glance name option', pg.locator('#c_bname').is_visible() and not pg.locator('#c_gname').is_visible())
    check('no script errors with badges', not errs, errs)
    b.close()
    # Backyard theme (2026-12-11s): its card minimum height must not reach badges
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False, 'sensor.temp': False}, 'ha_groups': ['Box'], 'ha_layout': {'style': 'std', 'cal': False, 'theme': 'yard'},
          'ha_cards': {'light.kitchen': {'size': 'badge'}, 'sensor.temp': {'size': 'badge', 'group': 'Box'}}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    heights = pg.evaluate("function(){return [].map.call(document.querySelectorAll('.bpill'),function(t){return Math.round(t.getBoundingClientRect().height);});}")
    check('Backyard badges stay one line tall', len(heights) == 2 and max(heights) < 50, heights)
    check('no script errors with Backyard badges', not errs, errs)
    b.close()
    # card sizes (2026-12-11o): WxH values, old normal/wide/big converted on load, never wider than the grid or group they sit in
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False, 'light.bedroom': False, 'switch.coffee': False, 'lock.front': False, 'cover.blinds': False},
          'ha_groups': ['Box'], 'ha_gcfg': {'Box': {'w': 2}}, 'ha_layout': {'style': 'std', 'cal': False},
          'ha_cards': {'light.kitchen': {'size': 'big'}, 'light.bedroom': {'wide': True}, 'switch.coffee': {'size': '3x1'}, 'lock.front': {'size': '3x2'}, 'cover.blinds': {'size': '3x1', 'group': 'Box'}}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    spans = pg.evaluate("""function(){var out={};[].forEach.call(document.querySelectorAll('#grid .tile'),function(t){out[t.querySelector('.nm')?t.querySelector('.nm').textContent:t.textContent.slice(0,20)]=[t.className,getComputedStyle(t).gridColumnStart,t.parentNode.className];});return out;}""")
    def find(word): return [v for k, v in spans.items() if word.lower() in k.lower()]
    coffee, lock, blinds = find('coffee'), find('front'), find('blind')
    check('3x1 card spans 3 columns', coffee and 'w3' in coffee[0][0] and coffee[0][1] == 'span 3', coffee)
    check('3x2 card spans 3 columns and 2 rows', lock and 'w3' in lock[0][0] and 'big' in lock[0][0], lock)
    check('3x1 card in a 2-column group is capped to 2', blinds and 'wide' in blinds[0][0] and 'w3' not in blinds[0][0] and blinds[0][1] == 'span 2', blinds)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(500)
    def size_in_editor(word):
        pg.locator('#grid .tile', has_text=word).first.click(); pg.wait_for_timeout(300)
        v = pg.locator('#c_size').input_value(); pg.locator('#c_cancel').click(); pg.wait_for_timeout(200); return v
    kitchen, bedroom, coffee_v = size_in_editor('Kitchen'), size_in_editor('Bedroom'), size_in_editor('Coffee')
    check('old sizes are converted (big to 2x2, wide flag to 2x1)', kitchen == '2x2' and bedroom == '2x1', (kitchen, bedroom))
    check('editor shows the 3x1 size', coffee_v == '3x1', coffee_v)
    check('no script errors with card sizes', not errs, errs)
    b.close()
    # media cards with cover art (2026-12-11t): layout by size, search only for Music Assistant players, tap opens the pop-up
    for size, layout in [('1x1', 'mc1'), ('2x1', 'mcw'), ('2x2', 'mcb')]:
        ls = {'ha_defhid': '1', 'ha_hidden': {'media_player.lounge': False, 'media_player.tv': False}, 'ha_layout': {'style': 'std', 'cal': False}, 'ha_cards': {'media_player.lounge': {'size': size}}}
        b, pg, errs = page(p, ls); open_dashboard(pg); pg.wait_for_timeout(600)
        card = pg.locator('.tile.mcard')
        check('%s media card uses the %s layout with cover art' % (size, layout), card.count() == 1 and layout in card.get_attribute('class') and card.locator('.mca img').count() == 1)
        check('%s media card has %s search button' % (size, 'a' if size == '2x2' else 'no'), card.locator('.rb[title="Search"]').count() == (1 if size == '2x2' else 0))
        if size == '2x2': check('2x2 media card has a volume slider', card.locator('input[type=range]').count() == 1)
        if size == '2x2': check('2x2 media card has a progress bar', card.locator('.mcp .mpx-fill').count() == 1)
        if size == '1x1':
            check('off player card shows no search (not Music Assistant)', pg.locator('.tile:has-text("Living room TV") .mpbtn:has-text("Search")').count() == 0)
            card.click(position={'x': 20, 'y': 60}); pg.wait_for_timeout(500)
            check('tapping a media card opens the media pop-up on it', pg.locator('#mpl').is_visible() and 'Golden Hour' in pg.locator('#mpl').inner_text())
        check('no script errors with %s media card' % size, not errs, errs)
        b.close()
    # a media card too narrow for its buttons drops Previous / Next and keeps Play (2026-12-14b)
    ls = {'ha_defhid': '1', 'ha_hidden': {'media_player.lounge': False}, 'ha_layout': {'style': 'std', 'cal': False}, 'ha_cards': {'media_player.lounge': {'size': '2x2'}}}
    b, pg, errs = page(p, ls); open_dashboard(pg); pg.wait_for_timeout(600)
    pg.add_style_tag(content='.tile.mcard{max-width:200px}'); pg.evaluate("function(){window.dispatchEvent(new Event('resize'));return 1;}"); pg.wait_for_timeout(700)
    shown = pg.evaluate("function(){return [].filter.call(document.querySelectorAll('.tile.mcard .mcc .rb'),function(e){return e.offsetWidth>0;}).map(function(e){return e.title;});}")
    check('a squeezed media card drops Previous and Next but keeps Play', 'Previous' not in shown and 'Next' not in shown and 'Pause' in shown, shown)
    b.close()
    # optional Backyard font from the extras folder (2026-12-14c): only Backyard asks for it, and a missing file is no error
    for theme in ['yard', 'dark']:
        b, pg, errs = page(p, {'ha_layout': {'theme': theme, 'cal': False}})
        asked = []; pg.on('request', lambda r: asked.append(r.url) if 'lite-dash-extras/Blue_Custard' in r.url else None)
        open_dashboard(pg); pg.wait_for_timeout(600)
        family = pg.evaluate("function(){return getComputedStyle(document.body).fontFamily;}")
        if theme == 'yard': check('Backyard asks for Blue Custard first, from the extras folder', family.startswith('"Blue Custard"') and len(asked) == 1, (family[:40], asked))
        else: check('other themes never fetch the Backyard font', not asked, asked)
        check('no script errors with the Backyard font missing (%s)' % theme, not errs, errs)
        b.close()
    # Backyard has the Font setting (2026-12-15a): Standard switches it to the system font
    b, pg, errs = page(p, {'ha_layout': {'theme': 'yard', 'cal': False, 'font': 'system'}}); open_dashboard(pg)
    family = pg.evaluate("function(){return getComputedStyle(document.body).fontFamily;}")
    pg.evaluate("document.getElementById('gear').click()"); pg.wait_for_timeout(300); pg.locator('#cfg_tabs [data-tab=look]').click(); pg.wait_for_timeout(200)
    check('Backyard shows the Font setting, and Standard uses the system font', pg.locator('#l_font').is_visible() and 'Custard' not in family, family[:40])
    check('no script errors with the Backyard font setting', not errs, errs)
    b.close()
    # Glance media tile with a song (2026-12-11u): art behind the name, no controls, tap opens the pop-up
    ls = {'ha_defhid': '1', 'ha_hidden': {'media_player.lounge': False}, 'ha_layout': {'style': 'glance', 'cal': False}, 'ha_cards': {}}
    b, pg, errs = page(p, ls); open_dashboard(pg); pg.wait_for_timeout(600)
    tile = pg.locator('.tile.gl.mcard')
    check('Glance media tile shows the cover art and no controls', tile.count() == 1 and tile.locator('.mca img').count() == 1 and tile.locator('button').count() == 0)
    check('Glance media tile is a normal height', tile.bounding_box()['height'] > 90)
    tile.click(); pg.wait_for_timeout(500)
    check('tapping a Glance media tile opens the media pop-up', pg.locator('#mpl').is_visible())
    check('no script errors with a Glance media tile', not errs, errs)
    b.close()
    # camera cards follow their rows (2026-12-11v): 1 row and 2 rows tall at any width; the whole picture unless Fill the frame
    CAM = {"entity_id": "camera.front_door", "state": "idle", "attributes": {"friendly_name": "Front door camera", "entity_picture": "/api/camera_proxy/camera.front_door?token=x"}}
    heights = {}
    for size, fill in [('2x1', False), ('3x1', True), ('2x2', False)]:
        ls = {'ha_defhid': '1', 'ha_hidden': {'camera.front_door': False, 'light.kitchen': False}, 'ha_layout': {'style': 'std', 'cal': False},
              'ha_cards': {'camera.front_door': dict({'size': size}, **({'fill': True} if fill else {}))}}
        b, pg, errs = page(p, ls, states=harness.mkstates() + [CAM]); open_dashboard(pg); pg.wait_for_timeout(800)
        heights[size] = round(pg.locator('.tile.camt').bounding_box()['height'])
        fit = pg.evaluate("function(){return getComputedStyle(document.querySelector('.tile.camt .cam img')).objectFit;}")
        check('%s camera shows %s' % (size, 'a cropped picture' if fill else 'the whole picture'), fit == ('cover' if fill else 'contain'), fit)
        check('no script errors with a %s camera' % size, not errs, errs)
        b.close()
    check('1-row cameras are the same height at 2 and 3 wide', heights['2x1'] == heights['3x1'], heights)
    check('a 2-row camera is two rows tall', heights['2x2'] == heights['2x1'] * 2 + 10, heights)
    # 3x2 spans 3 columns and 2 rows (2026-12-11w: .big later in the file used to win and make it 2 wide)
    ls = {'ha_defhid': '1', 'ha_hidden': {'switch.coffee': False}, 'ha_layout': {'style': 'std', 'cal': False}, 'ha_cards': {'switch.coffee': {'size': '3x2'}}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    spans = pg.evaluate("function(){var t=document.querySelector('#grid .tile.big');var c=getComputedStyle(t);return [c.gridColumnStart,c.gridRowStart];}")
    check('3x2 card spans 3 columns and 2 rows', spans == ['span 3', 'span 2'], spans)
    b.close()
    # What's new (2026-12-11w): after an update, not on a new device, never in the Backyard theme
    for name, extra, expect in [('after an update', {'ha_seen_build': '2026-12-11t'}, True), ('on a new device', {'ha_seen_build': None}, False),
                                ('in the Backyard theme', {'ha_seen_build': '2026-12-11t', 'ha_layout': {'style': 'std', 'cal': False, 'theme': 'yard'}}, False)]:
        ls = {'ha_defhid': '1', 'ha_hidden': {'switch.coffee': False}, 'ha_layout': {'style': 'std', 'cal': False}}
        ls.update(extra)
        if extra.get('ha_seen_build', '') is None:
            ls.pop('ha_seen_build'); ls.pop('ha_layout'); ls['ha_seen_build'] = ''
        b, pg, errs = page(p, ls); open_dashboard(pg); pg.wait_for_timeout(400)
        shown = pg.locator('#wn').is_visible()
        check('What\'s new %s %s' % ('shows' if expect else 'stays hidden', name), shown == expect, shown)
        if expect:
            items = pg.locator('#wn_l li').count()
            import re
            builds = re.findall(r"\['(\d{4}-\d{2}-\d{2}[a-z])', '", open(harness.HTML_PATH if hasattr(harness, 'HTML_PATH') else 'lite-dash/ha-lite-dashboard.html', encoding='utf-8').read())
            expected = len([x for x in builds if x > '2026-12-11t'])
            check('What\'s new lists only builds newer than the last one seen', items == expected, (items, expected))
            pg.locator('#wn_close').click()
        check('no script errors with What\'s new %s' % name, not errs, errs)
        b.close()
    # move the queue (2026-12-11x): media bar Music Assistant players only, a busy one asks first, then transfer_queue
    KITCHEN = {"entity_id": "media_player.kitchen", "state": "playing", "attributes": {"friendly_name": "Kitchen", "media_title": "Morning Mix", "supported_features": 152511}}
    BEDROOM = {"entity_id": "media_player.bedroom", "state": "idle", "attributes": {"friendly_name": "Bedroom", "supported_features": 152511}}
    ls = {'ha_defhid': '1', 'ha_hidden': {}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge', 'media_player.kitchen', 'media_player.bedroom', 'media_player.tv']}}
    b, pg, errs = page(p, ls, states=harness.mkstates() + [KITCHEN, BEDROOM]); open_dashboard(pg)
    pg.locator('#bub .bb[aria-label="Media"]').click(); pg.wait_for_timeout(800)
    pg.locator('#mpl_tabs', has_text='Lounge').locator('text=Lounge speaker').first.click(); pg.wait_for_timeout(500)
    check('Search and Move the queue are icon-only buttons', pg.locator('#mpl .mpx-more .btn.ico[aria-label="Search"] i.mdi-magnify').count() == 1 and pg.locator('#mpl .mpx-more .btn.ico i.mdi-transfer-right').count() == 1)
    pg.locator('#mpl .mpx-more .btn.ico i.mdi-transfer-right').click(); pg.wait_for_timeout(300)
    names = pg.locator('#mvq_l .mvqp span').all_inner_texts()
    check('move list shows the other Music Assistant players only', sorted(names) == ['Bedroom', 'Kitchen'], names)
    harness.calls.clear(); pg.locator('#mvq_l .mvqp', has_text='Kitchen').click(); pg.wait_for_timeout(300)
    check('a busy player asks first', pg.locator('#mvq_c').is_visible() and 'already rocking to' in pg.locator('#mvq_q').inner_text() and not harness.calls, pg.locator('#mvq_q').inner_text())
    pg.locator('#mvq_no').click(); pg.locator('#mvq_l .mvqp', has_text='Bedroom').click(); pg.wait_for_timeout(600)
    moved = [c for c in harness.calls if c[0] == 'music_assistant/transfer_queue']
    check('an idle player gets the queue straight away', len(moved) == 1 and '"entity_id": "media_player.bedroom"' in moved[0][1].replace('":"', '": "') and 'media_player.lounge' in moved[0][1], harness.calls)
    check('the move pop-up closes and the media pop-up shows the new player', not pg.locator('#mvq').is_visible() and 'Bedroom' in pg.locator('#mpl_tabs').inner_text())
    check('no script errors when moving the queue', not errs, errs)
    b.close()
    # editing on the dashboard itself (2026-12-11i): real cards with x and pencil, no Hidden cards, choices for grouped cards
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False, 'light.bedroom': False, 'switch.coffee': False, 'lock.front': False, 'cover.blinds': False, 'scene.movie': False},
          'ha_groups': ['Box', 'Tiles'], 'ha_gcfg': {'Tiles': {'mode': 'tile'}}, 'ha_stacks': ['s1'], 'ha_scfg': {'s1': {'name': 'Side'}}, 'ha_layout': {'style': 'std', 'cal': False},
          'ha_cards': {'switch.coffee': {'group': 'Box'}, 'lock.front': {'group': 'Box'}, 'cover.blinds': {'group': 'Tiles'}, 'scene.movie': {'stack': 's1'}}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(500)
    check('Edit lists only the cards on this page', pg.locator('#grid .tile[data-id="light.lounge_lamp"]').count() == 0 and pg.locator('#grid .tile.hid').count() == 0)
    check('cards keep their controls in Edit', pg.locator('#grid .tile[data-id="light.kitchen"] input[type=range]').count() == 1)
    check('cards have x and pencil buttons', pg.locator('#grid .tile[data-id="light.kitchen"] .eact.ex').count() == 1 and pg.locator('#grid .tile[data-id="light.kitchen"] .eact.epen').count() == 1)
    check('the old Edit controls are gone', pg.locator('#hideall, #showall, #onlyshown').count() == 0)
    harness.calls.clear(); pg.locator('#grid .tile[data-id="light.kitchen"]').click(); pg.wait_for_timeout(300)
    check('tapping a card in Edit opens its settings and sends nothing', pg.locator('#ced').is_visible() and pg.locator('#c_remove').is_visible() and not harness.calls, harness.calls)
    pg.locator('#c_cancel').click()
    pg.locator('#grid .tile[data-id="light.bedroom"] .eact.ex').click(); pg.wait_for_timeout(300)
    check('x on a loose card takes it off the page at once', pg.locator('#grid .tile[data-id="light.bedroom"]').count() == 0 and not pg.locator('#xask').is_visible())
    pg.locator('#grid .tile[data-id="switch.coffee"] .eact.ex').click(); pg.wait_for_timeout(300)
    check('x on a grouped card offers two choices', pg.locator('#xask').is_visible() and pg.locator('#xask_b .btn').count() == 2)
    pg.locator('#xask_b .btn:has-text("Out of the group")').click(); pg.wait_for_timeout(300)
    check('Out of the group puts the card in the header-less group of its column', pg.locator('.gbox:not(.loose) .tile[data-id="switch.coffee"]').count() == 0 and pg.locator('.gbox.loose .tile[data-id="switch.coffee"]').count() == 1)
    check('a Tile group shows as its tile in Edit', pg.locator('#grid .gtile[data-g="Tiles"]').count() == 1 and pg.locator('.gbox[data-g="Tiles"]').count() == 0)
    harness.calls.clear(); pg.locator('#grid .gtile[data-g="Tiles"]').click(); pg.wait_for_timeout(400)
    check('tapping the group tile opens its cards to edit, without All on / All off', pg.locator('#grp_b .tile.edt').count() == 1 and pg.locator('#grp_c .btn').count() == 0 and not harness.calls, harness.calls)
    pg.locator('#grp_b .tile .eact.ex').click(); pg.wait_for_timeout(300)
    pg.locator('#xask_b .btn:has-text("Off this page")').click(); pg.wait_for_timeout(400)
    check('Off this page from the pop-up removes the card', pg.locator('.tile[data-id="cover.blinds"]').count() == 0 and not pg.locator('#grp').is_visible())
    # drag a card onto the (now empty) group tile with the mouse
    src = pg.locator('#grid .tile[data-id="light.kitchen"]').bounding_box(); dst = pg.locator('#grid .gtile[data-g="Tiles"]').bounding_box()
    pg.mouse.move(src['x'] + src['width'] / 2, src['y'] + 30); pg.mouse.down(); pg.mouse.move(src['x'] + src['width'] / 2 + 20, src['y'] + 50, steps=3)
    pg.mouse.move(dst['x'] + dst['width'] / 2, dst['y'] + dst['height'] / 2, steps=8)
    ring = pg.locator('.dmark.ring').count(); pg.mouse.up(); pg.wait_for_timeout(500)
    pages = pg.evaluate('JSON.parse(localStorage.getItem("ha_pages2"))')
    tiles_group = find_group(pages[0], 'Tiles')
    check('dropping a card on a group tile adds it to the group', ring == 1 and tiles_group and tiles_group.get('items') == ['light.kitchen'], tiles_group)
    pg.locator('.gh[data-g="Box"] button:has-text("\u00D7")').click(); pg.wait_for_timeout(300)
    pg.locator('#xask_b .btn:has-text("Keep its cards")').click(); pg.wait_for_timeout(300)
    box = find_group(json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[0], 'Box')
    check('removing a group can keep its cards: it stays as a header-less group', box and box.get('nohead') is True and pg.locator('.gbox.loose[data-g="Box"] .tile[data-id="lock.front"]').count() == 1, box)
    check('an old stack became a column of its own', pg.locator('.gcol').count() == 2 and pg.locator('.gcol[data-c="c2"] .tile[data-id="scene.movie"]').count() == 1)
    check('Edit shows the + Add tile at the end', pg.locator('#grid > .addtile:not(.addcol)').count() == 1 and pg.locator('#q').is_visible() is False)
    pg.locator('#grid .addtile:not(.addcol)').click(); pg.wait_for_timeout(300)
    check('+ Add lists the types of devices not on this page, folded', pg.locator('#addp').is_visible() and pg.locator('#addp_l .addsec:has-text("Lights")').count() == 1 and pg.locator('#addp_l .addrow').count() == 0)
    pg.locator('#addp_l .addsec:has-text("Lights")').click(); pg.wait_for_timeout(200)
    names = pg.locator('#addp_l .addrow b').all_text_contents()
    check('tapping a type opens its devices, only those not on the page', 'Lounge lamp' in names and 'Bedroom lamp' in names and 'Kitchen lights' not in names, names)
    pg.locator('#q').fill('lounge lamp'); pg.wait_for_timeout(300)
    check('search lists every match', pg.locator('#addp_l .addrow').count() == 1, pg.locator('#addp_l').inner_text())
    pg.locator('#addp_l .addrow').click(); pg.wait_for_timeout(300)
    check('tapping a device adds it at the end of the page', pg.locator('#grid .tile[data-id="light.lounge_lamp"]').count() == 1 and 'Added Lounge lamp' in pg.locator('#addp_msg').text_content()
          and pg.locator('#addp_l .addrow').count() == 0)
    pg.locator('#addgroup').click(); pg.wait_for_timeout(300)
    check('New group closes the picker and opens the new group', not pg.locator('#addp').is_visible() and pg.locator('#ged').is_visible())
    pg.locator('#g_cancel').click() if pg.locator('#g_cancel').count() else None
    check('no script errors while editing on the dashboard', not errs, errs)
    b.close()
    # columns of groups (2026-12-16a/b): + Column, the column pencil and x, dragging groups between columns, Tile groups inside Box groups, hidden headers
    cols = [{'name': 'Home', 'icon': 'mdi:home', 'columns': [
        {'w': 2, 'items': [{'group': 'A', 'items': ['light.kitchen', 'light.bedroom']}, {'group': 'T', 'mode': 'tile', 'items': ['switch.coffee']}]},
        {'w': 2, 'items': [{'group': 'B', 'items': ['lock.front']}]}]}]
    b, pg, errs = page(p, {'ha_pages2': cols, 'ha_layout': {'style': 'std', 'cal': False}}, h=1200); open_dashboard(pg)   # tall: no scrolling while dragging
    def stored(): return json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[0]
    def names(column): return [g['group'] for g in column['items']]
    def mouse_drag(src, x, y):
        pg.mouse.move(src['x'] + 20, src['y'] + src['height'] / 2); pg.mouse.down(); pg.mouse.move(src['x'] + 30, src['y'] + src['height'] / 2 + 10, steps=3)
        pg.mouse.move(x, y, steps=8); pg.mouse.up(); pg.wait_for_timeout(600)   # taps are ignored for 450 ms after a drop
    a1, b1 = pg.locator('.gbox[data-g="A"]').bounding_box(), pg.locator('.gbox[data-g="B"]').bounding_box()
    check('two columns sit side by side', pg.locator('.gcol').count() == 2 and abs(a1['y'] - b1['y']) < 2 and b1['x'] > a1['x'] + a1['width'], (a1, b1))
    check('no column headings or + Column outside Edit', pg.locator('.colh, .addcol').count() == 0)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(400)
    check('Edit shows each column with its heading, and + Column', pg.locator('.gcol .colh').count() == 2 and pg.locator('#grid > .addcol').count() == 1)
    pg.locator('#grid > .addcol').click(); pg.wait_for_timeout(300)
    check('+ Column adds an empty column, 2 wide', pg.locator('.gcol').count() == 3 and stored()['columns'][2] == {'w': 2, 'items': []}, stored()['columns'])
    pg.locator('.gcol[data-c="c3"] .colh button[aria-label="Remove the column"]').click(); pg.wait_for_timeout(300)
    check('x on an empty column removes it at once', pg.locator('.gcol').count() == 2 and not pg.locator('#xask').is_visible())
    a = pg.locator('.gbox[data-g="A"]').bounding_box()
    mouse_drag(pg.locator('.gh[data-g="B"]').bounding_box(), a['x'] + a['width'] / 2, a['y'] + 8)
    st = stored()
    check('a group dragged by its header goes into another column', names(st['columns'][0]) == ['B', 'A', 'T'] and st['columns'][1]['items'] == [], st)
    k = pg.locator('.gbox[data-g="A"] .tile[data-id="light.kitchen"]').bounding_box()
    mouse_drag(pg.locator('.gtile[data-g="T"]').bounding_box(), k['x'] + k['width'] - 10, k['y'] + k['height'] / 2)
    st = stored()
    check('a Tile group dropped among a group\'s cards goes inside it', names(st['columns'][0]) == ['B', 'A'] and find_group(st, 'T') in find_group(st, 'A')['items']
          and pg.locator('.gbox[data-g="A"] .gtile[data-g="T"]').count() == 1, st)
    pg.locator('.gtile[data-g="T"] .eact.epen').click(); pg.wait_for_timeout(300)
    pg.locator('#g_mode').select_option('box'); pg.locator('#g_save').click(); pg.wait_for_timeout(300)
    st = stored()
    check('switching a nested Tile group to Box moves it out, just after its group', names(st['columns'][0]) == ['B', 'A', 'T'] and 'T' not in [i.get('group') for i in find_group(st, 'A')['items'] if isinstance(i, dict)], st)
    pg.locator('.gh[data-g="A"] button[aria-label="Group settings"]').click(); pg.wait_for_timeout(300)
    pg.locator('#g_look').select_option('loose'); pg.locator('#g_save').click(); pg.wait_for_timeout(300)
    check('Look Loose cards saves on the group and keeps a heading in Edit', find_group(stored(), 'A').get('nohead') is True and pg.locator('.gbox.loose[data-g="A"] .gh').count() == 1)
    pg.locator('.gcol[data-c="c2"] .colh button[aria-label="Column settings"]').click(); pg.wait_for_timeout(300)
    check('the column pencil opens its settings; the last column cannot move right', pg.locator('#coled').is_visible() and pg.locator('#col_right').is_disabled())
    pg.locator('#col_w').select_option('1'); pg.locator('#col_save').click(); pg.wait_for_timeout(300)
    pg.locator('.gcol[data-c="c2"] .colh button[aria-label="Column settings"]').click(); pg.locator('#col_left').click(); pg.wait_for_timeout(300)
    pg.locator('#col_cancel').click()
    st = stored()
    check('the column pencil sets the width and moves the column', [c['w'] for c in st['columns']] == [1, 2] and st['columns'][0]['items'] == [] and names(st['columns'][1]) == ['B', 'A', 'T'], st['columns'])
    pg.locator('.gcol:nth-child(2) .colh button[aria-label="Remove the column"]').click(); pg.wait_for_timeout(300)
    check('x on a column with groups asks where they go', pg.locator('#xask').is_visible() and pg.locator('#xask_b .btn').count() == 1)
    pg.locator('#xask_b .btn:has-text("Move them to column 1")').click(); pg.wait_for_timeout(300)
    st = stored()
    check('its groups move to the chosen column', len(st['columns']) == 1 and names(st['columns'][0]) == ['B', 'A', 'T'] and pg.locator('.colh button[aria-label="Remove the column"]').count() == 0, st)
    pg.locator('.gh[data-g="B"] button[aria-label="Group settings"]').click(); pg.wait_for_timeout(300)
    check('the group editor shows the Look', pg.locator('#g_look').input_value() == 'normal')
    pg.locator('#g_look').select_option('boxonly'); pg.locator('#g_save').click(); pg.wait_for_timeout(300)
    check('Look Box only saves on the group', find_group(stored(), 'B').get('hidehead') is True and 'nohead' not in find_group(stored(), 'B'), find_group(stored(), 'B'))
    pg.locator('#done').click(); pg.wait_for_timeout(400)
    check('outside Edit Box only hides the header but keeps the box', pg.locator('.gbox.hidehead[data-g="B"]').count() == 1 and pg.locator('.gh[data-g="B"]').count() == 0
          and pg.evaluate("getComputedStyle(document.querySelector('.gbox[data-g=B]')).borderTopStyle") != 'none')
    check('outside Edit a loose group shows no header', pg.locator('.gbox.loose[data-g="A"]').count() == 1 and pg.locator('.gh[data-g="A"]').count() == 0)
    check('no script errors with columns', not errs, errs)
    b.close()
    # Backyard theme: a loose group has no box and no colour of its own; its cards keep their own colours (2026-12-26a)
    b, pg, errs = page(p, {'ha_pages2': [{'name': 'Home', 'icon': 'mdi:home', 'columns': [{'w': 0, 'items': [
        {'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['light.kitchen', 'light.bedroom']}, {'group': 'Tall', 'items': ['climate.ac', 'switch.coffee', 'lock.front']}]}]}],
        'ha_layout': {'style': 'std', 'cal': False, 'theme': 'yard'}}); open_dashboard(pg)
    look = pg.evaluate("(function(){var g=document.querySelector('.gbox.loose'), c=getComputedStyle(g); return [g.className, c.backgroundColor, c.borderTopStyle];})()")
    check('Backyard: a loose group has no background or border', 'ytoy' not in look[0] and look[1] in ('rgba(0, 0, 0, 0)', 'transparent') and look[2] == 'none', look)
    colours = pg.evaluate("[].map.call(document.querySelectorAll('.gbox.loose .tile'), function (t) { return (t.className.match(/yc[0-5]/) || [''])[0]; })")
    check('Backyard: loose cards have their own colours', len(colours) == 2 and all(colours) and colours[0] != colours[1], colours)
    check('no script errors in Backyard with a loose group', not errs, errs)
    b.close()
    # kids' routines page (2026-12-26b): a column per kid, tap ticks, press and hold unticks, a surprise at the end, a kid left out sees nothing
    allday = [0, 1, 2, 3, 4, 5, 6]
    rpages = [{'name': 'Home', 'icon': 'mdi:home', 'columns': [{'w': 0, 'items': [{'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['light.kitchen']}]}]},
              {'name': 'Kids', 'icon': 'mdi:human-child', 'kind': 'routines', 'columns': [],
               'kids': [{'id': 'k1', 'name': 'Mia', 'icon': '\U0001F98A', 'colour': 0}, {'id': 'k2', 'name': 'Leo', 'icon': 'mdi:dog', 'colour': 4}],
               'routines': [{'id': 'r1', 'name': 'Bedtime', 'icon': 'mdi:weather-night', 'from': '00:00', 'to': '23:59', 'days': allday, 'skip': {'k2': True}, 'jump': False,
                             'tasks': [{'id': 't1', 'label': 'PJs on', 'icon': 'mdi:tshirt-crew'}, {'id': 't2', 'label': 'Brush teeth', 'icon': 'mdi:toothbrush'}],
                             'prizes': ['\U0001F984'], 'sound': ''}]}]
    b, pg, errs = page(p, {'ha_pages2': rpages, 'ha_page': '1', 'ha_layout': {'style': 'std', 'cal': False}}); open_dashboard(pg)
    check('a routines page shows a column per kid', pg.locator('.rboard .rkid').count() == 2 and 'Mia' in pg.locator('.rkid[data-kid="k1"]').inner_text())
    check('the kid in the routine sees its tasks, the next one marked', pg.locator('.rkid[data-kid="k1"] .rtask').count() == 2 and pg.locator('.rkid[data-kid="k1"] .rtask.next[data-task="t1"]').count() == 1)
    check('a kid left out of the routine sees nothing to do', pg.locator('.rkid[data-kid="k2"] .rtask').count() == 0 and 'Nothing to do' in pg.locator('.rkid[data-kid="k2"]').inner_text())
    pg.locator('.rkid[data-kid="k1"] .rtask[data-task="t1"]').click(); pg.wait_for_timeout(300)
    ticks = json.loads(pg.evaluate("localStorage.getItem('ha_routine_ticks')"))
    check('a tap ticks a task and saves it on this device', pg.locator('.rkid[data-kid="k1"] .rtask.done[data-task="t1"]').count() == 1 and ticks['r1|k1']['done'] == {'t1': 1}
          and '1 of 2' in pg.locator('.rkid[data-kid="k1"] .rkp').inner_text(), ticks)
    pg.locator('.rkid[data-kid="k1"] .rtask[data-task="t1"]').click(); pg.wait_for_timeout(300)
    check('a second tap does not untick it', pg.locator('.rkid[data-kid="k1"] .rtask.done[data-task="t1"]').count() == 1)
    box = pg.locator('.rkid[data-kid="k1"] .rtask[data-task="t1"]').bounding_box()
    pg.mouse.move(box['x'] + 30, box['y'] + 20); pg.mouse.down(); pg.wait_for_timeout(800); pg.mouse.up(); pg.wait_for_timeout(300)
    check('press and hold unticks it', pg.locator('.rkid[data-kid="k1"] .rtask.done').count() == 0)
    for t in ['t1', 't2']:
        pg.locator('.rkid[data-kid="k1"] .rtask[data-task="%s"]' % t).click(); pg.wait_for_timeout(300)
    check('the last tick shows the surprise', pg.locator('#rsur').is_visible() and 'Well done, Mia!' in pg.locator('#rsur_t').text_content() and '\U0001F984' in pg.locator('#rsur_pic').text_content())
    pg.locator('#rsur_close').click(); pg.wait_for_timeout(200)
    pg.reload(); open_dashboard(pg)
    check('ticks are kept after a reload, without a second surprise', pg.locator('.rkid[data-kid="k1"] .rtask.done').count() == 2 and not pg.locator('#rsur').is_visible())
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300)
    pg.locator('#pagebar .pb[aria-label="Home"]').click(); pg.wait_for_timeout(300); pg.locator('#pagebar .pbedit').click()
    check('the page settings offer the page type', pg.locator('#p_kind').input_value() == 'cards')
    pg.locator('#p_kind').select_option('routines'); pg.locator('#p_save').click(); pg.wait_for_timeout(300)
    home = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[0]
    check('a page switched to routines gets one kid and an example routine', home.get('kind') == 'routines' and len(home['kids']) == 1 and home['routines'][0]['name'] == 'Bedtime'
          and len(home['routines'][0]['tasks']) == 6 and pg.locator('.rboard .rkid').count() == 1, home.get('kids'))
    # editing (2026-12-26c): + Kid, + Routine with tasks, checks on the times, kid pencil, two-tap delete
    pg.locator('#pagebar .pb[aria-label="Kids"]').click(); pg.wait_for_timeout(300)
    check('changing page in Edit does not open the page settings', not pg.locator('#ped').is_visible() and pg.locator('#pagebar .pb.wide .pbname').inner_text() == 'Kids')
    check('Edit on a routines page shows its routines, + Routine and + Kid', pg.locator('.redit [data-routine="r1"]').count() == 1 and pg.locator('#rr_new').count() == 1 and pg.locator('#rk_new').count() == 1)
    pg.locator('#rk_new').click(); pg.locator('#rk_name').fill('Ava'); pg.locator('#rk_icon').fill('pic:ava.png'); pg.locator('#rk_save').click(); pg.wait_for_timeout(300)
    def kidspage(): return json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[1]
    check('+ Kid adds a kid', pg.locator('.rboard .rkid').count() == 3 and kidspage()['kids'][2]['name'] == 'Ava' and pg.locator('.rkid img').count() == 1)
    pg.locator('#rr_new').click(); pg.wait_for_timeout(200)
    pg.locator('#rr_name').fill('Morning'); pg.locator('#rr_from').fill('08:00'); pg.locator('#rr_to').fill('07:00')
    pg.locator('#rr_tasks .rrl').fill('Breakfast'); pg.locator('#rr_tasks .rri').fill('mdi:food-apple')
    pg.locator('#rr_addtask').click(); pg.locator('#rr_tasks .rrl').nth(1).fill('Shoes on')
    pg.locator('#rr_save').click(); pg.wait_for_timeout(200)
    check('a routine that ends before it starts is refused', pg.locator('#rred').is_visible() and 'after the start' in pg.locator('#rr_err').text_content())
    pg.locator('#rr_to').fill('09:00'); pg.locator('#rr_kids input[data-kid="k1"]').uncheck()
    pg.locator('#rr_tasks button[aria-label="Move up"]').nth(1).click()
    pg.locator('#rr_save').click(); pg.wait_for_timeout(300)
    morning = [r for r in kidspage()['routines'] if r['name'] == 'Morning']
    check('+ Routine saves its times, days, kids and tasks in order', morning and morning[0]['from'] == '08:00' and morning[0]['to'] == '09:00' and morning[0]['days'] == [1, 2, 3, 4, 5]
          and morning[0]['skip'] == {'k1': True} and [t['label'] for t in morning[0]['tasks']] == ['Shoes on', 'Breakfast'] and morning[0]['tasks'][1]['icon'] == 'mdi:food-apple', morning)
    # preview (2026-12-27d): the eye in Edit, a trial that saves nothing; Preview in the editor shows unsaved changes and marks missing icons
    ticks_before = pg.evaluate("localStorage.getItem('ha_routine_ticks')")
    pg.locator('.redit [aria-label="Preview Bedtime"]').click(); pg.wait_for_timeout(300)
    check('the eye previews a routine with its kid and tasks', pg.locator('#rpre').is_visible() and 'Mia' in pg.locator('#rpre_board').inner_text() and pg.locator('#rpre_board .rtask').count() == 2 and pg.locator('#rpre_board .missing').count() == 0)
    pg.locator('#rpre_board .rtask').nth(0).click(); box = pg.locator('#rpre_board .rtask').nth(0).bounding_box()
    check('a preview task can be ticked', pg.locator('#rpre_board .rtask.done').count() == 1 and '1 of 2' in pg.locator('#rpre_board .rkp').inner_text())
    pg.mouse.move(box['x'] + 30, box['y'] + 20); pg.mouse.down(); pg.wait_for_timeout(800); pg.mouse.up(); pg.wait_for_timeout(200)
    check('press and hold unticks it in the preview', pg.locator('#rpre_board .rtask.done').count() == 0)
    for i in [0, 1]: pg.locator('#rpre_board .rtask').nth(i).click()
    check('the last preview tick shows the surprise', pg.locator('#rsur').is_visible())
    pg.locator('#rsur_close').click(); pg.locator('#rpre_close').click()
    check('the preview saves no ticks', pg.evaluate("localStorage.getItem('ha_routine_ticks')") == ticks_before and not pg.locator('#rpre').is_visible())
    pg.locator('.redit [aria-label="Preview Morning"]').click(); pg.wait_for_timeout(200)
    pg.locator('#rpre_kids .btn', has_text='Ava').click(); pg.wait_for_timeout(500)
    check('the preview switches between the kids in the routine, and marks a picture that is not there', pg.locator('#rpre_kids .btn').all_inner_texts() == ['Leo', 'Ava'] and 'Ava' in pg.locator('#rpre_board .rkn').inner_text() and pg.locator('#rpre_board .rkh .missing').count() == 1)
    pg.locator('#rpre_close').click()
    pg.locator('.redit [data-routine="r1"]').click(); pg.wait_for_timeout(200)
    pg.locator('#rr_tasks .rri').nth(0).fill('mdi:no-such-icon'); pg.locator('#rr_tasks .rrl').nth(1).fill('Floss')
    pg.locator('#rr_preview').click(); pg.wait_for_timeout(500)
    check('Preview in the editor shows unsaved changes and marks a wrong icon name', 'Floss' in pg.locator('#rpre_board').inner_text() and pg.locator('#rpre_board .rtask .missing').count() == 1)
    pg.locator('#rpre_close').click()
    check('closing the preview goes back to the editor', pg.locator('#rred').is_visible() and kidspage()['routines'][0]['tasks'][1]['label'] == 'Brush teeth')
    pg.locator('#rr_cancel').click()
    # icon search and Duplicate (2026-12-27b)
    pg.locator('.redit [data-routine="r1"]').click(); pg.wait_for_timeout(200)
    pg.locator('#rr_tasks .rri').nth(1).fill('toothb'); pg.locator('#rr_icres_1 span').first.wait_for(timeout=5000)
    pg.locator('#rr_icres_1 span[title="toothbrush"]').click()
    check('a task icon can be searched and picked', pg.locator('#rr_tasks .rri').nth(1).input_value() == 'mdi:toothbrush' and pg.locator('#rr_tasks .icres span').count() == 0)
    pg.locator('#rr_tasks .rri').nth(0).fill('lamp'); pg.wait_for_timeout(200); pg.locator('#rr_icres_0 span').first.click()
    lamp = pg.locator('#rr_tasks .rri').nth(0).input_value()
    pg.locator('#rr_copy').click(); pg.wait_for_timeout(200)
    check('Duplicate opens a copy, not saved yet', pg.locator('#rr_name').input_value() == 'Copy of Bedtime' and not pg.locator('#rr_copy').is_visible() and not pg.locator('#rr_del').is_visible() and len(kidspage()['routines']) == 2)
    pg.locator('#rr_save').click(); pg.wait_for_timeout(300)
    saved_routines = kidspage()['routines']; copied = saved_routines[-1]
    check('saving the copy keeps its tasks, days and kids, and leaves the first alone', [r['name'] for r in saved_routines] == ['Bedtime', 'Morning', 'Copy of Bedtime'] and copied['id'] != 'r1'
          and copied['skip'] == {'k2': True} and copied['days'] == allday and copied['prizes'] == ['\U0001F984'] and [x['icon'] for x in copied['tasks']] == [lamp, 'mdi:toothbrush'] and lamp.startswith('mdi:')
          and saved_routines[0]['tasks'][0]['icon'] == 'mdi:tshirt-crew', saved_routines)
    pg.locator('.redit [data-routine="%s"]' % copied['id']).click(); pg.wait_for_timeout(200)
    pg.locator('#rr_del').click(); pg.locator('#rr_del').click(); pg.wait_for_timeout(300)
    pg.locator('.rkid[data-kid="k2"] .rked').click(); pg.wait_for_timeout(200)
    pg.locator('#rk_icon').fill('lamp'); pg.locator('#ic_res5 span').first.wait_for(timeout=5000); pg.locator('#ic_res5 span').first.click()
    check('a kid picture can be searched and picked', pg.locator('#rk_icon').input_value().startswith('mdi:') and pg.locator('#ic_res5 span').count() == 0)
    pg.locator('#rk_cancel').click()
    pg.locator('.redit [data-routine="r1"]').click(); pg.wait_for_timeout(200)
    pg.locator('#rr_del').click()
    check('Delete routine asks first', pg.locator('#rr_del').text_content() == 'Tap again to delete' and len(kidspage()['routines']) == 2)
    pg.locator('#rr_del').click(); pg.wait_for_timeout(300)
    check('the second tap deletes the routine', [r['name'] for r in kidspage()['routines']] == ['Morning'] and pg.locator('.redit [data-routine="r1"]').count() == 0)
    pg.locator('.rkid[data-kid="k2"] .rked').click(); pg.wait_for_timeout(200)
    pg.locator('#rk_colour').select_option('2'); pg.locator('#rk_save').click(); pg.wait_for_timeout(300)
    check('the kid pencil changes the colour', kidspage()['kids'][1]['colour'] == 2 and pg.locator('.rkid.rkc2[data-kid="k2"]').count() == 1)
    check('no script errors on the routines page', not errs, errs)
    b.close()
    # routines on a timer (2026-12-26d): a routine with jump opens its page when it starts; the board changes when it ends
    timed = [{'name': 'Home', 'icon': 'mdi:home', 'columns': [{'w': 0, 'items': [{'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['light.kitchen']}]}]},
             {'name': 'Kids', 'icon': 'mdi:human-child', 'kind': 'routines', 'columns': [], 'kids': [{'id': 'k1', 'name': 'Mia', 'icon': 'x', 'colour': 1}],
              'routines': [{'id': 'r1', 'name': 'Bedtime', 'from': '18:00', 'to': '18:30', 'days': allday, 'skip': {}, 'jump': True, 'tasks': [{'id': 't1', 'label': 'Teeth', 'icon': ''}], 'prizes': []}]}]
    b, pg, errs = page(p, {'ha_pages2': timed, 'ha_page': '0', 'ha_layout': {'style': 'std', 'cal': False}}); pg.clock.install(time='2026-12-28T17:58:30'); open_dashboard(pg)
    check('before a routine starts its page is not shown', pg.locator('#pagebar .pb.sel').get_attribute('aria-label') == 'Home')
    pg.clock.run_for(120000); pg.wait_for_timeout(300)
    check('when a routine with jump starts, its page opens with the tasks', pg.locator('#pagebar .pb.sel').get_attribute('aria-label') == 'Kids' and pg.locator('.rtask').count() == 1)
    pg.clock.run_for(31 * 60000); pg.wait_for_timeout(300)
    check('when it ends, the board says there is nothing to do', pg.locator('.rtask').count() == 0 and 'Nothing to do' in pg.locator('.rkid').inner_text())
    check('no script errors with timed routines', not errs, errs)
    b.close()
    # the board fits the screen (2026-12-27a): tasks shrink, long lists go into two columns, Edit stays full size, short lists keep their size
    def fitpage(taskCount, w=1024, h=768):
        fitpages = [{'name': 'Home', 'icon': 'mdi:home', 'columns': []},
                    {'name': 'Kids', 'icon': 'mdi:human-child', 'kind': 'routines', 'columns': [],
                     'kids': [{'id': 'k1', 'name': 'Mia', 'icon': '\U0001F98A', 'colour': 0}, {'id': 'k2', 'name': 'Leo', 'icon': 'mdi:dog', 'colour': 4}],
                     'routines': [{'id': 'r1', 'name': 'Bedtime', 'from': '00:00', 'to': '23:59', 'days': allday, 'skip': {}, 'jump': False, 'prizes': [],
                                   'tasks': [{'id': 't%d' % i, 'label': 'Brush teeth', 'icon': 'mdi:toothbrush'} for i in range(taskCount)]}]}]
        b, pg, errs = page(p, {'ha_pages2': fitpages, 'ha_page': '1', 'ha_layout': {'style': 'std', 'cal': False}}, w=w, h=h); pg.clock.install(time='2026-12-28T10:00:00'); open_dashboard(pg)
        return b, pg, errs
    TASK_HEIGHT = "document.querySelector('.rtask').offsetHeight"; SCROLLS = "document.documentElement.scrollHeight > window.innerHeight"
    b, pg, errs = fitpage(3)
    check('a short list keeps its full size', pg.evaluate(TASK_HEIGHT) == 74)
    b.close()
    b, pg, errs = fitpage(7)
    gap = pg.evaluate("document.querySelector('#bub').getBoundingClientRect().left - document.querySelector('.rboard').getBoundingClientRect().right")
    check('the bubbles do not cover the board', gap >= 0, gap)
    check('a longer list shrinks to fit without scrolling', 48 <= pg.evaluate(TASK_HEIGHT) < 74 and not pg.evaluate(SCROLLS) and pg.locator('.rtasks.two').count() == 0, pg.evaluate(TASK_HEIGHT))
    pg.set_viewport_size({'width': 768, 'height': 1024}); pg.wait_for_timeout(500)
    check('turning the screen fits it again', pg.evaluate(TASK_HEIGHT) == 74 and not pg.evaluate(SCROLLS), pg.evaluate(TASK_HEIGHT))
    pg.set_viewport_size({'width': 1024, 'height': 768}); pg.wait_for_timeout(500)
    before = pg.evaluate(TASK_HEIGHT); pg.evaluate("document.body.style.paddingBottom = '40px'"); pg.clock.run_for(11000)
    check('the clock tick fits it again when the space changes', pg.evaluate(TASK_HEIGHT) > before, (before, pg.evaluate(TASK_HEIGHT)))
    pg.evaluate("document.body.style.paddingBottom = ''")
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(400)
    check('Edit shows the tasks at full size', pg.evaluate(TASK_HEIGHT) == 74)
    check('no script errors while fitting', not errs, errs)
    b.close()
    b, pg, errs = fitpage(14)
    check('a very long list goes into two columns and fits', pg.locator('.rtasks.two').count() == 2 and pg.evaluate(TASK_HEIGHT) >= 48 and not pg.evaluate(SCROLLS), pg.evaluate(TASK_HEIGHT))
    b.close()
    # the board follows the theme (2026-12-27c): tinted column only in Backyard, sticky notes on the Whiteboard
    looks = {}
    for theme in ['dark', 'board', 'yard']:
        kidpage = [{'name': 'Kids', 'icon': 'mdi:home', 'kind': 'routines', 'columns': [], 'kids': [{'id': 'k1', 'name': 'Mia', 'icon': '', 'colour': 0}],
                    'routines': [{'id': 'r1', 'name': 'Bedtime', 'from': '00:00', 'to': '23:59', 'days': [0, 1, 2, 3, 4, 5, 6], 'skip': {}, 'jump': False, 'prizes': [], 'tasks': [{'id': 't1', 'label': 'Teeth', 'icon': ''}]}]}]
        b, pg, errs = page(p, {'ha_pages2': kidpage, 'ha_layout': {'style': 'std', 'theme': theme, 'cal': False}}); open_dashboard(pg)
        looks[theme] = pg.evaluate("[getComputedStyle(document.querySelector('.rkid')).borderTopWidth, getComputedStyle(document.querySelector('.rtask')).backgroundColor]")
        check('no script errors on the routines page in ' + theme, not errs, errs)
        b.close()
    check('the routines page follows the theme', looks['dark'] == ['1px', 'rgb(30, 37, 43)'] and looks['board'][1] == 'rgb(255, 224, 236)' and looks['yard'][0] == '3px', looks)
    # media page (2026-12-28a): now playing for a Music Assistant speaker, speaker buttons, no media bar on that page
    MEDIA_KITCHEN = {"entity_id": "media_player.kitchen", "state": "idle", "attributes": {"friendly_name": "Kitchen", "supported_features": 152461, "volume_level": 0.2}}
    MEDIA_STATES = mkstates() + [MEDIA_KITCHEN]
    for e in MEDIA_STATES:
        if e['entity_id'] == 'media_player.lounge': e['attributes']['media_content_id'] = 'spotify://track/77'
    mediapages = [{'name': 'Home', 'icon': 'mdi:home', 'columns': []}, {'name': 'Music', 'icon': 'mdi:music', 'kind': 'media', 'columns': []}]
    b, pg, errs = page(p, {'ha_pages2': mediapages, 'ha_page': '0', 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge', 'media_player.kitchen']}}, states=MEDIA_STATES); open_dashboard(pg)
    check('the media bar shows on other pages', pg.locator('#bar').is_visible())
    pg.locator('#pagebar .pb[aria-label="Music"]').click(); pg.wait_for_timeout(600)
    check('a media page shows what the playing speaker plays', 'Golden Hour' in pg.locator('#mnow .mpx-title').inner_text() and 'Lounge' in pg.locator('#mnow .tab.sel').inner_text() and pg.locator('#mnow .tab').count() == 2)
    check('the media bar is hidden on the media page', not pg.locator('#bar').is_visible())
    check('the media page has a filled progress bar', pg.locator('#mnow .mpx-fill').evaluate('n => parseFloat(n.style.width)') > 0)
    harness.calls.clear(); pg.locator('#mnow [aria-label="Pause"]').click(); pg.wait_for_timeout(200)
    check('its controls work', any(c[0] == 'media_player/media_pause' and 'lounge' in c[1] for c in harness.calls), harness.calls)
    pg.locator('#mnow .tab', has_text='Kitchen').click(); pg.wait_for_timeout(200)
    check('a speaker button switches speaker and is remembered', 'Kitchen' in pg.locator('#mnow .tab.sel').inner_text() and pg.evaluate("localStorage.getItem('ha_media_speaker')") == 'media_player.kitchen')
    # pins (2026-12-28b)
    def musicpins(): return json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[1].get('pins', [])
    check('a media page without pins says how to add them', 'No pins yet' in pg.locator('#mwall').inner_text())
    pg.locator('#mnow [aria-label="Search"]').click(); pg.fill('#ms_q', 'kacey'); pg.locator('#ms_go').click(); pg.wait_for_timeout(500)
    pg.locator('#ms_l [aria-label="Pin Slow Burn"]').click(); pg.locator('#ms_l [aria-label="Pin Kacey FM"]').click(); pg.locator('#ms_l [aria-label="Pin Butterflies"]').click()
    pg.locator('#ms_l [aria-label="Unpin Butterflies"]').click(); pg.locator('#ms_close').click(); pg.wait_for_timeout(300)
    check('search results can be pinned and unpinned', [(x['uri'], x['type'], x['artist']) for x in musicpins()] == [('spotify://track/1', 'track', 'Kacey Musgraves'), ('tunein://radio/1', 'radio', '')], musicpins())
    check('pins show as covers, with an icon when there is no picture', pg.locator('.mpin').count() == 2 and pg.locator('.mpin img').count() == 1 and pg.locator('.mpin .mdi-music-note').count() == 1)
    pg.locator('.mfilters .tab', has_text='Radio').click()
    check('the filters narrow the pins by type', pg.locator('.mpin').count() == 1 and 'Kacey FM' in pg.locator('.mpin').inner_text())
    pg.locator('.mfilters .tab', has_text='All').click(); harness.calls.clear(); pg.locator('.mpin').first.click(); pg.wait_for_timeout(300)
    sent = [json.loads(c[1]) for c in harness.calls if c[0] == 'music_assistant/play_media']
    check('tapping a pin plays it on the picked speaker in place of the queue', sent == [{'entity_id': 'media_player.kitchen', 'media_id': 'spotify://track/1', 'media_type': 'track', 'enqueue': 'replace'}], sent)
    pg.locator('#mnow .tab', has_text='Lounge').click(); pg.wait_for_timeout(200); pg.locator('#mnow [aria-label="Pin Golden Hour"]').click(); pg.wait_for_timeout(200)
    check('the song playing now can be pinned', musicpins()[-1]['uri'] == 'spotify://track/77' and pg.locator('.mpin').count() == 3 and pg.locator('#mnow [aria-label="Unpin Golden Hour"]').count() == 1)
    pg.reload(); open_dashboard(pg)
    check('pins are kept after a reload', pg.locator('.mpin').count() == 3)
    check('starting up on the media page draws it, on the playing speaker', pg.locator('#mnow .tab.sel').count() == 1 and 'Lounge' in pg.locator('#mnow .tab.sel').inner_text())
    pg.locator('#pagebar .pb[aria-label="Home"]').click(); pg.wait_for_timeout(400)
    check('the media bar comes back on other pages', pg.locator('#bar').is_visible())
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300); pg.locator('#pagebar .pbedit').click(); pg.wait_for_timeout(200)
    pg.locator('#p_kind').select_option('media'); pg.locator('#p_save').click(); pg.wait_for_timeout(300)
    check('a page can be switched to Media', json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[0].get('kind') == 'media' and pg.locator('#mnow').count() == 1)
    check('no script errors on the media page', not errs, errs)
    b.close()
    # Media controls (2026-12-28d): simple by default, the rest behind a button; Everything brings them back
    b, pg, errs = page(p, {'ha_pages2': [{'name': 'Music', 'icon': 'mdi:music', 'kind': 'media', 'columns': []}], 'ha_layout': {'style': 'std', 'theme': 'yard', 'cal': False, 'mbPlayers': ['media_player.lounge']}}); open_dashboard(pg)
    check('simple controls: previous, pause and next, with icon buttons', pg.locator('#mnow .mpx-ctl .rb').count() == 3 and [x.get_attribute('aria-label') for x in pg.locator('#mnow .mpx-more .btn').all()] == ['Search', 'Queue', 'More controls'] and pg.locator('#mnow .mqn').count() == 0)
    pg.locator('#mnow [aria-label="Queue"]').click(); pg.wait_for_timeout(300)
    check('the Queue icon opens the queue', pg.locator('#mq').is_visible()); pg.locator('#mq_close').click()
    pg.locator('#mnow [aria-label="More controls"]').click(); pg.wait_for_timeout(300)
    check('More controls opens the full media pop-up', pg.locator('#mpl .mpx-ctl .rb').count() > 3 and pg.locator('#mpl .btn', has_text='Browse').count() == 1); pg.locator('#mpl_close').click()
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300); pg.locator('#pagebar .pbedit').click(); pg.wait_for_timeout(200)
    check('the page settings show Media controls only for a media page', pg.locator('#p_mediactl').input_value() == 'simple' and pg.locator('#p_mediactl').is_visible())
    pg.locator('#p_kind').select_option('cards'); hidden = not pg.locator('#p_mediactl').is_visible(); pg.locator('#p_kind').select_option('media')
    pg.locator('#p_mediactl').select_option('all'); pg.locator('#p_save').click(); pg.wait_for_timeout(300)
    check('Everything shows all the controls on the page', hidden and pg.locator('#mnow .mpx-ctl .rb').count() > 3 and pg.locator('#mnow .btn', has_text='Browse').count() == 1)
    check('no script errors with the media controls', not errs, errs)
    b.close()
    # the pins scroll on their own (2026-12-28e)
    manypins = [{'uri': 'spotify://album/%d' % i, 'type': 'album' if i % 2 else 'playlist', 'name': 'Album %d' % i, 'artist': 'Someone', 'image': ''} for i in range(40)]
    scrollpages = [{'name': 'Home', 'icon': 'mdi:home', 'columns': []}, {'name': 'Music', 'icon': 'mdi:music', 'kind': 'media', 'pins': manypins, 'columns': [{'w': 0, 'items': [{'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['media_player.lounge']}]}]}]
    for theme in ['dark', 'yard']:
        b, pg, errs = page(p, {'ha_pages2': scrollpages, 'ha_page': '1', 'ha_layout': {'style': 'std', 'theme': theme, 'cal': True, 'calmode': 'head', 'mbPlayers': ['media_player.lounge']}}); open_dashboard(pg)
        PINS = "document.querySelector('.mlist')"
        for turn, w, h in [('landscape', 1024, 768), ('portrait', 768, 1024)]:
            pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_timeout(500)
            fit = pg.evaluate("[document.documentElement.scrollHeight - innerHeight, %s.scrollHeight - %s.clientHeight, %s.scrollWidth - %s.clientWidth]" % (PINS, PINS, PINS, PINS))
            check('%s, %s: only the pins scroll, and not sideways' % (theme, turn), fit[0] <= 0 and fit[1] > 200 and fit[2] <= 0, fit)
        pg.mouse.move(400, 800); pg.mouse.wheel(0, 300); pg.wait_for_timeout(300); at = pg.evaluate(PINS + ".scrollTop")
        pg.evaluate("window.dispatchEvent(new Event('focus'))"); pg.wait_for_timeout(5500)
        check('%s: the pins scroll and stay put through updates' % theme, at > 100 and pg.evaluate(PINS + ".scrollTop") == at, at)
        pg.locator('.mfilters .tab', has_text='Albums').click(); pg.wait_for_timeout(200)
        check('%s: a filter starts at the top' % theme, pg.evaluate(PINS + ".scrollTop") == 0 and pg.locator('.mpin').count() == 20)
        pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(400)
        check('%s: in Edit the whole page scrolls' % theme, pg.locator('.mlist.scrolls').count() == 0 and pg.evaluate("document.documentElement.scrollHeight - innerHeight") > 200)
        check('no script errors with many pins in ' + theme, not errs, errs)
        b.close()
    # wherever the list is cut, a heading or part of a row shows that there is more (2026-12-31b)
    mixpins = [{'uri': 'x://%s/%d' % (kind, i), 'type': kind, 'name': 'Pin %d' % i, 'artist': '', 'image': ''} for kind in ['playlist', 'album', 'track'] for i in range(5)]
    b, pg, errs = page(p, {'ha_pages2': [{'name': 'Music', 'icon': 'mdi:music', 'kind': 'media', 'pins': mixpins, 'columns': []}, {'name': 'Home', 'icon': 'mdi:home', 'columns': [{'w': 0, 'items': [{'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['media_player.lounge']}]}]}], 'ha_page': '0', 'ha_layout': {'style': 'std', 'theme': 'yard', 'cal': True, 'calmode': 'head', 'mbPlayers': ['media_player.lounge']}}); open_dashboard(pg)
    plain = []
    for height in range(640, 1000, 12):
        pg.set_viewport_size({'width': 1024, 'height': height}); pg.wait_for_timeout(330)
        hint = pg.evaluate("""(function () {
          var list = document.querySelector('.mlist'), end = list.getBoundingClientRect().bottom, lastTile = 0, heading = 0, cut = false;
          if (list.className.indexOf('scrolls') < 0) { return 'all'; }
          [].forEach.call(list.querySelectorAll('.mpin'), function (tile) { var box = tile.getBoundingClientRect(); if (box.top < end) { lastTile = Math.max(lastTile, box.top); if (box.bottom > end + 5) { cut = true; } } });
          [].forEach.call(list.querySelectorAll('.mphead'), function (head) { var box = head.getBoundingClientRect(); if (box.bottom <= end + 1) { heading = box.top; } });
          return cut || heading > lastTile;
        })()""")
        if not hint: plain.append(height)
    check('the end of the list always shows that there is more', not plain, plain)
    check('no script errors while resizing the media page', not errs, errs)
    b.close()
    # badges and the cards in a group pop-up share the pins' dragging (2026-12-31c)
    b, pg, errs = page(p, {'ha_defhid': '1', 'ha_hidden': {x: False for x in ['light.kitchen', 'light.lounge_lamp', 'light.bedroom', 'switch.coffee', 'lock.front', 'cover.blinds']},
          'ha_groups': ['Tile'], 'ha_gcfg': {'Tile': {'mode': 'tile'}}, 'ha_layout': {'style': 'std', 'cal': False},
          'ha_cards': dict([(x, {'size': 'badge'}) for x in ['light.kitchen', 'light.lounge_lamp', 'light.bedroom']] + [(x, {'group': 'Tile'}) for x in ['switch.coffee', 'lock.front', 'cover.blinds']])}); open_dashboard(pg)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(400)
    for area, card, where in [('#bpstrip', '.bpill', 'a badge in the strip'), ('#grp_b', '.tile', 'a card in a group pop-up')]:
        if area == '#grp_b': pg.locator('.gtile[data-g="Tile"]').click(); pg.wait_for_timeout(500)
        def ids(): return pg.evaluate("function (selector) { return [].map.call(document.querySelectorAll(selector), function (tile) { return tile.getAttribute('data-id'); }); }", area + ' ' + card)
        before = ids(); first, last = pg.locator(area + ' ' + card).first.bounding_box(), pg.locator(area + ' ' + card).last.bounding_box()
        pg.mouse.move(first['x'] + first['width'] / 2, first['y'] + first['height'] / 2); pg.mouse.down(); pg.mouse.move(first['x'] + first['width'] / 2 + 20, first['y'] + first['height'] / 2 + 4, steps=3); pg.mouse.move(last['x'] + last['width'] - 6, last['y'] + last['height'] / 2, steps=8)
        marker = pg.locator('.dmark').bounding_box(); pg.mouse.up(); pg.wait_for_timeout(600)
        check(where + ' drags to the end, with the line beside the last one', len(before) == 3 and ids() == before[1:] + before[:1] and marker and abs(marker['y'] - last['y']) < 3, [before, ids(), marker, last])
    check('no script errors dragging badges and pop-up cards', not errs, errs)
    b.close()
    # pins: hold for options, and Edit (2026-12-28c)
    editpins = [{'uri': 'spotify://%s/%d' % (kind, i), 'type': kind, 'name': title, 'artist': '', 'image': ''} for i, (kind, title) in enumerate([('album', 'Rumours'), ('playlist', 'Bedtime mix'), ('album', 'Blue'), ('track', 'Slow Burn'), ('album', 'Jagged')])]
    b, pg, errs = page(p, {'ha_pages2': [{'name': 'Music', 'icon': 'mdi:music', 'kind': 'media', 'columns': [], 'pins': editpins}], 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge']}}); open_dashboard(pg)
    def hold(selector):
        spot = pg.locator(selector).bounding_box(); pg.mouse.move(spot['x'] + 40, spot['y'] + 40); pg.mouse.down(); pg.wait_for_timeout(800); pg.mouse.up(); pg.wait_for_timeout(200)
    check('pins sit under a heading with an icon per type, in order', pg.locator('.mphead b').all_inner_texts() == ['Playlists', 'Albums', 'Songs'] and pg.locator('.mphead .mdi-album').count() == 1
          and pg.locator('.mpins[data-type="album"] .mpname').all_inner_texts() == ['Rumours', 'Blue', 'Jagged'] and pg.locator('.mfilters .tab').all_inner_texts() == ['All', 'Playlists', 'Albums', 'Songs'])
    pg.locator('.mfilters .tab', has_text='Albums').click(); check('one filter shows no headings', pg.locator('.mphead').count() == 0 and pg.locator('.mpin').count() == 3); pg.locator('.mfilters .tab', has_text='All').click()
    harness.calls.clear(); hold('.mpin >> nth=0')
    check('holding a pin shows its options and plays nothing', pg.locator('#pinopt').is_visible() and pg.locator('#pinopt_l .btn').all_inner_texts() == ['Play now', 'Shuffle', 'Play next', 'Add to queue', 'Unpin'] and not any('play_media' in c[0] for c in harness.calls))
    pg.locator('#pinopt_l .btn', has_text='Shuffle').click(); pg.wait_for_timeout(400)
    sent = [c[0] + ' ' + json.loads(c[1]).get('enqueue', '') for c in harness.calls if 'shuffle' in c[0] or 'play_media' in c[0]]
    check('Shuffle turns shuffle on, then plays', sent == ['media_player/shuffle_set ', 'music_assistant/play_media replace'], sent)
    harness.calls.clear(); hold('.mpins[data-type="track"] .mpin')
    check('a song has no Shuffle', pg.locator('#pinopt_l .btn', has_text='Shuffle').count() == 0)
    pg.locator('#pinopt_l .btn', has_text='Play next').click(); pg.wait_for_timeout(300)
    check('Play next keeps the queue', [json.loads(c[1])['enqueue'] for c in harness.calls if 'play_media' in c[0]] == ['next'])
    hold('.mpins[data-type="playlist"] .mpin'); pg.locator('#pinopt_l .munpin').click()
    check('Unpin asks first', pg.locator('#pinopt').is_visible() and 'again' in pg.locator('#pinopt_l .munpin').inner_text() and pg.locator('.mpin').count() == 5)
    kept = pg.evaluate("localStorage.getItem('ha_pages2')"); pg.locator('#pinopt_l .munpin').click(); pg.wait_for_timeout(200)
    check('the second tap unpins it and its heading goes', not pg.locator('#pinopt').is_visible() and pg.locator('.mpin').count() == 4 and pg.locator('.mphead b').all_inner_texts() == ['Albums', 'Songs'])
    pg.evaluate("function (saved) { localStorage.setItem('ha_pages2', saved); }", kept); pg.reload(); open_dashboard(pg)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300)
    def pinnames(): return [x['name'] for x in json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))[0]['pins']]
    first, third = pg.locator('.mpins[data-type="album"] .mpin').nth(0).bounding_box(), pg.locator('.mpins[data-type="album"] .mpin').nth(2).bounding_box()
    pg.mouse.move(first['x'] + 40, first['y'] + 60); pg.mouse.down(); pg.mouse.move(first['x'] + 80, first['y'] + 60, steps=3); pg.mouse.move(third['x'] + third['width'] - 15, third['y'] + 60, steps=8); pg.mouse.up(); pg.wait_for_timeout(500)
    pg.wait_for_timeout(100); check('the floating copy and the marker go after the drop', pg.locator('.dragc').count() == 0 and pg.locator('.dmark').count() == 0)
    check('dragging a pin in Edit moves it within its group', pinnames() == ['Blue', 'Bedtime mix', 'Jagged', 'Slow Burn', 'Rumours'] and not pg.locator('#pined').is_visible(), pinnames())
    def drag_pin(from_box, x, y):          # returns what shows half way: the copy, the marker and the order on screen
        pg.wait_for_timeout(500); before = pinnames(); shown = pg.locator('.mpname').all_inner_texts()
        pg.mouse.move(from_box['x'] + 40, from_box['y'] + 60); pg.mouse.down(); pg.mouse.move(from_box['x'] + 60, from_box['y'] + 60, steps=3); pg.mouse.move(x, y, steps=8)
        half = (pg.locator('.dragc').count(), pg.locator('.dmark').is_visible(), pg.locator('.mlist .mpname').all_inner_texts() == shown)
        pg.mouse.up(); pg.wait_for_timeout(500); return half, pinnames() == before
    third = pg.locator('.mpins[data-type="album"] .mpin').nth(2).bounding_box(); song = pg.locator('.mpins[data-type="track"] .mpin').bounding_box()
    check('a pin floats, a line marks its place and the others stay still; back where it was changes nothing',
          drag_pin(third, third['x'] + 90, third['y'] + 70) == ((1, True, True), True))
    check('a pin let go over another group goes back', drag_pin(third, song['x'] + 40, song['y'] + 60) == ((1, False, True), True))
    pg.wait_for_timeout(500)
    pg.locator('.mpin').first.click(); pg.locator('#pined_name').fill('Sleepy songs'); pg.locator('#pined_save').click(); pg.wait_for_timeout(200)
    check('tapping a pin in Edit renames it', pinnames()[1] == 'Sleepy songs')
    pg.locator('[aria-label="Remove Slow Burn"]').click(); still = pinnames()
    pg.locator('[aria-label="Remove Slow Burn"]').click(); pg.wait_for_timeout(200)
    check('removing a pin takes two taps', len(still) == 5 and pinnames() == ['Blue', 'Sleepy songs', 'Jagged', 'Rumours'])
    pg.locator('.madd').click(); pg.wait_for_timeout(200)
    check('+ Pin opens the search', pg.locator('#ms').is_visible())
    check('no script errors with pins', not errs, errs)
    b.close()
    # settings in place while editing (2026-12-11k): pencils on the calendar, the corner buttons and a placeholder media bar
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': True, 'mbPlayers': ['media_player.lounge']}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(600)
    check('Edit shows every corner button with a pencil', pg.locator('#bub .bb').count() == 4 and pg.locator('#bub .bb .bpen').count() == 4)
    check('Edit shows the media bar as a placeholder', pg.locator('#bar').is_visible() and 'Media bar' in pg.locator('#bar').text_content())
    check('the calendar has a pencil in Edit', pg.locator('#cal_pen').is_visible() and not pg.locator('#calph').is_visible())
    pg.locator('#bub .bb[aria-label="Timers settings"]').click(); pg.wait_for_timeout(300)
    check('the timer pencil opens the timer settings with the corner position', pg.locator('#ipm').is_visible() and pg.locator('#ipm_t').text_content() == 'Timers'
          and pg.locator('#ipm #l_timerBubble').count() == 1 and pg.locator('#ipm #l_bside').count() == 1)
    pg.locator('#l_timerBubble').select_option('0'); pg.wait_for_timeout(300)
    check('a corner button switched off shows faintly', 'eoff' in (pg.locator('#bub .bb[aria-label="Timers settings"]').get_attribute('class') or ''))
    pg.locator('#ipm_close').click(); pg.wait_for_timeout(200)
    check('closing puts the controls back in their hidden holder', pg.locator('#setpark #l_timerBubble').count() == 1 and pg.locator('#setpark #l_bside').count() == 1 and pg.locator('#ipm_b').inner_html() == '')
    pg.locator('#bar').click(); pg.wait_for_timeout(300)
    check('tapping the media bar opens the media settings', pg.locator('#ipm_t').text_content() == 'Media' and pg.locator('#ipm #l_mbar').count() == 1 and pg.locator('#ipm #mbpick').count() == 1)
    pg.locator('#l_mbar').select_option('0'); pg.wait_for_timeout(300)
    check('the media bar placeholder is faint when off', 'eoff' in (pg.locator('#bar').get_attribute('class') or '') and 'Off' in pg.locator('#bar').text_content())
    pg.locator('#l_mbar').select_option('1'); pg.locator('#ipm_close').click(); pg.locator('#cal_pen').click(); pg.wait_for_timeout(300)
    check('the calendar pencil opens calendar and clock settings', pg.locator('#ipm_t').text_content() == 'Calendar and clock' and pg.locator('#ipm #l_calmode').count() == 1 and pg.locator('#ipm #l_clock').count() == 1)
    pg.locator('#ipm_calpage').uncheck(); pg.wait_for_timeout(300)
    pages = pg.evaluate('JSON.parse(localStorage.getItem("ha_pages2"))')
    check('Show the calendar on this page saves to the page', pages[0].get('calendar') is False, pages[0])
    pg.locator('#ipm_close').click(); pg.wait_for_timeout(200)
    check('a hidden calendar leaves a placeholder in Edit', pg.locator('#calph').is_visible() and 'hidden on this page' in pg.locator('#calph').text_content() and not pg.locator('#cal').is_visible())
    pg.locator('#calph').click(); pg.wait_for_timeout(200)
    check('the placeholder opens the calendar settings', pg.locator('#ipm').is_visible() and pg.locator('#ipm_calpage').is_visible())
    pg.locator('#ipm_close').click(); pg.locator('#done').click(); pg.wait_for_timeout(500)
    check('after Edit the bar is the real one and the placeholders go', 'Media bar' not in (pg.locator('#bar').text_content() or '') and not pg.locator('#calph').is_visible()
          and 'eoff' not in (pg.locator('#bar').get_attribute('class') or ''))
    check('no script errors with settings in place', not errs, errs)
    b.close()
    # the settings pop-up with tabs (2026-12-11l): Settings beside Done in Edit, Look and the rest moved out of the Edit sections
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    check('Settings is not beside the menu outside Edit', not pg.locator('#setbtn').is_visible())
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(400)
    check('Edit shows a cog beside Done in place of the menu', pg.locator('#setbtn').is_visible() and pg.locator('#setbtn i.mdi-cog').count() == 1 and pg.locator('#done').is_visible() and not pg.locator('#menu').is_visible())
    check('Edit shows only the hint line above the cards', pg.locator('#editbar select, #editbar details, #editbar button').count() == 0 and pg.locator('#editbar p').count() == 1)
    pg.locator('#setbtn').click(); pg.wait_for_timeout(300)
    check('Settings opens on Connection the first time', pg.locator('#cfg').is_visible() and pg.locator('#cfgp_conn').is_visible() and pg.locator('#cfg_tabs .tab.sel').text_content() == 'Connection')
    pg.locator('#cfg_tabs [data-tab=look]').click(); pg.wait_for_timeout(200)
    check('the Look tab shows the Look settings only', pg.locator('#l_theme').is_visible() and not pg.locator('#url').is_visible() and pg.locator('#cfg_done').text_content() == 'Done' and not pg.locator('#cancel').is_visible())
    pg.locator('#l_theme').select_option('light'); pg.wait_for_timeout(300)
    check('a Look change applies at once', 'light' in (pg.evaluate('document.documentElement.className') or '') and json.loads(pg.evaluate("localStorage.getItem('ha_layout')")).get('theme') == 'light')
    pg.locator('#cfg_tabs [data-tab=dim]').click(); pg.wait_for_timeout(200)
    check('Night dimming tab shows its settings', pg.locator('#l_dim').is_visible() and not pg.locator('#l_theme').is_visible())
    pg.locator('#cfg_done').click(); pg.wait_for_timeout(200)
    pg.locator('#done').click()
    check('the menu is back after Done', pg.locator('#menu').is_visible() and not pg.locator('#setbtn').is_visible())
    pg.locator('#menu').click(); pg.locator('#gear').click(); pg.wait_for_timeout(300)
    check('Settings reopens on the tab used last', pg.locator('#cfg_tabs .tab.sel').text_content() == 'Night dimming' and pg.locator('#cfgp_dim').is_visible())
    check('no script errors in the settings pop-up', not errs, errs)
    b.close()
    # a 2x2 card keeps the page's text size (2026-12-11n: the temperature's .big rule used to make it 40 px); the Modern temperature stays large
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False, 'climate.ac': False}, 'ha_cards': {'light.kitchen': {'size': 'big'}}, 'ha_layout': {'style': 'modern', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    sizes = pg.evaluate("[getComputedStyle(document.querySelector('.tile.big')).fontSize, getComputedStyle(document.querySelector('.tile.big .nm')).fontSize, getComputedStyle(document.querySelector('.bigtemp')).fontSize]")
    check('a 2x2 card has normal text with a larger name, and the Modern temperature is still large', sizes == ['16px', '19.2px', '40px'], sizes)
    b.close()
    # statues poses switched off: the banner is only FREEZE!; the media settings' Choose poses pop-up turns single poses off (2026-12-15b)
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge'], 'statuesPoses': False}}
    b, pg, errs = page(p, ls); pg.clock.install(time='2026-12-09T10:00:00'); pg.add_init_script('Math.random = function () { return 0; };'); open_dashboard(pg)
    pg.locator('#bub .bb[aria-label="Media"]').click(); pg.wait_for_timeout(500)
    pg.locator('#mpl [aria-label="Musical statues"]').click(); pg.wait_for_timeout(300); pg.clock.run_for(10500); pg.wait_for_timeout(300)
    check('with poses off the freeze shows only FREEZE!', pg.locator('#statban').is_visible() and not pg.locator('#statban_or').is_visible() and not pg.locator('#statban_pose').is_visible())
    pg.clock.run_for(5000); pg.wait_for_timeout(300); pg.locator('#mpl_close').click(); pg.locator('#bar [aria-label="Stop musical statues"]').click(); pg.wait_for_timeout(300)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(500); pg.locator('#bar').click(); pg.wait_for_timeout(300)
    check('the media settings hide Choose poses while poses are off', pg.locator('#ipm #l_statuesPoses').count() == 1 and not pg.locator('#statpose_open').is_visible())
    pg.locator('#l_statuesPoses').select_option('1'); pg.wait_for_timeout(300)
    check('turning poses on shows Choose poses (40 of 40)', pg.locator('#statpose_open').is_visible() and pg.locator('#statpose_open').text_content() == 'Choose poses (40 of 40)', pg.locator('#statpose_open').text_content())
    pg.locator('#statpose_open').click(); pg.wait_for_timeout(300)
    check('Choose poses opens a pop-up of 40 poses above the media settings', pg.locator('#statpose').is_visible() and pg.locator('#statpose_grid button').count() == 40)
    pg.locator('#statpose_grid button[aria-label="Elephant"]').click(); pg.wait_for_timeout(200)
    saved = json.loads(pg.evaluate("localStorage.getItem('ha_layout')"))
    check('tapping a pose turns it off and saves it', 'off' in pg.locator('#statpose_grid button[aria-label="Elephant"]').get_attribute('class') and saved.get('statuesPosesOff') == ['\U0001F418'] and saved.get('statuesPoses') is True, saved.get('statuesPosesOff'))
    pg.locator('#statpose_close').click(); pg.wait_for_timeout(200)
    check('the Choose poses button counts what is on', pg.locator('#statpose_open').text_content() == 'Choose poses (39 of 40)' and not pg.locator('#statpose').is_visible())
    check('no script errors with statues poses', not errs, errs)
    b.close()
    # musical statues: switched on in the media pop-up, freezes the music with a banner, the bar's button switches it off
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge']}}
    b, pg, errs = page(p, ls); pg.clock.install(time='2026-12-09T10:00:00'); pg.add_init_script('Math.random = function () { return 0; };'); open_dashboard(pg)
    pg.locator('#bub .bb[aria-label="Media"]').click(); pg.wait_for_timeout(500)
    harness.calls.clear(); pg.locator('#mpl [aria-label="Musical statues"]').click(); pg.wait_for_timeout(300)
    check('statues shows its button in the media bar', pg.locator('#bar [aria-label="Stop musical statues"]').is_visible())
    pg.clock.run_for(10500); pg.wait_for_timeout(300)
    check('statues pauses the music with a FREEZE banner', any(c[0] == 'media_player/media_pause' for c in harness.calls) and pg.locator('#statban').is_visible(), harness.calls)
    check('the freeze shows FREEZE!, or, and a pose to copy (2026-12-15b)', pg.locator('#statban_or').is_visible() and pg.locator('#statban_pose').text_content() == '\U0001F483', pg.locator('#statban_pose').text_content())
    pg.clock.run_for(5000); pg.wait_for_timeout(300)
    check('statues plays again after the freeze', any(c[0] == 'media_player/media_play' for c in harness.calls) and not pg.locator('#statban').is_visible(), harness.calls)
    pg.clock.run_for(10500); pg.wait_for_timeout(300)
    check('the next freeze never repeats the last pose', pg.locator('#statban').is_visible() and pg.locator('#statban_pose').text_content() == '\U0001F418', pg.locator('#statban_pose').text_content())
    pg.clock.run_for(5000); pg.wait_for_timeout(300)
    pg.locator('#mpl_close').click(); pg.locator('#bar [aria-label="Stop musical statues"]').click(); pg.wait_for_timeout(300)
    check('tapping the bar button ends statues with a notice', pg.locator('#statnote').is_visible() and pg.locator('#bar [aria-label="Stop musical statues"]').count() == 0)
    check('no script errors with musical statues', not errs, errs)
    b.close()
    # Tap outside a pop-up: the month calendar closes, Add event (needs a button) stays, a drag from inside the box never closes
    ls = {'ha_defhid': '1', 'ha_hidden': {'light.kitchen': False}, 'ha_cards': {}, 'ha_layout': {'style': 'std', 'cal': 'calendar.family', 'calmode': 'head', 'bside': 'r'}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pg.locator('#bub .bb[aria-label="Calendar"]').click(); pg.wait_for_timeout(500)
    box = pg.locator('#calm .box').bounding_box()
    pg.mouse.move(box['x'] + 40, box['y'] + 40); pg.mouse.down(); pg.mouse.move(5, 5); pg.mouse.up()
    check('a drag from inside the box out to the dark area keeps the month open', pg.locator('#calm').is_visible())
    pg.mouse.click(5, 5); pg.wait_for_timeout(200)
    check('tapping outside the month pop-up closes it', not pg.locator('#calm').is_visible())
    pg.locator('#bub .bb[aria-label="Calendar"]').click(); pg.wait_for_timeout(500)
    if pg.locator('#calm_add').is_visible():
        pg.locator('#calm_add').click(); pg.wait_for_timeout(300); pg.mouse.click(5, 5); pg.wait_for_timeout(200)
        check('tapping outside Add event keeps it open', pg.locator('#cae').is_visible())
    check('no script errors with tap outside to close', not errs, errs)
    b.close()
    # Connection settings: the saved token is never shown; Replace token brings back an empty field
    b, pg, errs = page(p, {'ha_defhid': '1'}); open_dashboard(pg)
    pg.evaluate("document.getElementById('gear').click()"); pg.wait_for_timeout(300)
    check('saved token is hidden behind "Token saved"', pg.locator('#tokline').is_visible() and not pg.locator('#tok').is_visible() and 'ends' in pg.locator('#toksaved').text_content())
    check('Settings button says Done with no edits, and no Cancel', pg.locator('#cfg_done').text_content() == 'Done' and not pg.locator('#cancel').is_visible())
    pg.locator('#url').fill('http://example.invalid:8123'); pg.wait_for_timeout(100)
    check('editing the address turns Done into Save and shows Cancel', pg.locator('#cfg_done').text_content() == 'Save' and pg.locator('#cancel').is_visible())
    pg.locator('#cancel').click(); pg.wait_for_timeout(200)
    check('Cancel closes without saving the address', not pg.locator('#cfg').is_visible() and pg.evaluate("localStorage.getItem('ha_url')") != 'http://example.invalid:8123')
    pg.evaluate("document.getElementById('gear').click()"); pg.wait_for_timeout(300)
    check('reopening after Cancel shows the saved address and Done', pg.locator('#url').input_value() != 'http://example.invalid:8123' and pg.locator('#cfg_done').text_content() == 'Done')
    pg.locator('#cfg_done').click(); pg.wait_for_timeout(300)
    check('Done without a new token keeps the stored one', pg.evaluate("localStorage.getItem('ha_token')") == 'x' and not pg.locator('#cfg').is_visible())
    pg.evaluate("document.getElementById('gear').click()"); pg.wait_for_timeout(300)
    pg.locator('#tokreplace').click()
    check('Replace token shows an empty field', pg.locator('#tok').is_visible() and pg.locator('#tok').input_value() == '' and not pg.locator('#tokline').is_visible())
    pg.locator('#tok').fill('newtoken1234'); pg.locator('#cfg_tabs [data-tab=look]').click(); pg.wait_for_timeout(100)
    check('Save stays on another tab', pg.locator('#cfg_done').text_content() == 'Save')
    pg.locator('#cfg_done').click(); pg.wait_for_timeout(300)
    check('Save from the Look tab stores a pasted token', pg.evaluate("localStorage.getItem('ha_token')") == 'newtoken1234')
    pg.evaluate("document.getElementById('gear').click()"); pg.wait_for_timeout(300)
    check('the new token shows only its last four characters', pg.locator('#toksaved').text_content().endswith('1234)') and pg.locator('#tok').input_value() == '')
    check('no script errors in Connection settings', not errs, errs)
    b.close()
    # pages: the older separate records become page 1, saved as one ha_pages record; backups hold pages; clean-up looks at every page
    ls = {'ha_hidden': {'light.kitchen': False, 'light.lounge_lamp': False, 'sensor.temp': False, 'climate.ac': True},
          'ha_order': {'sensor.temp': 5, 'light.kitchen': 30, 'g:Lights': 20, 's:s1': 40},
          'ha_groups': ['Lights', 'Empty'], 'ha_gcfg': {'Lights': {'mode': 'tile', 'w': 2, 'stack': 's1'}, 'Empty': {'mode': 'box', 'w': 3}},
          'ha_stacks': ['s1'], 'ha_scfg': {'s1': {'name': 'Left', 'w': 1}},
          'ha_cards': {'light.lounge_lamp': {'group': 'Lights', 'name': 'Lamp'}, 'light.kitchen': {'stack': 's1'}}, 'ha_layout': {'style': 'std', 'cal': False}}
    b, pg, errs = page(p, ls); open_dashboard(pg)
    pages = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')") or 'null')
    want = [{'name': 'Home', 'icon': 'mdi:home', 'columns': [
             {'w': 0, 'items': [{'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['sensor.temp']}, {'group': 'Empty', 'w': 3, 'items': []}]},
             {'w': 1, 'items': [{'group': 'Lights', 'mode': 'tile', 'items': ['light.lounge_lamp']}, {'group': 'Cards 2', 'nohead': True, 'w': 0, 'items': ['light.kitchen']}]}]}]
    check('older records become page 1 in ha_pages2: loose cards in a header-less group, the stack a column', pages == want, pages)
    cards = json.loads(pg.evaluate("localStorage.getItem('ha_cards')"))
    check('card settings are stored without group or stack', cards == {'light.lounge_lamp': {'name': 'Lamp'}}, cards)
    check('the converted page shows the same cards', pg.locator('.gtile').count() == 1 and pg.locator('.gcol').count() == 2 and pg.locator('.tile[data-id], #grid .tile').count() >= 2)
    c1, grid = pg.locator('.gcol[data-c="c1"]').bounding_box(), pg.locator('#grid').bounding_box()
    check('the converted column 1 is full width, like the old page', abs(c1['width'] - grid['width']) < 2, (c1, grid))
    check('domain tabs are gone', pg.locator('#tabs').count() == 0)
    pg.reload(); open_dashboard(pg)
    check('a reload keeps the pages record as it was', json.loads(pg.evaluate("localStorage.getItem('ha_pages2')")) == want)
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('bkbtn').click()"); pg.wait_for_timeout(200)
    backup = json.loads(pg.locator('#bk_t').input_value())
    check('a backup holds layout, cards and pages only', sorted(backup.keys()) == ['cards', 'layout', 'pages'] and backup['pages'] == want, backup.keys())
    old = {'layout': {'style': 'std', 'cal': False}, 'cards': {'climate.ac': {'group': 'Heat'}}, 'show': ['climate.ac', 'light.kitchen'], 'hide': ['sensor.temp'],
           'order': {'light.kitchen': 10, 'g:Heat': 20}, 'groups': ['Heat'], 'gcfg': {'Heat': {'mode': 'box', 'w': 1}}, 'stacks': [], 'scfg': {}}
    pg.locator('#bk_t').fill(json.dumps(old)); pg.locator('#bk_apply').click(); pg.wait_for_timeout(400)
    pages = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))
    check('an older backup becomes page 1', pages == [{'name': 'Home', 'icon': 'mdi:home', 'columns': [{'w': 0, 'items': [
        {'group': 'Cards', 'nohead': True, 'w': 0, 'items': ['light.kitchen']}, {'group': 'Heat', 'w': 1, 'items': ['climate.ac']}]}]}], pages)
    two = {'layout': {'style': 'std', 'cal': False}, 'cards': {'light.gone': {'name': 'Old'}},
           'pages': [{'name': 'Home', 'icon': 'mdi:home', 'items': ['light.kitchen']}, {'name': 'Two', 'icon': 'mdi:sofa', 'items': ['light.gone', {'group': 'G', 'items': ['light.gone', 'sensor.temp']}]}]}
    pg.evaluate("document.getElementById('bkbtn').click()"); pg.wait_for_timeout(200)
    pg.locator('#bk_t').fill(json.dumps(two)); pg.locator('#bk_apply').click(); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('clnbtn').click()"); pg.wait_for_timeout(400)
    check('clean-up finds a card that is only on another page', 'light.gone' in pg.locator('#cln_l').text_content(), pg.locator('#cln_l').text_content())
    pg.locator('#cln_go').click(); pg.locator('#cln_go').click(); pg.wait_for_timeout(400)   # two taps
    pages = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))
    check('clean-up takes it off every page', page_cards(pages[1]) == ['sensor.temp'] and find_group(pages[1], 'G')['items'] == ['sensor.temp'] and page_cards(pages[0]) == ['light.kitchen'], pages)
    check('no script errors with pages', not errs, errs)
    b.close()
    # page bar: hidden with one page (except in Edit), switching, calendar per page, add / rename / delete, drag to reorder
    two = [{'name': 'Home', 'icon': 'mdi:home', 'items': ['light.kitchen', 'media_player.lounge']}, {'name': 'Lounge', 'icon': 'mdi:sofa', 'items': ['light.lounge_lamp'], 'calendar': False}]
    b, pg, errs = page(p, {'ha_pages': [two[0]], 'ha_layout': {'style': 'std', 'cal': True}}); open_dashboard(pg)
    check('one page: no page bar', not pg.locator('#pagebar').is_visible())
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300)
    check('in Edit the page bar shows with +', pg.locator('#pagebar').is_visible() and pg.locator('#pagebar .pb.add').count() == 1)
    pg.locator('#done').click(); b.close()
    b, pg, errs = page(p, {'ha_pages': two, 'ha_layout': {'style': 'std', 'cal': True, 'mbPlayers': ['media_player.lounge']}}); open_dashboard(pg)
    check('two pages: two icons, the first lit', pg.locator('#pagebar .pb').count() == 2 and pg.locator('#pagebar .pb.sel').get_attribute('aria-label') == 'Home')
    bar_box, page_box = pg.locator('#bar').bounding_box(), pg.locator('#pagebar').bounding_box()
    check('the media bar sits above the page bar', bar_box and bar_box['y'] + bar_box['height'] <= page_box['y'], (bar_box, page_box))
    cal_before = pg.locator('#cal').is_visible() or pg.locator('#hcal').is_visible()
    pg.locator('#pagebar .pb[aria-label="Lounge"]').click(); pg.wait_for_timeout(300)
    check('tapping an icon shows that page', pg.locator('#grid .tile').count() == 1 and pg.evaluate("localStorage.getItem('ha_page')") == '1')
    check('the page name shows briefly', pg.locator('#pagename').is_visible() and pg.locator('#pagename').text_content() == 'Lounge')
    check('the calendar can be hidden per page', cal_before and not pg.locator('#cal').is_visible())
    pg.reload(); open_dashboard(pg)
    check('a reload reopens the last page', pg.locator('#pagebar .pb.sel').get_attribute('aria-label') == 'Lounge')
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300)
    pg.locator('#pagebar .pb.add').click(); pg.wait_for_timeout(300)
    check('+ adds a page and opens its settings', pg.locator('#ped').is_visible() and pg.locator('#pagebar .pb:not(.add)').count() == 3)
    pg.locator('#p_name').fill('Kitchen'); pg.locator('#p_icon').fill('mdi:silverware'); pg.locator('#p_save').click(); pg.wait_for_timeout(200)
    pages = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))
    check('page settings save the name and icon', pages[2]['name'] == 'Kitchen' and pages[2]['icon'] == 'mdi:silverware' and page_cards(pages[2]) == [], pages)
    pg.locator('#pagebar .pb[aria-label="Kitchen"] .pbname').click(); pg.wait_for_timeout(200)
    check('only the pencil opens the page settings', not pg.locator('#ped').is_visible())
    pg.locator('#pagebar .pbedit').click(); pg.wait_for_timeout(200)
    pg.locator('#p_del').click()
    check('Delete page asks first', pg.locator('#p_del').text_content() == 'Tap again to delete' and len(json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))) == 3)
    pg.locator('#p_del').click(); pg.wait_for_timeout(300)
    pages = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))
    check('second tap deletes the page', [x['name'] for x in pages] == ['Home', 'Lounge'] and pg.locator('#pagebar .pb.sel').get_attribute('aria-label') == 'Lounge', pages)
    home, lounge = pg.locator('#pagebar .pb[aria-label="Home"]').bounding_box(), pg.locator('#pagebar .pb[aria-label="Lounge"]').bounding_box()
    pg.mouse.move(home['x'] + 10, home['y'] + 20); pg.mouse.down(); pg.mouse.move(home['x'] + 30, home['y'] + 20); pg.mouse.move(lounge['x'] + lounge['width'] - 5, lounge['y'] + 20); pg.mouse.up(); pg.wait_for_timeout(300)
    pages = json.loads(pg.evaluate("localStorage.getItem('ha_pages2')"))
    check('dragging an icon reorders the pages', [x['name'] for x in pages] == ['Lounge', 'Home'] and not pg.locator('#ped').is_visible() and page_cards(pages[0]) == ['light.lounge_lamp'], pages)
    check('no script errors with the page bar', not errs, errs)
    b.close()
    # swiping between pages: clearly sideways and long enough, not from a slider or the media bar, not in Edit, and a Look setting turns it off
    two = [{'name': 'Home', 'icon': 'mdi:home', 'items': ['light.kitchen', 'media_player.lounge']}, {'name': 'Lounge', 'icon': 'mdi:sofa', 'items': ['light.lounge_lamp']}]
    b, pg, errs = page(p, {'ha_pages': two, 'ha_layout': {'style': 'std', 'cal': False, 'mbPlayers': ['media_player.lounge']}}); open_dashboard(pg)
    pg.evaluate("""window.testSwipe = function (selector, dx, dy) {
      var target = document.querySelector(selector), box = target.getBoundingClientRect(), x = box.left + 20, y = box.top + box.height / 2;
      function touch(px, py) { return new Touch({ identifier: 1, target: target, clientX: px, clientY: py }); }
      target.dispatchEvent(new TouchEvent('touchstart', { touches: [touch(x, y)], changedTouches: [touch(x, y)], bubbles: true }));
      target.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [touch(x + dx, y + dy)], bubbles: true }));
    }; 0""")   # ends with 0: Playwright would call a function the script returns
    def on(): return pg.locator('#pagebar .pb.sel').get_attribute('aria-label')
    pg.evaluate("testSwipe('#grid', -200, 20)"); pg.wait_for_timeout(200)
    check('swiping left goes to the next page', on() == 'Lounge')
    pg.evaluate("testSwipe('#grid', -200, 0)"); pg.wait_for_timeout(200)
    check('no wrapping round past the last page', on() == 'Lounge')
    pg.evaluate("testSwipe('#grid', 200, 0)"); pg.wait_for_timeout(200)
    check('swiping right goes back', on() == 'Home')
    pg.evaluate("testSwipe('#grid', -50, 0)"); pg.wait_for_timeout(200)
    check('a short swipe does nothing', on() == 'Home')
    pg.evaluate("testSwipe('#grid', -150, 120)"); pg.wait_for_timeout(200)
    check('a slanting swipe does nothing', on() == 'Home')
    pg.evaluate("testSwipe('#grid input[type=range]', -200, 0)"); pg.wait_for_timeout(200)
    check('a swipe on a slider does nothing', on() == 'Home')
    pg.evaluate("testSwipe('#bar', -200, 0)"); pg.wait_for_timeout(200)
    check('a swipe on the media bar does nothing', on() == 'Home')
    pg.locator('#menu').click(); pg.locator('#edit').click(); pg.wait_for_timeout(300)
    pg.evaluate("testSwipe('#grid', -200, 0)"); pg.wait_for_timeout(200)
    check('no swiping in Edit', on() == 'Home')
    pg.locator('#l_swipe').select_option('0', force=True); pg.locator('#done').click(); pg.wait_for_timeout(300)
    pg.evaluate("testSwipe('#grid', -200, 0)"); pg.wait_for_timeout(200)
    check('the Look setting turns swiping off', on() == 'Home' and json.loads(pg.evaluate("localStorage.getItem('ha_layout')")).get('swipe') is False)
    check('no script errors with swiping', not errs, errs)
    b.close()
print('\n%d failed' % len(failures) if failures else '\nall passed')
sys.exit(1 if failures else 0)
