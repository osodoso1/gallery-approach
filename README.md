# Gallery Approach

A personal, just-for-fun screensaver. It shows open-access works of art, beautiful photography and your own photos, using the old-school PowerPoint slide transitions (Checkerboard, Dissolve, Newsflash, Blinds, Wheel, Cube, Fold, Curtains, Airplane and 30-some more). The art comes first: after a few seconds without a touch, everything but the art and the clock fades away. The next plane landing at SFO, which passes right over Foster City, waits behind a small tab in the corner. Under the clock you get weather, UV, air quality and a sneeze outlook. A side panel holds your calendar and a little to-do board. There's also a hidden air-traffic-control game.

Every picture says where it came from: source, title, artist, date and licence, plus a link to the original.

---

## Where should it live?

It's one web app, so all of these work. They differ in what they can reach and how they sync.

| Where | Art, photos, flights, weather, location | Syncs between your devices | Setup |
|---|---|---|---|
| **Website** (GitHub Pages) | Yes: museums, NASA, Wikimedia, weather, location. Add the free worker for flights, plane photos, calendars, Spotlight and Bing | With the worker: board, events, calendar links | Push this folder to a GitHub repo, then Settings → Pages → Source: **GitHub Actions** (workflow included) |
| **Raspberry Pi** + any screen at home | Everything, plus a photo folder | Yes, every screen that opens the Pi's address | `bash scripts/pi-setup.sh` |
| **claude.ai page** | Your photos, generative art, simulated flights only (claude.ai blocks outside sites and location) | Yes, automatically through your claude.ai account, photos included | Nothing: it's the link you already have |

