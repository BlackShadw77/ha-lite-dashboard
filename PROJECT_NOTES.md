# HA Lite Dashboard: project notes

Read this at the start of every session, together with `CLAUDE.md`. The page is `ha-lite-dashboard.html`. Current build: **2026-12-04c**.

## What it is
- A single-file HTML dashboard for Home Assistant, built for **iPad mini 2 / iOS 12.5.7 Safari** (A7 chip, 1 GB RAM). About 3,800 lines, 249 KB.
- Served from Home Assistant: copy to `/config/www/` and open `/local/ha-lite-dashboard.html`. Same origin, so no CORS setup.
- Also in GitHub: `BlackShadw77/ha-lite-dashboard` (branch `main`). `CONFIG.updateUrl` points at the raw file.
- Icons live beside it in `/config/www/`: `lite-dash.ico` (favicon) and `lite-dash.png` (180x180 home screen icon).
- Login is a long-lived token for a **restricted, non-admin user**, stored in the browser. Everything is per device (localStorage). Backup / restore (Edit > Backup and reset) copies a layout between devices. The page is meant to be system agnostic: other people may use it in portrait or on other devices, but the owner mostly uses the iPad in landscape.

## Working agreements
The rules for working on this repo are in `CLAUDE.md`. Extra notes not covered there:
- The iPad self-update and the GitHub "Update available" pill both compare `BUILD`, which is why it must go up on every page change.
- iOS 12 allows CSS grid, flexbox (with `-webkit-` prefixes where used), CSS variables, `calc()` with `var()`, and `fetch`. No libraries or frameworks.
- Avoid layout reads between clearing and refilling a container. New work should not add anything to the 5 s poll.
- "Investigate" and "don't change anything yet" mean: assess and propose, no edits.

