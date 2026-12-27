"""Shared test harness: a mock Home Assistant for Playwright (Chromium).

Needs:  pip install playwright pillow mkdocs-material   and   playwright install chromium
(mkdocs-material is only used for its Material Design Icons SVG files, which stand in for the icon font
 that the dashboard normally loads from a CDN.)

Nothing here talks to a real Home Assistant. The page is served from the repo root, REST calls are answered
from the lists below, and the WebSocket is a small stub that answers auth, render_template, the area registry and per-user storage.
"""
import base64, json, os, re, datetime, functools, http.server, threading, subprocess
from playwright.sync_api import sync_playwright   # noqa: F401  (re-exported for the tests)
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HTML = os.environ.get('DASH_HTML', 'lite-dash/ha-lite-dashboard.html')  # path from the repo root
EXTRA = None                                                          # tests may set: EXTRA(url, post_data) -> (status, json_text) or None
calls = []                                                            # every /api/services/... call the page made: (path, post_data)

# ---------- icon font stand-in ----------
def _icons_dir():
    import material
    return os.path.join(os.path.dirname(material.__file__), 'templates', '.icons', 'material')

def build_icon_css(html_text):
    d = _icons_dir()
    names = set(re.findall(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", html_text)) | set('sofa bed silverware floor-plan garage shower-head desk lightbulb skip-next close music format-list-checks timer-outline'.split())
    css = ['.mdi:before{content:"";display:inline-block;width:1em;height:1em;vertical-align:-.125em;background-color:currentColor;-webkit-mask-repeat:no-repeat;-webkit-mask-position:center;-webkit-mask-size:contain}']
    for n in sorted(names):
        f = os.path.join(d, n + '.svg')
        if os.path.exists(f):
            b = base64.b64encode(open(f, 'rb').read()).decode()
            css.append('.mdi-%s:before{-webkit-mask-image:url(data:image/svg+xml;base64,%s)}' % (n, b))
    return '\n'.join(css)

_icon_css_cache = {}
def icon_css(fname):
    if fname not in _icon_css_cache:
        _icon_css_cache[fname] = build_icon_css(open(os.path.join(ROOT, fname), encoding='utf-8').read())
    return _icon_css_cache[fname]

# ---------- a picture for the vacuum map / media art ----------
def _cover_png():
    """A stand-in album cover: an orange sunset with a dark band."""
    p = os.path.join(HERE, '_cover.png')
    if not os.path.exists(p):
        im = Image.new('RGB', (300, 300), (235, 140, 60)); d = ImageDraw.Draw(im)
        d.ellipse((90, 60, 210, 180), fill=(250, 210, 90)); d.rectangle((0, 200, 300, 300), fill=(60, 40, 70))
        im.save(p)
    return open(p, 'rb').read()

MASS_PLAYERS = ['media_player.lounge', 'media_player.kitchen', 'media_player.bedroom']   # the mock's Music Assistant players (kitchen and bedroom only when a test adds them)

def _cam_png():
    """A stand-in 16:9 camera picture: a path to a door, with a frame so cropping and black bars are easy to see."""
    p = os.path.join(HERE, '_cam.png')
    if not os.path.exists(p):
        im = Image.new('RGB', (640, 360), (110, 140, 110)); d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 639, 359), outline=(240, 240, 240), width=8); d.rectangle((270, 90, 370, 300), fill=(120, 80, 50))
        d.polygon([(250, 359), (390, 359), (360, 300), (280, 300)], fill=(190, 180, 160))
        im.save(p)
    return open(p, 'rb').read()