The iPhone, iPad and Android all just open the website (or the Pi's address) and **Add to Home Screen**. On a Mac, [WebViewScreenSaver](https://github.com/liquidx/webviewscreensaver) (`brew install --cask webviewscreensaver`) turns it into a real screensaver.

### Website + free worker (no Pi needed)

1. Create a repo (e.g. `gallery-approach`), push this folder, and turn on **Settings → Pages → Source: GitHub Actions**. The site appears at `https://<you>.github.io/gallery-approach/`.
2. Optional, but it unlocks everything: deploy the Cloudflare Worker in `worker/` (free plan, 4 commands in `worker/README.md`). Then on each device go to ⚙ → Sync & devices, paste the worker URL and your sync key.

## Quick start (any computer with Node 18+)

```bash
node server/server.js
# → open http://localhost:8080
```

No `npm install` needed; the server has zero dependencies. Put photos in `photos/` (subfolders become album names).

## Raspberry Pi kiosk

Written for Raspberry Pi OS Bookworm (desktop). I couldn't test it on real Pi hardware, so if a step complains, the script prints what to do.

```bash
git clone <your copy> ~/gallery-approach   # or copy this folder over
cd ~/gallery-approach
bash scripts/pi-setup.sh
sudo reboot
```

The script installs Node if needed, runs the server as a `gallery-approach` service, turns off screen blanking, and launches Chromium full-screen at login. Afterwards:

- **Other screens:** open `http://<pi-ip>:8080` (the script prints the address)
- **Logs:** `journalctl -u gallery-approach -f`
- **Your photos:** copy them into `~/gallery-approach/photos/`. The server rescans every minute and reads the date each photo was taken.

## iPad / iPhone as a frame

1. Open `http://<pi-ip>:8080` (or your static host) in Safari.
2. Share → **Add to Home Screen**, then launch it from the home screen (full screen, no browser bars).
3. Settings → Display & Brightness → Auto-Lock → **Never** (keep it plugged in).
4. Optional: Settings → Accessibility → **Guided Access**, so it stays in the app.

Add photos from your library under ⚙ → My photos. They're resized and kept on that device only.

---

## Using it

- **Swipe** left for the next picture and right to go back. The picture follows your finger: let go past about a fifth of the screen (or flick) and it slides away with the next one right behind; let go early and it springs back. Swipes work anywhere over the picture, including on the caption and the clock, but not on buttons or open panels. On a Mac or PC you can drag with the mouse, or use **← →**.
- **Tap the art** and everything disappears (clock, weather, caption, flight tab, controls), leaving only the art. **Tap again** and it all comes back. **Double-tap anywhere** that isn't a button (even on top of the open weather panel or the caption) always hides everything. **H** does the same on a keyboard.
- **Calm by default.** If everything is showing and you leave it alone, it fades on its own; a tap (or moving the mouse) brings it back: the control bar, weather, chips, caption and the flight tab. The control bar slides away after a few seconds; the rest fades after 20 s (⚙ → Slideshow → *Hide everything but the art after*: 10 s to 5 min, or never). Each new picture still shows its caption for a few seconds, so you always see where it came from.
- **The clock stays** when everything else fades. The 🕒 button in the control bar opens **On screen**, with three buttons, **Everything**, **Clock & date** (just the time and date over the art) and **Art only**, plus the clock switch and what a tap on the art should leave: *Art only* (the default), *Clock & date*, or *Both in turn* (everything → clock & date → art only → everything). Keys: **D** clock & date, **H** art only, **K** clock on/off.
- **Genres (▦ in the control bar, or G)** is a drop-down with a checkbox for each kind of picture: Paintings & museum art, Photography, Movie posters, Science, Space, Cartoons & early film, Nature & museum video, Living art, Generative art and My photos. Ticked genres share the screen; unticked ones never show. Tap **▾** on a genre (it shows how many of its sources are on, like `4/7`) to drop down the specific sources and APIs behind it, each with its own checkbox and where it comes from (`api.artic.edu · 8 lined up · from 5,000 works`, `api.harvardartmuseums.org · needs a free API key`…). Unticking a source remembers its level for when you tick it again, and ticking a source in an unticked genre turns the genre back on. If a ticked genre can't show anything (its sources are off, or it needs a key or the Pi server), it says so. *Fine-tune sources* sets each one to Low, Normal or High.
- **Shuffle** (in the same drop-down) plays one genre at a time, picked at random: a few movie posters, then some science, then paintings… Every ticked genre gets an equal turn, however many sources it has, and a small note says which genre is up. **Shuffle now** (or **X**) jumps to a different genre straight away, even when Shuffle is off.
- **⏱ in the control bar** sets how often the picture changes: 30 sec up to 1 hr (default 2 min). Generative pieces stay at most 2 min.
- **← →** previous / next picture · **space** pause · **I** about this picture · **K** clock · **H** art only / show all · **D** clock & date only · **G** genres · **W** weather screen · **O** snow globe · **X** shuffle now · **T** transitions · **P** photos · **C** calendar · **R** radar · **S** settings · **F** full screen
- **Tap a caption** (or ⓘ) for *About this picture*: the source, artist, date, medium, credit line, licence, which server the image file came from, and a link to the original.
- **Weather** sits under the clock as a drop-down: tap to open UV, air quality, the sneeze outlook and more, or hide it. **Day | Week** at the top switches between today (with an hour-by-hour strip) and the next 7 days; tap any day for its hours, rain amount, wind and gusts, UV, air quality and sneeze outlook. It's also the **Weather** tab in the side panel. Location comes from your device ("Use my location"), a place you search for, or your flight spot.
- **The flight tab** (bottom right, e.g. `✈ CX 1436 1:42`) brings up the flight strip; the ⌄ on the strip tucks it away again. Want the strip showing all the time, or not at all? ⚙ → Flights → *Flight strip*.
- **Tap the flight strip** for the full card. It shows a real photo: the exact plane from Planespotters when there is one, otherwise a free-licence photo of the same airline and type from Wikimedia Commons (for simulated flights too), labelled with what it shows and who took it. **Photo / Drawing** flips to the app's drawing of the type.
- **Big radar** (tap the little radar on the strip, or **R**): tap any plane to see it. On a phone the **compass is on by default**: the radar turns to match the way you're facing, the cone shows where you're pointing, and it tells you which plane is in front of you, how far away it is and how high to look ("look up 9°"). (An iPhone asks for Motion & Orientation access at your first tap, because Safari only allows that question after a tap. Tap **Compass** on the big radar to switch it off or back on.) Hold the phone flat like a map, or up like a camera. If it's a few degrees off, the ‹ › buttons line it up.
- **Easter egg:** long-press the flight strip, triple-tap the flight number, or type ↑↑↓↓←→←→BA. Your first plane is the one landing right now (or the last one the radar saw). Drag it to its runway, then keep the rest of the traffic apart. **2×** in the corner doubles the speed. Every so often the tower tells a plane to make a 360 for spacing, and it spins round once or twice before carrying on.

**Living art** is a source of animated pieces the app draws live, in the flat, calm style of [Pong Wars](https://github.com/vnglst/pong-wars): Pong Wars itself (after Koen van Gilst's original, MIT licence) in six two-colour palettes (Latte vs Roast, Day vs Night, Matcha vs Charcoal, Sakura vs Ink, Sand vs Sea, Clementine vs Plum), a tag-team twist where the balls trade sides when they meet, and Four Seasons with four teams; Conway's Game of Life with fading trails; Langton's ants; a murmuration of starlings at dusk (Reynolds' boids); and the app's own cartoon pieces: a rocket launch, bacteria growing and dividing in a petri dish, a spinning DNA double helix, flung paper planes, an orrery, fireworks over a city and an aquarium. Each piece is credited in its caption and About card. ⚙ → Slideshow → *Living art* turns it up, down or off, and sets how long each piece stays (3 min by default).

**Motion** sources add real video, played muted on a loop for up to 2 minutes: NASA time-lapses and visualizations, open-licence clips from Wikimedia Commons (including museum uploads and early films like *Gertie the Dinosaur*), early animation from the Internet Archive (1900–1930, public domain in the US), and Europeana's open video from European museums (add a free key in ⚙ → Genres & sources). They start on *Low*; turn them up in the same place.

**Classic cartoons** (on *Normal*) plays a hand-checked list of cartoons released in 1930 or earlier, which are public domain in the US: early Mickey and Minnie (*Plane Crazy*, *Steamboat Willie*, *The Karnival Kid*, *The Chain Gang* and *The Picnic* with the dog who became Pluto), the Silly Symphonies (*The Skeleton Dance* …), Oswald the Lucky Rabbit, the Alice Comedies, 1930 Betty Boop, Flip the Frog and silent Felix. Anything dated after 1930, plus remakes, colorized versions and re-releases, is skipped. Only these original films are free to use. The characters themselves are still trademarks.

**Movie posters** are classic film posters from Wikimedia Commons, one year at a time (mostly 1910–1965). Commons only keeps free files, and most US posters from before 1964 are public domain because they carried no copyright notice or the copyright was never renewed. Each one is shown whole, credited with its studio or artist, year and licence.

**Science** mixes featured micrographs, crystals, minerals and specimens from Wikimedia Commons with the great scientific illustrators (Haeckel's *Kunstformen der Natur*, Hooke's *Micrographia*, Trouvelot's astronomical drawings, Audubon, Merian, Seba, Bentley's snowflakes, Ramón y Cajal's neurons), plus the Wellcome Collection's science images (CC BY or public domain): pollen and diatoms under the microscope, molecules, botany, astronomy. Medical pictures that could be upsetting (surgery, disease, wounds) are filtered out.

**Generative art** is drawn by the app itself, in code, right on your screen (nebulas, auroras, dusk scenes, geometric compositions). It isn't a photo and it isn't AI. It mixes in now and then, and fills in when real art can't load. **Don't want it?** ⚙ → Slideshow → *Generative art* → **Off** (or tap *Don't show generative art* in a generative piece's About card). With it off, if nothing new can load, recent pieces of real art come round again.

## Sources & licences

| Source | What | Licence shown | Needs |
|---|---|---|---|
| The Met | Open Access works | CC0 | — |
| Art Institute of Chicago | Public-domain works | CC0 | — |
| Cleveland Museum of Art | Open Access works | CC0 | — |
| SMK (National Gallery of Denmark) | Public-domain works | Public domain | — |
| Rijksmuseum | Paintings via Linked Art (beta) | Public domain | — |
| V&A | Paintings, prints, design | © V&A, personal use | — |
| Harvard Art Museums | Open images | per museum | free API key |
| Wikimedia Commons | Featured pictures | per image (CC BY-SA etc.) | — |
| NASA Image Library | Space & Earth | NASA media guidelines | — |
| Movie posters (Wikimedia Commons) | Classic film posters, mostly 1910–1965 | Public domain (per file) | — |
| Science pictures (Wikimedia Commons) | Micrographs, crystals, specimens, Haeckel and other classic plates | per image (PD / CC) | — |
| Landmarks (Wikimedia Commons, Wikipedia nearby search) | Famous places near you, with their weather | per image (PD / CC) | — |
| Wellcome Collection | Science and medicine images | CC BY / CC BY-NC / public domain | — |
| Windows Spotlight | Lock-screen photography | © credited photographer | Pi/computer server |
| Bing daily image | Daily photography | © credited photographer | Pi/computer server |
| Your photos | This device and/or `photos/` | yours | — |
| Living art | Animated pieces drawn live (Pong Wars, Life, Langton's ants, starlings) | MIT (Pong Wars) / classic algorithms | — |
| NASA video | Time-lapses and visualizations (played muted) | NASA media guidelines | — |
| Wikimedia Commons video | Open-licence clips, incl. from museums and archives | per file (CC / public domain) | iOS 18+ for WebM |
| Early animation (Internet Archive) | Cartoons and animated films 1900–1930 | Public domain in the US | — |
| Classic cartoons (Internet Archive, Commons) | Early Disney, Betty Boop, Flip the Frog, Felix · 1930 or earlier | Public domain in the US | — |
| Europeana video | Open video from Europe's museums and archives | CC0 / PD / CC BY / CC BY-SA | free API key |
| Generative studies | Made on the device | yours | can be turned off |

Each source keeps a few pictures lined up (just their details; the image downloads right before it shows) and tops up as it goes. Searches ask how many results there are, then jump to a random page anywhere in them (within the roughly 10,000-result limit these APIs allow), so over time the whole open collection comes round, not just the top hits. The Rijksmuseum is searched by famous names half the time and by random year (1500–1920) the other half. The app remembers the last 900 pictures so it doesn't repeat itself.

Google Arts & Culture has no public API, so it can't be included automatically. Spotlight and Bing use the same public endpoints as [Spotlight-Downloader](https://github.com/ORelio/Spotlight-Downloader) and [SpotlightGallery](https://github.com/Qzincs/SpotlightGallery). The server saves each image to `data/cache/` so your pool grows over time.

## X posts

Settings → **X posts**: paste X profile links, post links or @names (several at once is fine). Accounts you follow and posts you save become a genre in the Genres menu, with a checkbox for each account. Each slide is X's own embed (a post, or an account's latest posts) on a card, so nothing is downloaded or copied, and the card's **Follow on X** button opens X so you can follow the account there.

- Videos in X embeds start when you tap them (X's embeds can't be started by the page). When you tap into a post, the slideshow pauses on it until you tap outside it.
- **Open on X** opens the post in the X app or site, where X's own share menu can save a video (for X subscribers, when the poster allows downloads).
- Only public accounts can be shown, and a post that's been deleted is skipped.
- The X script loads only when there's something to show. Pages that block outside content (like a page opened inside claude.ai) can't show X embeds.

## Headlines

A second app in the same site, at **/headlines/** (https://osodoso1.github.io/gallery-approach/headlines/): a revolving magazine of the latest stories. Each story is a full-screen page with its photo, a big headline, the publication and how long ago it was published. It uses the gallery's clock, weather, transitions and controls.

- **Topics** (each is a genre in the Genres menu; untick any): Men's style (GQ, Esquire, Hypebeast, Highsnobiety, Permanent Style, Put This On, Heddels, Die, Workwear!, Dappered, Gear Patrol, Man of Many), Women's fashion (Vogue, Harper's Bazaar, ELLE, Who What Wear, Fashionista, WWD, Hypebae, Refinery29), Watches & accessories (Hodinkee, Fratello, Monochrome, Worn & Wound, Time+Tide, aBlogtoWatch, Quill & Pad), Tech (The Verge, Ars Technica, TechCrunch, Wired, Engadget, 9to5Mac, MIT Technology Review), Hacker News (the current front page), Cars (Jalopnik, Motor1, Car and Driver, Road & Track, The Drive, Carscoops, Electrek, Hagerty), Science (Quanta, Science News, New Scientist, Phys.org, NASA, Scientific American, Space.com).
- **Shuffle** is on: one topic at a time, a few stories each, newest unseen stories first. A new page every 15 seconds by default (10 seconds to 5 minutes in the ⏱ menu).
- Tap **Read the story** for the details and a link to the original. Stories without a photo get a type-only page in the topic's colour (Settings → Headlines can leave them out, and sets how far back to go: 1 day, 3 days or a week).
- **How it's fed:** browsers can't read most RSS feeds directly, so the publish workflow gathers them every half hour (`scripts/build_headlines.py`, standard-library Python) into `headlines/data/feed.json`, which the app reads. A feed that fails keeps its stories from the last run. Add or remove a publication in `headlines/sources.json`.
- GitHub pauses scheduled workflows in a repository with no activity for 60 days. If the stories stop updating, run the workflow once from the Actions tab (or push anything) to wake it up.

## Flights

- Positions: free community ADS-B feeds (adsb.lol, airplanes.live, adsb.fi), checked every 10 s, with automatic failover.
- Route (origin) and registration: [adsbdb](https://www.adsbdb.com), which is crowd-sourced and occasionally stale.
- Photo: [Planespotters.net](https://www.planespotters.net) for the exact plane, else [Wikimedia Commons](https://commons.wikimedia.org): that registration, then the same airline and type, then Wikipedia's lead photo of the type. Always credited with the photographer and licence; cached on the device.
- **Where the radar is centred:** your device's location by default (it updates every 15 minutes, and stays on that device; it never syncs). Or pick a place: ⚙ → Flights → *Centre the radar on* → *A place I pick*, then search a city or ZIP. The big radar shows where it's centred, with a *Change* button.
- **Compass:** tap Compass on the big radar once (iPhone asks for Motion & Orientation access). It stays on, and both the big radar and the little one on the strip turn as you turn. Tap it again to switch it off.
- **Passengers:** aircraft don't broadcast this, so the app shows the typical seat range for the aircraft type.
- The default spot is a point in Foster City, right under the 28L/28R approach. Set your exact spot in ⚙ → Flights ("Use my location" works over HTTPS or on the Pi itself).
- If live data can't be reached, the strip says **SIMULATED** and shows made-up flights on the real 28L/28R approach path. It never passes these off as live.

## Weather screen & landmarks

A second screen that puts the weather first (🕒 → **Screen → Weather & landmarks**, the weather button in the control bar on bigger screens, the *Weather screen* button in the weather drop-down, or press **W**).

- **What it shows:** full-screen photos of the landmarks around you, each with the live weather *at that landmark*: a big temperature, the conditions in plain words, feels-like, high and low, wind, humidity, visibility, cloud, the next eight hours, and the local time if it's somewhere else.
- **The weather is drawn over the picture.** Fog banks drift across the Golden Gate Bridge when visibility there is low; rain and snow fall at an angle set by the wind; thunderstorms flash; clear days get a warm sun glow, overcast ones go grey, and night dims the scene with a moon and a few stars. Changes fade in.
- **Where the landmarks come from:** a built-in list of 350 landmarks in 57 countries, grouped by city, state and country. In the Bay Area that's the Golden Gate Bridge, Coit Tower, Alcatraz, the Bay Bridge, the Painted Ladies and more; in Tokyo it's Tokyo Tower, Shibuya Crossing, Sensō-ji, the Skytree, with Mount Fuji a step out.
- **City / State / Country / World** chooses how far out to look from where you are (your weather location). The first landmark of your nearest city is the favourite and comes round about every third picture; **★ Favourite** picks another, and **Stay here** shows only one.
- **Somewhere new?** If the app has nothing built in near you, it asks Wikipedia for the best-known places within about 6 miles that have a picture, and adds them on this device by itself. *Find landmarks* in ⚙ → Weather & landmarks does the same on demand.
- **Change place** lets you pick any built-in city or search anywhere, so you can watch the weather in Kyoto from Foster City.
- **Effects on the art too:** in the ordinary gallery, landmark pictures (the *Landmarks* genre) get their own weather, and your local weather can drift over the art and your photos (fog, rain, snow and storms only, so paintings keep their colours on a clear day). Both are switches in ⚙ → Weather & landmarks, with Subtle / Normal / Strong and a 9-second preview of each effect.

- **Snow globe** (🕒 → **Screen → Snow globe**, the *Snow globe* button on the weather screen, the switch in ⚙ → Weather & landmarks, or press **O**) is a third screen: a black room, a glass dome on a tabletop, and the landmark inside it with the weather happening inside the glass. The Golden Gate Bridge is a glowing model drawn in code: lit up orange with road lights, tower beacons and the city behind it at night, plain orange against blue sky and green headlands by day. Fog rolls behind and in front of the towers, rain and snow fall inside the dome (snow settles on the floor), storms flash, and the scene is mirrored faintly in the table. Other landmarks are their photos set inside the dome and lit for the hour. Inspired by Karen X. Cheng's weather snow globe.
- **Two Golden Gate Bridges** take turns in the globe: the glowing one seen straight on, and a 3D one: a real model of the towers, both main cables, every suspender rope and the roadway truss, seen in perspective through a camera that slowly swings, with floodlit towers, road lights, red beacons and soft reflections on the water at night, sun and haze by day. ⚙ → Weather & landmarks → *Golden Gate view* picks one or both.
- **Landmark stories:** under each landmark's name is the start of its story from Wikipedia; tap **Story** for the rest (credited, CC BY-SA). One switch turns them off.
- **Day and night** follow the clock at the landmark, not yours: moon and stars after dark, sun by day, a warm sky for about 50 minutes either side of sunrise and sunset. The room around the globe follows too: window daylight by day, warm at sunset, dark at night. On the photo screen it picks night-time photos of the landmark at night and sunset photos at sunset (when Wikimedia Commons has some), and daytime ones by day. One switch turns it off.

Photos are from Wikimedia Commons (quality images first), credited with their licence. Weather is Open-Meteo model data for the landmark's coordinates, refreshed every 10 minutes. It isn't a sensor on the bridge.

## Weather, UV, air quality, sneeze outlook

[Open-Meteo](https://open-meteo.com) provides weather, UV and US AQI with no key and no fee. There's no free pollen count for the US (Open-Meteo's pollen data only covers Europe), so instead of a count the app shows a **sneeze outlook**: an estimate that combines the typical pollen season for the month with today's wind (stirs pollen up), humidity, rain (washes it out) and air quality (smoke, smog and dust irritate noses too). It always says why, e.g. "grass pollen season · breezy, which stirs pollen up". It's a hint, not a measurement.

## Sync

- **claude.ai page:** settings, to-do board, events and (if you leave it on) photos sync automatically through your claude.ai account. API keys and calendar links stay on each device.
- **Pi:** everything that opens the Pi's address shares one board, events list, calendar links and photo folder.
- **Website:** add the Cloudflare Worker and a sync key (⚙ → Sync & devices) to sync the board, events and calendar links.

## Calendar & to-dos

⚙ → Calendar takes iCal links: Google ("Secret address in iCal format"), iCloud (public calendar link), or Outlook (published ICS). Most providers block browsers from reading these directly, so they load through the Pi server. Events you add by hand and the to-do board always work. With the server, the board, your events and calendar links sync across all your screens.

## Privacy

Personal photos stay in the browser (IndexedDB), in your Pi's `photos/` folder, or, on the claude.ai page with photo sync on, in your own claude.ai account (⚙ → Sync & devices to turn that off). They never go anywhere else. The Pi server and the worker only fetch from an allowlist of the public APIs above, plus the calendar links you add.

## Files

```
index.html, css/app.css     page + design system
js/fx.js                    the transitions (add your own with def(...))
js/sources.js               image sources + the mixer
js/flights.js, radar.js     SFO arrivals data, strip, radar
js/game.js                  the tower game
js/env.js                   weather / UV / AQI / sneeze outlook
js/planner.js               calendar (iCal + RRULE), to-do board, weather tab
js/cloud.js                 sync through your claude.ai account (claude.ai page only)
server/server.js            companion server for a Pi or computer (Node 18+, no dependencies)
worker/                     free Cloudflare Worker for the website version (proxy + sync)
.github/workflows/pages.yml publishes the website to GitHub Pages
scripts/pi-setup.sh         Raspberry Pi kiosk setup
photos/                     your photos (when using the server)
headlines/                  the Headlines app: js/hl.js (magazine pages), sources.json (the feeds), theme.css
scripts/build_headlines.py  gathers the feeds into headlines/data/feed.json (runs in the publish workflow)
scripts/build_headlines_page.py  builds headlines/index.html from index.html
```

Personal, non-commercial project. Fonts: Fraunces, Inter, JetBrains Mono (SIL OFL).