## Features built
- Tiles for lights, switches, input_boolean, fan, cover, lock, climate (+/- and dropdowns), media_player (transport, volume, source, Stop casting, **Browse media**), **vacuum**, scenes, scripts, buttons, automations, sensors, binary sensors, input_select/select, cameras.
- **Hide by default** model (`CONFIG.hideByDefault`): nothing shows until chosen in Edit mode. The All tab lists whatever is shown (`CONFIG.allTabExclude` can leave out domains).
- **Header:** clock (+ optional calendar beside it), status text, **hamburger menu** (Edit, Settings). While editing, a **Done** button sits outside the menu.
- **Edit mode:** card tools always at the top (search, Hide all, Show all, Add group, Add stack, "Only list shown cards"), then collapsible sections, one open at a time: **Look**, **Calendar**, **Cameras**, **Night dimming**, **Backup and reset** (Backup / restore, **Clean up unused settings**, reset layout). Dependent settings hide when their switch is off (`syncVis`). Drag to reorder (touch: press and hold; mouse: just drag). Tap a card for its editor (name, icon with mdi search, size, group, stack, glance-name, mode controls, slider pop-up flag, camera trigger and actions). The card editor shows `entity_id · integration` (template lookup, see below).
- **Card styles:** Standard and **Glance** (big icon or value, colour for status, no controls; tap acts, press and hold opens a details pop-up).
- **Slider pop-up** (card option "Tap opens a slider pop-up"): lights (brightness), covers (position), fans (percentage), climate (target temperature). Value sent on release.
- **Groups:** Box (cards in a bordered box, 1-4 columns or full row) or **Tile** (one tile with status bars that **wrap**; opens a pop-up of full cards). Tile group option "Tap the tile": opens the group, or switches everything on/off (hold to open). The group pop-up has **All on / All off** and one slider per type (lights, covers, fans). Only light, switch, input_boolean, fan, cover are ever switched; never locks, climate or media.
- **Stacks:** a column container (one level) holding groups and loose cards.
- **Calendar** (HA calendar entities): layouts Full, Compact (today beside the week), Today only, **Beside the clock** (events next to the clock, six small day cells with icon and high/low from 960 px wide, falls back to Compact under 700 px). Text size Small to Extra large (`--cs`). Weather forecast per day (`weather.get_forecasts` daily). Month pop-up with a day view that adds a **weather summary line** (rain %, rain amount, wind, humidity, UV, "Now" for today) and an **Hourly** strip fetched only when opened.
- **Cameras:** refreshing snapshots, live view pop-up with a **Sound button always available** and a setting for how it opens (Edit > Cameras > "Live view opens as": Video or Stream). Modes: `mjpeg` (stream, no sound), `rtc` (**WebRTC** via HA, sound, low delay), `hls` (video, laggy, with a "Jump to live" button and lag readout), `snap`. Fallback order in `L.seq`. **Auto-open on doorbell/motion** (WebSocket `subscribe_events` + poll backup; ignores cameras that no longer exist). **Live view action buttons** (locks with confirm, quick-reply selectors, buttons, scripts, switches, covers), shown side by side.
- **Robot vacuum** (`vacuumControls`: `vacControls`, `openVc/vcDraw/vcSend`, pop-up `#vc`, z-index 10): card shows state, Start/Resume/Pause, Dock, a Suction dropdown (`fan_speed_list`) and, when feature bit `CLEAN_AREA` (16384) is set, **Clean areas...**. The pop-up lists Home Assistant areas as a **grid** (`.agrid` / `areaChip`, each with its icon as an mdi icon when the font loaded, else name only; `mdi:floor-plan` when an area has no icon), from the WebSocket command `config/area_registry/list` (not admin only; id, name, icon) via `wsOneShot`, falling back to a names-only `areas()` template via `integRender`; cached in `S.areas`, a failure is retried on the next open and its text shown (`S.areasErr`), multi-select, then "Clean N areas" calls `vacuum.clean_area` with `cleaning_area_id` (HA area ids; needs HA 2026.3+). HA's own error text is shown in the pop-up. Feature bits used: pause 4, return home 16, start 8192, clean area 16384. Glance style: tap opens the details pop-up, which has the same buttons.
  - Per-card settings in the card editor (vacuum only): `vcAreas` (area ids the pop-up offers; empty = all), `vcMop` (select entity), `vcMap` (image or camera entity). Blank mop/map = auto-detected by `vcFind`: entities whose object id is the vacuum's (`vacuum.s7` -> `select.s7_mop_intensity`, `image.s7_map`). Mop intensity shows as a second dropdown on the card (via `selectsOf`, `ent` = the select's state) (not in the pop-up). **Map** button (card and pop-up) opens `#vm` (z-index 10): fetches the image with the bearer token (`entity_picture` for image entities, `fetchBlob` for cameras), reloads every 10 s only while open, blob URLs revoked.