def _map_png():
    p = os.path.join(HERE, '_map.png')
    if not os.path.exists(p):
        im = Image.new('RGBA', (640, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for box, col in [((20, 20, 300, 200), (90, 140, 200, 255)), ((310, 20, 620, 200), (120, 190, 150, 255)), ((20, 210, 200, 400), (200, 160, 90, 255)), ((210, 210, 620, 400), (170, 120, 180, 255))]:
            d.rectangle(box, fill=col)
        d.line([(60, 380), (180, 300), (420, 320), (560, 250), (480, 110), (120, 110)], fill=(255, 255, 255, 255), width=5)
        im.save(p)
    return open(p, 'rb').read()

# ---------- mock data ----------
def mkstates(vac='docked'):
    return [
 {"entity_id": "light.lounge_lamp", "state": "on", "attributes": {"friendly_name": "Lounge lamp", "brightness": 200, "supported_color_modes": ["brightness"]}},
 {"entity_id": "light.kitchen", "state": "on", "attributes": {"friendly_name": "Kitchen lights", "brightness": 255, "supported_color_modes": ["brightness"]}},
 {"entity_id": "light.bedroom", "state": "off", "attributes": {"friendly_name": "Bedroom lamp", "supported_color_modes": ["brightness"]}},
 {"entity_id": "switch.coffee", "state": "on", "attributes": {"friendly_name": "Coffee machine"}},
 {"entity_id": "cover.blinds", "state": "open", "attributes": {"friendly_name": "Lounge blinds", "current_position": 70, "supported_features": 15}},
 {"entity_id": "lock.front", "state": "locked", "attributes": {"friendly_name": "Front door"}},
 {"entity_id": "tts.google_en", "state": "unknown", "attributes": {"friendly_name": "Google en"}},
 {"entity_id": "timer.kitchen", "state": "idle", "attributes": {"friendly_name": "Kitchen timer", "duration": "0:05:00"}},
 {"entity_id": "timer.oven", "state": "active", "attributes": {"friendly_name": "Oven timer", "duration": "0:10:00",
     "finishes_at": (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=4)).isoformat()}},
 {"entity_id": "climate.ac", "state": "cool", "attributes": {"friendly_name": "Lounge AC", "temperature": 22, "current_temperature": 24, "hvac_action": "cooling", "hvac_modes": ["off", "cool", "heat", "fan_only"], "fan_mode": "auto", "fan_modes": ["auto", "low", "medium", "high"], "min_temp": 16, "max_temp": 30, "target_temp_step": 1, "supported_features": 393}},
 {"entity_id": "media_player.lounge", "state": "playing", "attributes": {"friendly_name": "Lounge speaker", "media_title": "Golden Hour", "media_artist": "Kacey Musgraves", "media_album_name": "Golden Hour", "volume_level": 0.35, "is_volume_muted": False, "supported_features": 152461 + 48 + 8192 + 32768 + 262144,
     "media_duration": 200, "media_position": 50, "media_position_updated_at": "2026-12-06T09:00:00.123456+00:00", "shuffle": False, "repeat": "off", "entity_picture": "/api/media_player_proxy/media_player.lounge?token=abc", "source_list": ["Spotify", "Radio"], "source": "Spotify"}},
 {"entity_id": "media_player.tv", "state": "off", "attributes": {"friendly_name": "Living room TV", "supported_features": 21437}},
 {"entity_id": "vacuum.robo", "state": vac, "attributes": {"friendly_name": "Robo", "supported_features": 12348 + 16384 + 512, "fan_speed": "balanced", "fan_speed_list": ["quiet", "balanced", "turbo", "max"]}},
 {"entity_id": "select.robo_mop_intensity", "state": "medium", "attributes": {"friendly_name": "Robo mop intensity", "options": ["off", "low", "medium", "high"]}},
 {"entity_id": "sensor.robo_battery", "state": "85", "attributes": {"friendly_name": "Robo battery", "unit_of_measurement": "%", "device_class": "battery"}},
 {"entity_id": "sensor.robo_current_room", "state": "Kitchen", "attributes": {"friendly_name": "Robo current room"}},
 {"entity_id": "sensor.robo_rooms_cleaned", "state": "3", "attributes": {"friendly_name": "Robo rooms cleaned"}},
 {"entity_id": "image.robo_map", "state": "2026-12-03T10:00:00", "attributes": {"friendly_name": "Robo map", "entity_picture": "/api/image_proxy/image.robo_map?token=abc"}},
 {"entity_id": "sensor.temp", "state": "23.4", "attributes": {"friendly_name": "Lounge temperature", "unit_of_measurement": "°C", "device_class": "temperature"}},
 {"entity_id": "scene.movie", "state": "scening", "attributes": {"friendly_name": "Movie night"}},
 {"entity_id": "calendar.family", "state": "on", "attributes": {"friendly_name": "Family", "supported_features": 7}},
]

AREAS = "living_room|Living room|mdi:sofa;;kitchen|Kitchen|mdi:silverware;;bedroom|Bedroom|mdi:bed;;bathroom|Bathroom|mdi:shower-head;;office|Office|mdi:desk;;garage|Garage|mdi:garage;;laundry|Laundry|"
AREA_REGISTRY = [{"area_id": a.split('|')[0], "name": a.split('|')[1], "icon": a.split('|')[2] or None} for a in AREAS.split(';;')]
AREAS_NAMES_ONLY = ';;'.join('|'.join(a.split('|')[:2]) for a in AREAS.split(';;'))
AREA_REGISTRY_WORKS = True
USER_DATA = {}                 # Home Assistant per-user storage (frontend/get_user_data, frontend/set_user_data)     # tests may set False to check the template fallback

# Functions Home Assistant templates really have (a subset: what the page uses). Anything else is refused,
# like the real server does: build 04w once called area_icon(), which does not exist, and the mock never noticed.
TEMPLATE_FUNCTIONS = {'namespace', 'areas', 'area_id', 'area_name', 'area_entities', 'area_devices', 'config_entry_id', 'config_entry_attr', 'join'}
def template_error(tpl):
    for name in re.findall(r'([A-Za-z_]\w*)\(', tpl):
        if name not in TEMPLATE_FUNCTIONS: return "UndefinedError: '%s' is undefined" % name
    return None

def events():
    t = datetime.date(2026, 12, 4); out = []
    for off, h, s in [(0, 9, 'Dentist'), (0, 17, 'School pickup'), (1, 19, 'Dinner with Sam'), (2, 8, 'Bin day'), (3, 10, 'Car service'), (5, 14, 'Birthday party')]:
        d = t + datetime.timedelta(days=off)
        out.append({"summary": s, "start": {"dateTime": "%sT%02d:00:00+11:00" % (d, h)}, "end": {"dateTime": "%sT%02d:00:00+11:00" % (d, h + 1)}})
    return out

# ---------- server + page ----------
_servers = {}
def serve(port=8780):
    if port not in _servers:
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(_Quiet, directory=ROOT))
        threading.Thread(target=srv.serve_forever, daemon=True).start(); _servers[port] = srv
    return 'http://127.0.0.1:%d/' % port

