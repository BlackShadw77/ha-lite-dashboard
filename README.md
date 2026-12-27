# HA Lite Dashboard

A single-file dashboard for [Home Assistant](https://www.home-assistant.io/), built for **old tablets**. It was made for an iPad mini 2 on iOS 12 Safari, where the standard Home Assistant dashboard no longer works. One HTML file, no libraries, no build step, plain ES5. It also works in any modern browser.

![Overview in the standard card style](docs/img/overview-standard.png)

> The screenshots use made-up demo entities, not a real home.

## Features

- **Tiles** for lights, switches, covers, locks, climate, media players, robot vacuums, scenes, scripts, sensors and more.
- **Pages**: a page bar at the bottom, swipe between pages; nothing shows until you add it in Edit mode.
- **Editing on the dashboard itself**: × and ✎ on each card, a + Add tile, and ✎ on the calendar, corner buttons and media bar.
- **Card styles**: Standard, Modern and Glance, set for the whole dashboard or per card. Choices show as dropdowns or buttons.
- **Columns of groups** with drag and drop: each page has columns 1–4 cards wide or full width, and groups can hide their header or hold a Tile group.
- **Kids' routines page:** checklists like bedtime for each kid, with icons, set times and a surprise at the end.
- **Media page:** now playing, with pinned Music Assistant songs, albums, playlists and radio to play with a tap.
- **Badges**: small one-line pills under a group's header or above the cards.
- **Calendar** with weather, a month pop-up and Add event.
- **Cameras** with snapshots, live view with sound, and auto-open on doorbell or motion.
- **Media**: a media bar while something plays, a media pop-up with cover art, a library browser, and Music Assistant search and queue, and a musical statues game.
- **To-do lists**: tick off, add and remove items.
- **Timers**: a timer bubble and pop-up, using Home Assistant timer helpers or running on the tablet, with a chime or spoken message on a speaker.
- **Robot vacuum**: suction, mop intensity, map, clean by area, battery and current room.
- **Bubbles**: small launcher buttons in a bottom corner for media, to-do lists, timers and the calendar.
- **Themes**: Dark, Light, Parchment, Whiteboard, Backyard (bright, chunky and kid-friendly) and a seasonal Christmas theme.
- **Night dimming**, backup and restore, **layouts saved in Home Assistant**, and a self-update button.

## Install

1. Copy the `lite-dash` folder from this repository into `/config/www/` in Home Assistant, with its name and file names unchanged:

   | File in `lite-dash/` | What it is |
   |---|---|
   | `ha-lite-dashboard.html` | The dashboard. |
   | `lite-dash.ico`, `lite-dash.png` | Tab icon and home screen icon (optional). |
   | `lite-dash-timer.mp3` | Chime played on a speaker when a timer ends (optional). |

2. Open `http://<your-home-assistant>:8123/local/lite-dash/ha-lite-dashboard.html` on the tablet. To use it full screen on an iPad, choose **Share → Add to Home Screen** in Safari.

### Connect it

![Connect screen](docs/img/login.png)

1. In Home Assistant open your **profile → Security** and create a **long-lived access token**.
2. Paste the token. Leave **Address** blank when the page is served by Home Assistant.
3. Press **Save**.

**Tip:** make the token from a separate **non-admin** user for the tablet. The dashboard is built to work with one, and it limits what a lost tablet could do.

## Using it

Open the menu (top right) and choose **Edit**. Tap **+ Add** to put cards or groups on the page, **+ Column** for another column, **×** to take one off, and **✎** (or the card itself) to change its name, icon, size and style. Press and hold a card to move it. The ✎ on the calendar, the corner buttons and the media bar open their settings. **Settings** (the cog beside Done while editing, or in the menu) holds Connection, Look, Cameras, Night dimming and Backup.

![Edit mode](docs/img/edit-mode.png)

| Glance style | Media pop-up |
|---|---|
| ![Glance](docs/img/overview-glance.png) | ![Media pop-up](docs/img/media-popup.png) |

| Light | Parchment | Whiteboard |
|---|---|---|
| ![Light](docs/img/theme-light.png) | ![Parchment](docs/img/theme-parchment.png) | ![Whiteboard](docs/img/theme-whiteboard.png) |

## Good to know

- On a wall or kids' iPad, turn off **Shake to Undo** (Settings > General > Accessibility on iOS 12), or a knock can bring up an "Undo Typing" pop-up.
- **Settings are stored on each device.** To use the same layout elsewhere, use **Settings → Backup → Saved in Home Assistant** and load it on the other device (same Home Assistant user).
- **Timers** use timer helpers picked with the ✎ on the timer button in Edit mode. Only an admin can create them in Home Assistant (Settings → Devices and services → Helpers). With none picked, timers run on the tablet only. The speaker sound plays only while a dashboard is open.
- **Clean by area** needs Home Assistant 2026.3 or newer, and the vacuum's rooms mapped to areas. A non-admin user can't read the mapping, so pick the areas to offer in the vacuum card's settings.
- **The Music Assistant queue** shows the whole list only where Home Assistant supports it. Otherwise it shows the current and next track.
- **Icons** load from a CDN. To work offline, self-host `@mdi/font` and point `mdiCss` at it. Without the font, emoji are used.
- **Backyard font (optional):** download [Blue Custard](https://www.dafont.com/blue-custard.font) (free; the author asks for a small charity donation) and put `Blue_Custard_v1.01.otf` in `/config/www/lite-dash-extras/`, beside the `lite-dash` folder, so updates leave it alone. Without it, Backyard uses a rounded system font where there is one. Files in that folder open without a login, so don't put anything private there.
- **Sound** in camera live view and the timer beep need a tap on the page first (an iOS rule).
- Tested on one iPad mini 2. Other devices and integrations may behave differently, so please open an issue if something doesn't work.

## Updating

Download `lite-dash.zip` from the [latest release](https://github.com/BlackShadw77/ha-lite-dashboard/releases/latest), copy its `lite-dash` folder over the old one in `/config/www/`, and press **Reload latest version** in Settings → Connection. The dashboard shows an *Update available* pill when a newer release exists. It never installs anything by itself. **Update channel** in Settings → Connection switches between Stable and Beta (testing builds, from the `beta` pre-release).

### One-tap install (optional)

The dashboard can install an update itself. It needs Home Assistant OS (or another install with `curl` or `wget`) and a one-off setup by an admin:

1. Copy [`ha-config/lite-dash-update.sh`](ha-config/lite-dash-update.sh) to `/config/lite-dash-update.sh`. Keep it out of `www`, which anyone on your network can read.
2. Add this to `configuration.yaml`, then restart Home Assistant:

   ```yaml
   shell_command:
     lite_dash_install_stable: sh /config/lite-dash-update.sh stable
     lite_dash_install_beta: sh /config/lite-dash-update.sh beta
   ```

3. When an update is available, Settings → Connection shows **Install**. Tap it twice. The page reloads on the new version.

The download addresses are fixed in the script, so the command can only install this project's latest release or beta. The previous version is kept in `/config/lite-dash-previous`. Installing replaces the dashboard for every device that opens it.

**Coming from a build before 2026-12-10e** (page directly in `/config/www/`): copy the `lite-dash` folder in, delete the old `ha-lite-dashboard.html`, `lite-dash.ico`, `lite-dash.png` and `lite-dash-timer.mp3` from `/config/www/`, then open the new address and add it to the Home Screen again. Settings carry over. Old builds show "Couldn't check GitHub for updates (HTTP 404)" because the file moved.

## Configuration

The top of the HTML file has a `CONFIG` block with defaults, including:

| Setting | What it does |
|---|---|
| `mdiCss` | Where the Material Design Icons font loads from (a CDN by default). |
| `updateRepo` | The GitHub repository the update check reads releases from (`''` turns it off). |

## Troubleshooting

- **A card is missing.** A card only shows on the pages it was added to; open Edit mode and add it with **+ Add**.
- **No icons, only emoji.** The icon font didn't load. Self-host it with `mdiCss`.
- **"Couldn't check GitHub for updates"** is harmless: the tablet couldn't reach GitHub.
- **"Couldn't read the saved layouts"** means Home Assistant couldn't be reached or refused; the message says why.
- **Areas says an area is not mapped.** Map that room to the area in the vacuum's settings in Home Assistant, or untick it in the card's area list.
- **The timer chime doesn't play.** Check that `lite-dash-timer.mp3` is in the `lite-dash` folder beside the HTML file and the speaker can reach Home Assistant's address.
