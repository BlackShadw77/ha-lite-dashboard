# HA Lite Dashboard

A single-file dashboard for [Home Assistant](https://www.home-assistant.io/), built for **old tablets**. It was made for an iPad mini 2 running iOS 12 Safari, where the standard Home Assistant dashboard no longer works. It is one HTML file with no libraries and no build step, written in plain ES5 so it runs on old browsers. It also works fine in any modern browser.

![Overview in the standard card style](docs/img/overview-standard.png)

> The screenshots in this guide use made-up demo entities, not a real home.

## What it does

- **Tiles** for lights, switches, covers, locks, climate, media players, **robot vacuums**, scenes, scripts, buttons, sensors and more.
- **Hide by default:** nothing appears until you choose it in Edit mode, so the screen only shows what you want.
- **Three card styles:** *Standard* (compact, full controls), *Modern* and *Glance* (big icon or value, tap to act, press and hold for details). The style can be overridden **per card**, and selectors can be dropdowns or buttons.
- **Groups and stacks** to arrange cards, with drag and drop.
- **Calendar** (including beside the clock), with weather forecast and an hourly strip in the day view.
- **Cameras** with refreshing snapshots, live view (with sound), and auto-open on doorbell or motion.
- **Media players** with a library browser, a **media bar** that appears while something is playing, and a media pop-up with Music Assistant's queue.
- **To-do lists** (Home Assistant's built-in To-do and Shopping List): see, tick off, add and remove items.
- **Bubbles:** small launcher buttons at the bottom corner for the media pop-up and your to-do lists.
- **Robot vacuum** card with suction, mop intensity, a map pop-up and clean-by-area.
- **Night dimming**, four **themes**, backup and restore, **layouts saved in Home Assistant** (load them on any device), and a self-update button.

## Install

1. Download these three files from this repository:

   | File | What it is |
   |---|---|
   | `ha-lite-dashboard.html` | The dashboard itself. |
   | `lite-dash.ico` | The browser tab icon (favicon). |
   | `lite-dash.png` | The 180×180 home screen icon, used by **Add to Home Screen** on an iPad or iPhone. |

2. Copy all three into the `www` folder of your Home Assistant configuration (`/config/www/`), keeping the two icon files **beside the HTML file** and keeping their names (the page looks for `lite-dash.ico` and `lite-dash.png` in the same folder).

   ```
   /config/www/
   ├── ha-lite-dashboard.html
   ├── lite-dash.ico
   └── lite-dash.png
   ```

3. Open `http://<your-home-assistant>:8123/local/ha-lite-dashboard.html` on the tablet.

Because the page is served by Home Assistant itself, there is no cross-origin setup to do.

The dashboard still works without the icon files, but the tab shows no icon and **Add to Home Screen** uses a screenshot of the page instead. To use it full screen on an iPad, open the page in Safari and choose **Share → Add to Home Screen**.

### Connect it

On first load you are asked for an address and a token.

![Connect screen](docs/img/login.png)

1. In Home Assistant open your **profile → Security** and create a **long-lived access token**.
2. Paste the token. Leave **Address** blank if the page is served from Home Assistant, otherwise enter the full address.
3. Press **Save**.

**Tip:** create a separate, **non-admin** Home Assistant user for the tablet and make the token from that user. The token is stored in the tablet's browser, so a restricted user limits what a lost tablet could do. The dashboard is built to work with a non-admin user.

All settings are stored **on that device** (browser local storage). To use the same layout on another device, save it in Home Assistant from **Edit → Backup and reset** and load it there (see [Saved layouts](#backup-saved-layouts-and-reset)).

## Using it

### Edit mode

Open the menu (three lines, top right) and choose **Edit**. In Edit mode every card is listed, with a **Shown / Hidden** badge.

![Edit mode](docs/img/edit-mode.png)

- Tap a card to open its settings (name, icon, size, group, visibility and more). Cards follow the master settings in **Look** by default; to change a card's style, name in Glance, or selector type, set **Styling** to *Custom for this card*, and those options appear.
- Use the search box, **Show all** and **Hide all** to choose what appears.
- **Add group** makes a titled box (or a single tile that opens a pop-up). **Add stack** makes a column that holds groups and cards.
- Drag a card or a group heading to move it.
- Collapsible sections hold the global settings: **Look**, **Calendar**, **Cameras**, **Night dimming**, **Backup and reset**.
- Press **Done** when finished.

### Card styles

There are three card styles, set for the whole dashboard in **Edit → Look → Card style** and overridable on any single card (open the card and change **Card style**).

- **Standard:** compact cards with their full controls. Vacuums and air conditioners put their main controls in the header row.
- **Modern:** the same controls in a more modern look, with round icon buttons, a large temperature and pill-shaped selectors. It is designed for vacuums and air conditioners; other cards keep their normal layout with the pill selectors.
- **Glance:** a big icon or value, coloured for status, with no controls. A tap acts, and pressing and holding opens a details pop-up.

![Standard, Modern and Glance cards](docs/img/card-styles.png)

The air conditioner on the right is Standard, the one on the left is Modern, and the middle one is Glance. Below, the vacuums are Standard (left) and Modern (right). Per-card overrides (card editor → **Styling → Custom for this card**) are useful for cards that need more controls, such as a vacuum or an air conditioner, in an otherwise Glance dashboard.

![Glance dashboard](docs/img/overview-glance.png)

### Selector type

Air conditioner modes show icons when you use Buttons (the chosen mode also shows its name) or the Modern pill. Cards with choices (a vacuum's suction and mop intensity, an air conditioner's mode and fan, a media player's source, light effects and so on) show them as **Dropdowns** or as **Buttons**. Set the default in **Edit → Look → Selector type**, and override it on a card under **Styling → Custom** (including **Hidden**). Both types work with every card style.

### Themes

**Edit → Look → Theme** offers Dark, Light, Parchment (old map), Whiteboard (sticky notes) and Christmas. Parchment and Whiteboard also have a **Font** setting.

| Light | Parchment | Whiteboard |
|---|---|---|
| ![Light](docs/img/theme-light.png) | ![Parchment](docs/img/theme-parchment.png) | ![Whiteboard](docs/img/theme-whiteboard.png) |

**Christmas** is white with red accents, pastel baubles in the background and a string of lights under the clock. While it is on, a flip-calendar tile at the bottom of the bubbles counts the days to Christmas (in place of the calendar bubble; tap it to open the calendar), shows a tree and *Merry Christmas* on the day, then goes. With the bubbles hidden, the countdown is a line of text under the date instead. In December the dashboard asks once whether to switch it on, and in January it asks once whether to switch it off (going back to the theme you had). Each device asks for itself, and the answers are not part of the layout.

![Christmas theme](docs/img/theme-christmas.png)

### Calendar

Choose calendar entities in **Edit → Calendar**. Layouts are Full, Compact, Today only and **Beside the clock**. A month pop-up with a day view shows a weather summary and an hourly strip when a weather entity is set.

**+ Add event** in the month pop-up adds an event to any calendar that accepts new events (Google Calendar included, which passes it on to Google): title, calendar, date, all day or start and end times, and optional location and notes. A **calendar bubble** opens the month pop-up too (it is hidden when the calendar is).

![Add event](docs/img/calendar-add-event.png)

### Cameras

Cameras show refreshing snapshots, and tapping one opens a live view with a **Sound** button. Live view modes are WebRTC (sound, low delay), HLS and MJPEG, with automatic fallback. A camera can open by itself when a chosen doorbell or motion entity fires, and the live view can carry buttons for locks, scripts, switches and covers. Set these up in **Edit → Cameras** and in each camera card.

### Night dimming

A dark overlay can come on by schedule or when an entity is on. Tap the screen to wake it, or wake it on motion. Redraws and camera refresh pause while it is dimmed. (A web page cannot turn the tablet's screen off; for that use the tablet's own Auto-Lock or Guided Access.)

### Backup, saved layouts and reset

**Edit → Backup and reset** has:

- **Saved in Home Assistant:** type a name and press **Save this layout**. Any device that logs in as the same Home Assistant user can then **Load** it. Layouts are kept in Home Assistant's own per-user storage, so nothing is put in the `www` folder and no helper is needed. Saving over an existing name, loading (which replaces the device's layout) and deleting each take two taps. The login and server address are never saved.
- **Backup / restore:** the same layout as text, to copy by hand.
- **Clean up unused settings:** removes settings for entities that no longer exist in Home Assistant.
- **Reset layout:** puts the Look settings back to their defaults (two taps).

![Saved in Home Assistant](docs/img/saved-layouts.png)

## Media bar, bubbles and to-do lists

Set these up in **Edit → Media bar and bubbles**: choose which media players and which to-do lists to use, which side the bubbles sit on, and whether the media bar is on.

![Media bar and bubble settings](docs/img/media-bar-settings.png)

### Media bar

While any chosen player is playing, a bar slides up from the bottom with the cover art, title, artist and play/pause and next buttons. Tap the art or title to open that player in the media pop-up. The cross hides the bar until that player next starts playing, and the bar goes away by itself when nothing is playing. If more than one chosen player is playing, a small **1/2** button switches between them.

![Media bar and bubbles](docs/img/media-bar.png)

### Bubbles

The round buttons at the corner open the **media pop-up**, your **to-do lists** (with a count of items still to do) and the **calendar**. The media bubble turns to the accent colour while something is playing.

### Media pop-up

One player at a time, with a tab for each chosen player (the playing one first). It shows the cover art, title, artist and album, a progress bar, and large previous / play-pause / next buttons with **Shuffle** and **Repeat** (off, all, one) beside them when the player supports them. Below are mute and volume, **Browse**, the source, and turn off. The background takes a soft tint from the cover art.

![Media pop-up](docs/img/media-popup.png)

### Search (Music Assistant)

Music Assistant players get a **Search** button. It searches your music services (Spotify included), not just your library, for songs, artists, albums or playlists. **Play** plays a result now and **+ Queue** adds it to the end of the queue.

![Search](docs/img/media-search.png)

### Queue (Music Assistant)

Under a Music Assistant player in the media pop-up, an **Up next** line shows the next track, and **Queue** opens the whole queue where your Home Assistant supports it (the Music Assistant *Get queue details* action with its `limit` option). On older versions only the current and next tracks are shown. Players with no queue to read, such as Chromecast and Google TV, show nothing.

![Queue pop-up](docs/img/media-queue.png)

### To-do lists

A to-do list opens from the to-do bubble or from its own card (to-do entities appear in Edit mode like any other card, under *To-do lists*). Tap the circle to tick an item off or put it back, the cross to remove it, and use the box at the top to add a new item. *Clear done* removes everything that is ticked. The buttons you see depend on what each list supports.

![To-do list](docs/img/todo-list.png)

## Robot vacuum

A vacuum card shows its state and has **Start / Resume / Pause** and **Dock** buttons, a **Suction** selector, and (when the vacuum supports them) **Mop intensity**, **Areas** (clean by area) and **Map**. In the Modern style these are round icon buttons in the card header. Under the name the card shows the **battery** level and the **current room** when they can be found, for example *Docked · 🔋 85% · Kitchen*.

The battery comes from a sensor named after the vacuum (for example `sensor.s7_battery`) or the vacuum's own battery level. The room comes from `sensor.s7_current_room` (Roborock's name) or another sensor of the vacuum with "room" in its name that is not a number. Pick other sensors in the card editor under **Battery sensor** and **Current room sensor**.

### Clean by area

**Areas** opens a grid of your Home Assistant areas, each with its Home Assistant icon. Tap the areas to clean, then press **Clean N areas**. This calls Home Assistant's `vacuum.clean_area` action, the same one behind the *Clean by area* button on the vacuum card in Home Assistant.

![Clean areas pop-up](docs/img/vacuum-areas.png)

Requirements:

- Home Assistant **2026.3 or newer**.
- A vacuum integration that supports area cleaning.
- The vacuum's rooms mapped to Home Assistant areas (in the vacuum's entity settings in Home Assistant).

**Choosing which areas are listed.** The dashboard cannot read which areas are mapped to the vacuum (that information is only available to admin users). By default the pop-up lists every area, and Home Assistant refuses any that are not mapped, with its message shown in the pop-up. To list only the mapped rooms, open the vacuum card in Edit mode and tap the areas to offer.

![Vacuum card settings](docs/img/card-editor-vacuum.png)

### Mop intensity and map

The dashboard looks for a mop intensity `select` entity and a map `image` (or `camera`) entity that belong to the vacuum, by matching its name (for example `vacuum.s7` with `select.s7_mop_intensity` and `image.s7_map`). The card editor shows what it found under **Mop intensity control** and **Map picture**, and you can pick another entity there if the automatic choice is wrong.

The **Map** button opens the map picture, which refreshes every 10 seconds while it is open.

![Map pop-up](docs/img/vacuum-map.png)

(The map above is a made-up example.)

## Updating

- **Reload latest version** (on the connect and settings screen) re-fetches the file from Home Assistant, so after you copy a new version into `/config/www/` the tablet picks it up.
- Optionally the dashboard can tell you when a newer build exists on GitHub (an *Update available* pill). It never installs anything by itself. The addresses are set in `CONFIG` at the top of the file (`updateUrl`, `repoUrl`).

## Configuration

The top of the HTML file has a `CONFIG` block with defaults, including:

| Setting | What it does |
|---|---|
| `hideByDefault` | Cards stay hidden until chosen in Edit mode. |
| `allTabExclude` | Domains to leave out of the **All** tab. |
| `mdiCss` | Where the Material Design Icons font loads from. It loads from a CDN by default; to work offline, self-host `@mdi/font` and point this at your copy. Without the font, emoji icons are used. |
| `updateUrl`, `repoUrl` | The GitHub update check. |

## Limits and known gaps

- Settings are per device (browser local storage). Use **Saved in Home Assistant** (or Backup / restore) to move them. Saved layouts belong to the Home Assistant user, so devices logged in as a different user don't see them.
- Writing for old Safari means no modern JavaScript or CSS features. Contributions should follow the same rule: `var` and `function`, no arrow functions, `let`/`const`, template strings or optional chaining.
- Sound in live view needs a tap first (an iOS rule).
- The vacuum's mapped areas cannot be detected automatically (see above).
- Not yet built: vacuum spot clean and locate, and a push-to-talk voice button. New to-do lists cannot be created from the dashboard (Home Assistant only makes them by adding an integration, which needs an admin); add them in Home Assistant and they appear in the to-do list picker.
- The Music Assistant queue shows the current and next track only, unless your Home Assistant gives the whole queue.
- Real-device testing has been on one iPad mini 2. Other devices and other vacuum, camera and media integrations may behave differently, so please open an issue if something does not work.

## Troubleshooting

- **"Couldn't check GitHub for updates"** is harmless: the tablet could not reach GitHub.
- **The area list says it couldn't load the areas.** The dashboard reads areas from Home Assistant's area registry (falling back to a template); the message shows Home Assistant's own reason. Opening the pop-up again retries.
- **"Couldn't read the saved layouts".** The dashboard could not reach Home Assistant's WebSocket, or Home Assistant refused; the message shows why.
- **Areas says an area is not mapped.** Map that room to the area in the vacuum's settings in Home Assistant, or untick it in the card editor's area list.
- **No icons, only emoji.** The icon font did not load (no internet to the CDN). Self-host it with `mdiCss`.
- **A card is missing.** Everything is hidden by default; open Edit mode and show it.