class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def page(p, ls=None, states=None, w=1024, h=768, fname=None, seed=True):
    """Open a Chromium page with the mock Home Assistant. ls = localStorage keys to seed (dicts are JSON-encoded).
    Returns (browser, page, errors). Seeding only happens while ha_url is missing, so a reload keeps the changes."""
    fname = fname or HTML
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': w, 'height': h}).new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    st = states if states is not None else mkstates()
    if seed and ls is not None:
        ls = dict(ls)
        ls.setdefault('ha_xmas', {'on': 9999, 'off': 9999})   # the yearly Christmas question would cover the page in December/January
        ls.setdefault('ha_seen_build', '9999')               # the What's new pop-up would cover the page after each build
        init = "if(!localStorage.getItem('ha_url')){localStorage.setItem('ha_url',location.origin);localStorage.setItem('ha_token','x');" + ''.join(
            "localStorage.setItem(%s,%s);" % (json.dumps(k), json.dumps(v if isinstance(v, str) else json.dumps(v))) for k, v in ls.items()) + "}"
        pg.add_init_script(init)
    css = icon_css(fname)
    def handle(route):
        r = route.request; u = r.url
        if 'cdn.jsdelivr.net' in u and 'mdi' in u: route.fulfill(status=200, content_type='text/css', body=css)
        elif 'cdn.jsdelivr' in u or 'fonts.g' in u: route.fulfill(status=200, content_type='text/css', body='')
        elif u.endswith('/api/states'): route.fulfill(status=200, content_type='application/json', body=json.dumps(st))
        elif '/api/calendars/' in u: route.fulfill(status=200, content_type='application/json', body=json.dumps(events()))
        elif u.endswith('/api/calendars'): route.fulfill(status=200, content_type='application/json', body=json.dumps([{"entity_id": "calendar.family", "name": "Family"}]))
        elif '/api/template' in u: route.fulfill(status=401, body='{"message": "Unauthorized"}')   # admin only in real HA
        elif '/api/media_player_proxy' in u: route.fulfill(status=200, content_type='image/png', body=_cover_png())
        elif '/api/camera_proxy' in u: route.fulfill(status=200, content_type='image/png', body=_cam_png())
        elif '/api/image_proxy' in u: route.fulfill(status=200, content_type='image/png', body=_map_png())
        else:
            ex = EXTRA(u, r.post_data) if (EXTRA and '/api/services/' in u) else None
            if ex is not None: route.fulfill(status=ex[0], content_type='application/json', body=ex[1])
            elif '/api/services/music_assistant/search' in u:
                calls.append((u.split('/api/services/')[1], r.post_data))
                art = [{"name": "Kacey Musgraves"}]
                res = {"tracks": [{"media_type": "track", "uri": "spotify://track/1", "name": "Slow Burn", "artists": art, "album": {"name": "Golden Hour"}},
                                  {"media_type": "track", "uri": "spotify://track/2", "name": "Butterflies", "artists": art}],
                       "artists": [{"media_type": "artist", "uri": "spotify://artist/1", "name": "Kacey Musgraves"}], "albums": [], "playlists": [],
                       "radio": [{"media_type": "radio", "uri": "tunein://radio/1", "name": "Kacey FM", "image": "http://127.0.0.1/api/media_player_proxy/radio"}]}
                route.fulfill(status=200, content_type='application/json', body=json.dumps({"changed_states": [], "service_response": res}))
            elif '/api/services/music_assistant/get_queue' in u:
                calls.append((u.split('/api/services/')[1], r.post_data))
                item = lambda n: {"queue_item_id": n, "name": n, "media_item": {"artists": [{"name": "Kacey Musgraves"}]}}
                queue = {"current_item": item("Golden Hour"), "next_item": item("Slow Burn"), "queue_items": [item("Golden Hour"), item("Slow Burn"), item("Butterflies")]}
                route.fulfill(status=200, content_type='application/json', body=json.dumps({"changed_states": [], "service_response": {"media_player.lounge": queue}}))
            elif '/api/services/' in u: calls.append((u.split('/api/services/')[1], r.post_data)); route.fulfill(status=200, content_type='application/json', body='[]')
            else: route.fulfill(status=200, content_type='application/json', body='[]')
    pg.route('**/*', lambda route: handle(route) if ('/api/' in route.request.url or 'cdn.jsdelivr' in route.request.url or 'fonts.g' in route.request.url) else route.continue_())
    def ws_handler(ws):
        ws.send(json.dumps({"type": "auth_required"}))
        def on_message(m):
            try: j = json.loads(m)
            except Exception: return
            if j.get('type') == 'auth': ws.send(json.dumps({"type": "auth_ok", "ha_version": "2026.12.0"}))
            elif j.get('type') == 'frontend/get_user_data':
                value = USER_DATA.get(j['key']) if 'key' in j else USER_DATA
                ws.send(json.dumps({"id": j['id'], "type": "result", "success": True, "result": {"value": value}}))
            elif j.get('type') == 'frontend/set_user_data':
                USER_DATA[j['key']] = j['value']
                ws.send(json.dumps({"id": j['id'], "type": "result", "success": True, "result": None}))
            elif j.get('type') == 'config/area_registry/list':
                if AREA_REGISTRY_WORKS: ws.send(json.dumps({"id": j['id'], "type": "result", "success": True, "result": AREA_REGISTRY}))
                else: ws.send(json.dumps({"id": j['id'], "type": "result", "success": False, "error": {"code": "unknown_command", "message": "Unknown command."}}))
            elif j.get('type') == 'render_template':
                err = template_error(j['template'])
                if err:
                    ws.send(json.dumps({"id": j['id'], "type": "result", "success": False, "error": {"code": "template_error", "message": err}})); return
                txt = AREAS_NAMES_ONLY if 'area_name' in j['template'] else ''
                if any("config_entry_id('%s')" % e in j['template'] for e in MASS_PLAYERS): txt = 'mass_entry_1'   # Music Assistant players
                ws.send(json.dumps({"id": j['id'], "type": "result", "success": True, "result": None}))
                ws.send(json.dumps({"id": j['id'], "type": "event", "event": {"result": txt, "listeners": {}}}))
        ws.on_message(on_message)
    pg.route_web_socket('**/api/websocket', ws_handler)
    return b, pg, errs

def open_dashboard(pg, fname=None, wait=2000):
    pg.goto(serve() + (fname or HTML)); pg.wait_for_timeout(wait)

def git_show(ref, fname=None):
    """Write the dashboard file as it was at a git ref beside the current page (gitignored) and return its path.
    Refs from before the move into lite-dash/ keep the page at the repo root, so that name is tried second."""
    fname = fname or HTML; out = os.path.join(os.path.dirname(fname), '_ref_' + ref.replace('/', '_') + '.html')
    try:
        data = subprocess.check_output(['git', 'show', '%s:%s' % (ref, fname)], cwd=ROOT, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        data = subprocess.check_output(['git', 'show', '%s:%s' % (ref, os.path.basename(fname))], cwd=ROOT)
    open(os.path.join(ROOT, out), 'wb').write(data); return out