- **Per-card style override**: card editor "Card style" (`c.style`: '' follow Look / 'std' / 'glance'). `makeTile` uses `(cd.style || S.layout.style)`; wireHold checks the tile's `gl` class instead of the layout setting. Stale `vcMop`/`vcMap` are handled in `cleanScan`/`cleanApply`.
- **Media browser** (`#mb`): Browse button on players with the browse feature. Uses `media_player.browse_media` over REST with `?return_response`, 40 rows at a time, thumbnails 3 at a time, Back is cached, filter box over 12 items, Play / Play next / Add to queue. Music Assistant's `app` (media-source) entries sit under "Other sources". **No search yet** (`can_search` is false on the owner's Music Assistant player).
- **Night dimming:** dark overlay on a schedule and/or when an entity is on; tap to wake; wake on motion; pauses redraws and camera refresh while dimmed.
- **Themes:** Dark, Light, **Parchment (old map)** and **Whiteboard (sticky notes)**; the last two have their own colours (Accent hidden), a **Font** setting (theme's own or standard), all static CSS. Look also has Filter buttons (Show/Hide; always shown in Edit), Text size, Card size, Card style, Icon style, Clock.
- **Clean up unused settings:** finds settings for entities no longer in Home Assistant (card settings, camera triggers, live view buttons, shown/hidden flags, positions, calendar choices, dimming/weather entities) and removes them after two taps; optional checkbox also clears the card settings of currently hidden cards.
- Self-update (compares `BUILD` in the server copy, reloads), optional GitHub update pill, favicon and home screen icon. Icons: Material Design Icons font (CDN by default; `CONFIG.mdiCss` can self-host), emoji fallback.

## Storage (localStorage keys)
`ha_url`, `ha_token`, `ha_layout`, `ha_cards`, `ha_order`, `ha_hidden`, `ha_groups`, `ha_gcfg`, `ha_stacks`, `ha_scfg`, `ha_calhid`, `ha_defhid`, `ha_gh_skip`.
- `ha_hidden`: map id -> true/false overriding the default (backup stores it as `show`/`hide` lists). `ha_calhid`: calendar entity ids hidden.
- `ha_cards[id]`: `name, icon, iconOff, size (wide|big|normal), group, stack, modes, gname, slider, trig, acts[]` (acts items have `.e` = entity id).
- `ha_gcfg[group]`: `mode (box|tile), w, icon, stack, tap ('toggle' or absent)`. `ha_scfg[stackId]`: `name, w`.
- `ha_order`: number per card id, `g:<group>` and `s:<stack>`, only meaningful among siblings.
- Layout keys (`defLayout()`): size, text, theme (dark|light|map|board), accent, clock, icons, iconset, cal, wk, wx, style, glname, tabs, font, camrate, camauto, camhold, camdef, calmode (full|side|today|head), caltext (s|m|l|xl), dim, dimfrom, dimto, dimlvl, dimwake, dimEnt, wakeEnt. (`allsens` was removed; an old stored value is ignored.) New layout keys need adding in four places: `defLayout`, `applyLayout` (set the control's value), the `l_*` key list near the end of the script, and the HTML control; hide-when-off rules go in `syncVis`.
- In memory only: `S.integ` (entity -> integration, from one template call when Edit starts), `S.wx` / `S.wxh` (forecasts), `S.mb`, `S.live`, `S.sl`, `S.cln`.

## Code map (all in the one script)
- `CONFIG` (top): defaults and URLs. `S` is the state object. `DOM`/`ORDER`/`MDI` tables define supported domains. `MP` holds media_player feature bits (pause, vol, prev, next, on, off, stop, play, browse 131072, enq 2097152).
- `poll()` every 5 s: `GET /api/states`, then `shownChanged()` decides whether to `render()` (never while editing or dimmed); also `slSync()` and `renderLiveActs()`.
- `render()`: tabs, then units (loose cards, group boxes/tiles, stacks) sorted by `unitCmp`; `makeTile`, `makeGroupBox`, `makeGroupTile`, `makeStack`, `glanceBody`, `mediaControls`.
- Drag engine: `pressStart/pressMove/dragBegin/flowTarget/cardTarget/stackTarget/drop*`. `wireHold` handles press-and-hold on Glance cards and toggle-mode group tiles (`data-grp`).
- Pop-ups: card editor (`openCard/saveCard/showSrc`), group editor (`openGroupEd`), stack editor, actions editor, calendar month (`openMonth`, `wxBlock`, `fillHourly`), event details, details/group pop-ups (`openDet`, `openGrp`, `grpBar`), slider (`openSl`), media browser (`mbOpen/mbLoad/mbRender/mbPlay`), live view (`openLive/startLive/liveFail/rtcStart/getHls`), clean-up (`clnOpen/cleanScan/cleanApply`), backup.
- Calendar: `renderCal` (decides layout, narrow check on `window.innerWidth`, re-run on resize when `head`), `renderHead` (beside the clock), `loadForecast/wxStore`.
- Camera triggers: `watchList/startWs/onTrig/camPoll`. Dimming: `dimCheck/dimWanted/wakeScreen`.
- Themes are CSS blocks `html.map`, `html.board`, `html.light`, plus `html.sf` (standard font) which must stay after the theme blocks. `applyLayout` sets the html class, `--cs` and accent.

## Lessons learned (avoid repeating)
- Reading `clientWidth` right after emptying a container resets the page scroll to the top. Measure first. (`render()` does.) When redrawing a pop-up list, keep `scrollTop` or only append rows.
- Grid `1fr` columns grow to fit long text: use `minmax(0,1fr)`; give grid items `min-width:0`.
- Don't reuse CSS class names or ids across features (`.mc` once collided). Prefix new features (`mb`, `sl`, `cln`, `hc`, `hwd`, `wxd`).
- Pop-up stacking: modals are z-index 9; pop-ups opened from other pop-ups (`#mb`, `#sl`) are z-index 10.
- iOS only allows sound after a touch: video starts muted; the Sound button unmutes, and from the stream it creates the video element unmuted and calls `play()` inside the tap.
- iOS sends no `click` for taps on plain areas, so "tap outside to close" needs a `touchstart` listener too (hamburger menu).
- Non-admin users cannot use `subscribe_trigger`; use `subscribe_events` (`state_changed`) with a cheap text pre-filter. The entity registry is admin only (hence the template lookup for integrations: WebSocket `render_template`, REST `/api/template` as fallback; not confirmed to work for a non-admin token).
- `overflow:hidden` inherited from a shared class clipped small dots; check inherited overflow when something looks clipped.
- Hard-coded colours (input borders, status segments, group box, modal backdrop, select arrow) must be overridden for each new theme.
- A circle/line/ring in a decorative background reads as a bug. Keep theme backgrounds soft (no hard-edged shapes).
- Calendar sizes use `calc(Npx*var(--cs))`; follow that pattern for new calendar CSS.
- Forecast dates arrive in different shapes; `wxKey()` handles them.
- Edit mode shows Tile groups as open boxes so members can be managed; empty groups and stacks only show on the All tab with no search.
- The vacuum's segment-to-area mapping lives in the entity registry (admin only), so the dashboard cannot read which areas are mapped: the owner picks them per card (`vcAreas`); with none picked all areas are offered and HA refuses unmapped ones. No documented non-admin way to read the mapping was found.
- Stale entities: anything that acts on a stored entity id must check it exists in `S.states` (a missing camera once tried to pop up).
- **Check that a Home Assistant template function really exists before using it.** Build 04w used `area_icon()`, which HA does not have; HA refused the whole template and the area list broke for weeks, because the mock answered any template. The mock now refuses functions not in `TEMPLATE_FUNCTIONS` (tests/harness.py): add a function there only after checking HA's source (`homeassistant/helpers/template/`). `/api/template` is admin only, so it is no fallback for the restricted login.

## How it was tested (and what never was)
- **Screenshot regression** (worth repeating before any refactor): render the page for every theme x card style x selector type, plus Edit mode, the Look section, card editor, vacuum pop-ups and glance details, with the clock frozen (`page.clock.install`), to PNGs for the old and new file; compare with PIL `ImageChops.difference`. One screenshot (Edit > Look) is noisy run to run, so repeat the baseline to find the noise first. Harness pieces: mock REST (`/api/states`, services, `?return_response` services, `/api/template`), a WebSocket stub that answers auth and `render_template`, and the MDI font stood in by SVG masks built from the mkdocs-material icon set.
- Playwright (Chromium) with `page.route` mocks for `/api/states`, `/api/services/...` (including `?return_response`), `/api/calendars`, `/api/camera_proxy`, `route_web_socket` for the WebSocket (auth, `camera/webrtc/offer`, `render_template`), a stand-in `RTCPeerConnection`, `add_init_script` to seed localStorage (it runs on every load, so seed only when `ha_url` is missing), screenshots viewed by eye, plus static checks: script syntax via `new Function`, a regex for modern syntax (a hit in a comment is fine), and a check that every `$('id')` exists in the HTML. To reach internals, the test copy has a line injected after `$('live_close').addEventListener(...)` (e.g. `window.__ol=openLive`).
- **Never tested on real hardware:** iPad Safari / iOS 12 in general, real WebRTC and audio, the sound-after-tap behaviour, real Music Assistant data (thumbnails, permissions), a real weather integration's extra forecast fields, the script / handwriting fonts (Snell Roundhand, Marker Felt etc. do not exist in the sandbox), the vacuum pop-up, mop auto-detection, map image and card editor on a real vacuum (area list from `areas()` with the non-admin token, real `clean_area` result), a non-admin token calling `browse_media`, `render_template` and `weather.get_forecasts`, the touch-outside menu close, and the camera and media pop-ups under the Parchment and Whiteboard themes.

## Decisions and ideas not built
- Camera/microphone on the iPad: decided **not** to use it (HTTPS needed, permission prompt on every load in iOS 12, home screen mode blocks it, heat and privacy).
- Waking/sleeping the iPad itself: not possible from a web page; the dimming overlay is the soft version. Lock behaviour is an iPad setting (Auto-Lock, Guided Access).
- Voice satellite: recommended an ESP32-based device (e.g. Home Assistant Voice Preview Edition) instead of the iPad. A push-to-talk button over `assist_pipeline/run` is possible but was not built (needs HTTPS). Possible follow-up: a tile showing the satellite's state (idle / listening / responding).
- Media browser step two: search (Music Assistant's `music_assistant.search` needs a config entry ID; or `media_player.search_media` where supported), and a queue view.
- Vacuum: remember last picked areas, battery sensor on the tile, locate / spot clean, map zoom.
- Edit panel tab strip; sticky card-tools bar while scrolling.
- Remember that WebRTC failed so the next live view skips straight to HLS; two-way audio; scrolling long names; nested groups beyond one stack level; PIN on the unlock button; twice-daily/hourly forecast fallback for the daily strip; iOS 9 support (would need XHR instead of `fetch` and a non-grid fallback).

## Changelog since 2026-11-04b
- 04c: wrapping group status segments; live actions side by side; HLS picture handover, longer timeout, lag readout, Jump to live.
- 04d: WebRTC live view, Sound button always shown, "Live view opens as" setting, calendar layouts (Compact, Today only).
- 04e/04f: Edit menu regrouped, dependent settings hide, one section open at a time; card tools moved out of the accordion; Add group; sensors-on-All setting removed.
- 04g/04h: media browser; browse pop-up above details pop-up; integration shown in the card editor; Edit search matches integration.
- 04i: slider pop-up, whole-group controls and tap-to-switch tile, calendar beside the clock.
- 04j/04k: hamburger menu, taller header bar and unclipped dots, Filter buttons option, high/low in header cells, weather summary and Hourly strip in the day view.
- 04l-04n: Parchment theme (background reworked twice; ring stain removed).
- 04o: calendar Text size. 04p: Whiteboard theme. 04q: Font setting. 04r: stale-camera fix and Clean up unused settings. 04s: Done button outside the menu.
- 04t: robot vacuum support (domain, card buttons, suction dropdown, Clean areas pop-up using `vacuum.clean_area`).
- 04u: vacuum areas chosen per card, mop intensity (card + pop-up), map pop-up, per-card Standard/Glance override for any card.
- 04v: mop intensity removed from the Clean areas pop-up (stays on the card).
- 04w: Clean areas pop-up and the card editor's area picker show a grid with Home Assistant area icons; Clean areas / Map buttons no longer wrap.

## Docs
- `README.md` + `docs/img/*.png` are the GitHub guide (screenshots from Chromium with mock data; the MDI font was stood in by SVG masks, so icon shapes are right but the real font was not used). Re-take screenshots after visual changes.
- 04x: **card styles are now Standard (compact), Modern, Glance** (`sty` in makeTile; `cd.style || S.layout.style`; Look `l_style`). Vacuum and climate cards use `cardHead()` (icon + name/state + main controls in one row) when not Glance and not in Edit mode (`hd0`). Standard: `.btns` row (`vacRow`) and `.stp` stepper; Modern (`.mod`): round buttons (`rbtn`, `.rb`), big temperature, `.pills`. Vacuum actions come from `vacActions()` (main/dock/areas/map). **Selector type**: Look `l_sel` (`S.layout.sel` 'drop'|'btns'), per-card `cd.modes` ('' = follow Look, 'drop', 'btns', 'off'); `modeControl(..., pill)` renders a pill-styled select in Modern; dropdowns sit in a 2-column `.sels` grid in Standard. Climate in Standard/Modern now tints blue (cooling) or orange (heating) like Glance. Old tall vacuum/climate layout, `.vcr` and the old stepper code are gone.
- 04y: AC mode icons (`HVAC_ICON`; chips show an icon, the chosen one also its name; the Modern pill shows the mode icon). Card editor: a **Styling** switch (`c_styling`: Follow master settings / Custom) hides Card style, Name in Glance (only when the style is Glance) and Selector type unless Custom; saving with Follow drops `style`, `gname` and `modes`. Rule going forward: a per-card option that has a master Look setting goes inside `#c_cust`.

- 04z (cleanup, behaviour-preserving, checked by screenshot comparison): one `useMdi()` helper (was spelled out 7 times), `featHas()` for supported_features (two local copies removed), `.gh` rule merged, shared base for the small button families (`.stepper button,.mpbtn,.btns button,.stp button,.rb`), `.tile.on .st/.ml` merged. Audit found no unused CSS classes, no dead functions and no overridden declarations; the saving was only about 350 bytes. Not worth hunting further.
- 2026-12-04a: **media bar, bubbles, media pop-up, Music Assistant queue, to-do lists**, narrow-tile layout (`.nar`).
  - Edit > **Media bar and bubbles** (layout keys `bside` r|l|off, `mbar`, arrays `mbPlayers`, `tdLists`; picked with chips by `drawPicks`). `barUpdate()` and `bubUpdate()` run from `poll()`, `setEdit` and `applyLayout`; both rebuild only when a signature string changes. `S.barDis[id]` holds bar dismissals and is forgotten when that player stops playing. The bar and bubbles are hidden in Edit mode and sit at z-index 7 (below the dim overlay 8 and pop-ups 9/10). `body.hasbar` / `body.hasbub` add bottom padding; bubbles move up when the bar shows.
  - Media pop-up `#mpl` (`openMpl/mplDraw`, redraw only when `mplSig()` changes): `makeTile(s, true)` per chosen player, playing first. Details pop-up (`renderDet`) adds `mqNode()` for media players.
  - **Queue**: `music_assistant.get_queue` via REST `?return_response`. Without `limit` it returns `current_item` and `next_item` (cached 15 s; a failure is cached 10 min so Chromecast etc. are not asked again). With `limit` (docs for HA 2026.12) it also returns `queue_items`; `openMq` asks with limit 50 and falls back to current/next. Item field names are read defensively (`itemText`). **Corrects the earlier note that only current/next were available.** Chromecast / Google TV have no queue.
  - **To-do**: domain `todo` (state = items to do). `openTd(ids)`: `todo.get_items` (REST response service), `add_item`, `update_item` (status), `remove_item`, `remove_completed_items`; buttons follow `supported_features` (create 1, delete 2, update 4). Opened from a todo card or the bubble.
  - **Narrow tiles**: `makeTile` adds `nar` to a non-wide tile in a multi-column grid; CSS stacks the vacuum / climate controls there.
  - **Never reuse a top-level `var` name**: a new `var MP` silently replaced the media feature-bit table and removed every media player's controls. The screenshot comparison caught it. Search the script for the name first.

## Plan (remaining ideas)
- Vacuum: remember last picked areas, battery sensor, locate / spot clean, map zoom.
- Media: search; jump to a queue item; Music Assistant `queue_items` field names are unverified against a real server.
- Voice satellite tile; hvac mode icons for more modes; theme-specific tuning of the bar and bubbles (checked in dark only).
- 2026-12-04b: cleanup of leftovers from the old chat workflow. Notes point to `CLAUDE.md` for the rules; every mention of `ha-dashboard.html` now says `ha-lite-dashboard.html` (notes, README, the config comments in the page); stray `docs/img/test` removed. In Claude's cloud sessions, the Python Playwright version must match the preinstalled browser (`pip install playwright==1.63.0`, no `playwright install`).
- 2026-12-04c: **vacuum areas fixed.** Since 04w the Clean areas pop-up and the card editor said the area list was not available to this login: the template called `area_icon()`, which Home Assistant does not have. Areas now come from `config/area_registry/list` over the WebSocket (icons included), with the names-only template as a fallback; the real error is shown and a failure is retried on the next open. New `wsOneShot(message, cb)` sends one WebSocket command. Smoke test checks icons and the fallback; the mock refuses unknown template functions.
