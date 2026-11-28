# Striper Watch: tutorial

Striper Watch helps surf fishermen find striped bass blitzes from the beach. It watches about 146 public beach, inlet and bay cams from New Jersey down to Virginia Beach and the Chesapeake. It looks for diving birds over the water and tracks party and charter boats. It also collects same-day fishing reports from social media and pushes an alert to your phone when something is happening.

This guide covers what each part does, how the pieces fit together, and how to improve it with your own Claude.

---

## 1. The parts

| Part | Where it lives | Who can use it |
|---|---|---|
| **Live wall** | `index.html` (GitHub Pages: https://eddiemo0915.github.io/Striper-watch/) | Anyone with the link |
| **Dashboard** | `dashboard/striper-watch.html`, published as a private Claude Artifact | The owner of that artifact |
| **Bird scanner** | `scanner/` (runs inside a Claude Code project on a schedule) | Whoever runs it |
| **Boat tracking** | `ais/` + `.github/workflows/ais.yml` (GitHub Action) | Runs on GitHub, results on the `data` branch |
| **Public scan log** | `tools/scanlog.py` + `.github/workflows/scanlog.yml`, data on the `log` branch | Shown on the wall |
| **Social reports** | `scanner/social.py` + `scanner/SOCIAL.md` | Part of each scanner run (needs paid API keys) |

### How data flows

```
scheduled Claude run ──> scanner/RUN.md (the runbook Claude follows)
        │
        ├─ scan.py      grabs a fresh frame from every cam in the chosen area
        ├─ social.py    pulls new posts (X, Instagram, Facebook, Reddit)
        ├─ Claude       looks at every frame and scores birds 0-10, checks every post
        ├─ writes       results to the dashboard's database (feed/scan, birds/<cam>)
        ├─ publog.py    adds a line to the public scan log
        └─ notifies     phone push every scan, loud alarm at 7+ or "FISH ON"

GitHub Action (ais.yml) ──> boat positions ──> data branch ──> dashboard + wall
GitHub Action (scanlog.yml) ──> scan log ──> log branch ──> wall
```

---

## 2. Features

### Live wall (`index.html`)
- A grid of every cam with a recent still. Tap one to play the operator's own live player.
- Region and state filters: Monmouth, Ocean, Atlantic, Cape May, Delaware Bay, Delaware, Ocean City MD, Chesapeake MD, Chesapeake VA and Virginia Beach.
- **Scan log:** the latest scan results, including the best cams, birds seen, anglers and boats. Friends can follow along without a Claude account.

### Dashboard (`dashboard/striper-watch.html`)
- **Bird scanning controls:** start and stop, the interval in minutes, how long to run, the scan area and the model. The area can be North NJ, South NJ, Delaware, Maryland, Chesapeake, Virginia, DE+MD+VA or Everywhere. You can also choose how alerts arrive: push, text or email.
- **Bird activity scores:** each cam's latest score, a note and the frame the scanner judged. Birds close to the beach rank higher than birds far out.
- **Cams:** the full list with state, region, water (ocean, bay or inlet) and sort filters. A **Find more cams** button asks the scanner to start a search for new cams in a state.
- **Boat tracking:** a map of party, charter and fishing boats from AIS. It shows which way they are moving and highlights boats that are sitting still, which often means they are on fish.
- **Social reports:** same-day reports from shore spots. Each one is checked for freshness and for photos that don't match the season.
- **Conditions:** NOAA wind, gusts, water and air temperature, plus tides and sun times.
- **Scan log:** the same log the wall shows.

### Bird scanner (`scanner/`)
- `scan.py <zone>` captures every cam in the zone, using the best method each cam allows:
  - `ip`: ipcamlive public snapshot
  - `yt`: YouTube live still
  - `hls`: one frame from an HLS stream with ffmpeg
  - `img`: a direct still image URL
  - `player`: `grab.js` opens the cam's own public page in a headless browser, the same way a visitor would, and saves video frames
  - no field: watch-only, meaning the scanner can't read it yet
- Zone tokens: `all, nj, north, south, de, md, va, ches, debay, ocmd`. Combine them with commas, for example `de,md,va`, and add `:ocean` or `:bay` to filter by water type.
- `RUN.md` is the step-by-step runbook a scheduled Claude follows: claim the scan, capture, score, write results, log, notify.
- `publog.py` adds an entry to the public log.

### Boat tracking (`ais/`)
- `listen.js` listens to the free aisstream.io feed. It needs the GitHub secret `AISSTREAM_API_KEY`. It groups boats into gatherings and writes `ais.json` to the `data` branch every 2 minutes during fishing hours.

---

## 3. Adding a cam

A cam needs to be in **three places**. Keep their `id` the same in all three:

1. `scanner/cams.json`: `{id, name, town, region, water, url, status, state}` plus one capture field (`ip`, `yt`, `hls`, `img` or `player`).
2. `dashboard/striper-watch.html`: one row in `const CAMS=[...]`, in the form `[id, name, town, region, water, url, status, tideStation, sourceLabel]`.
3. `index.html`: one object in `const CAMS=[...]`, in the form `{id, n, t, r, w, u, s (still URL), e (embed URL)}`.

Test it with `python3 scanner/scan.py <zone>` and check that the cam shows up under "scanned" rather than "skip".

Good places to find cams:
- livebeaches.com state and city pages
- worldcam.eu state lists, which name each cam's provider
- opencctv.org, which shows raw feed URLs
- operator pages that embed `ipcamlive.com/player/player.php?alias=...` or `player.brownrice.com/embed/...`

---

## 4. Rules

These rules keep the project fair to cam owners and safe for everyone:

1. **Only watch cams the way a normal visitor would.** Never fake a `Referer` or `Origin` header, and never build a relay or proxy that hides where requests come from. Some networks, such as Coastal Camera Network (NJ Beach Cams and The Surfers View), protect their streams with ads. Their pages are only opened as a visitor.
2. **Never commit secrets.** API keys, tokens, the private ntfy alarm topic, Pushover keys and phone numbers all stay out of the repo. `.gitignore` already blocks the usual files. Use the templates in `scanner/config-example/`, and put GitHub Action keys in **Settings → Secrets and variables → Actions**.
3. **Keep scan log entries clean.** No emails, phone numbers or keys. `publog.py` refuses entries that look like they contain them.
4. **Never put other files on the `data` branch.** The boat tracking Action force-pushes it, so anything else there gets wiped.

---

## 5. Improving it with your own Claude

### Get set up
1. Ask Eddie to add you as a collaborator. He does this in the repo under **Settings → Collaborators → Add people**.
2. Use one of these:
   - **Claude Code on the web** (claude.ai/code): connect GitHub and pick `eddiemo0915/Striper-watch`. Nothing to install.
   - **Claude Code on your computer:** `git clone https://github.com/eddiemo0915/Striper-watch.git`, `cd Striper-watch`, then `claude`.
3. Claude reads `CLAUDE.md` in the repo automatically, so it already knows these rules and the three-places rule for cams.

### Ask for changes in plain English
Example prompts:
- "Find more cams in Cape Charles and Chincoteague VA that show the water, test that they're readable, and add them in all three places."
- "On the live wall, add a button that shows only cams scoring 5 or higher in the last hour."
- "scan.py skips va_capecharles. Figure out why and make it readable without spoofing headers."
- "Make the dashboard's boat map show the last 30 minutes of each boat's track."
- "Add NOAA buoy wave height to Conditions."

### Workflow
1. Ask Claude to **create a branch** and make the change.
2. Ask Claude to **test it**. For the wall, open `index.html` in a browser or have Claude take a screenshot with Playwright. For the scanner, run `python3 scanner/scan.py <zone>`. For the AIS code, run `node ais/listen.js out 2` with your own `AISSTREAM_API_KEY`.
3. Ask Claude to **open a pull request** that explains what changed. Eddie, or whoever owns that part, reviews and merges it.
4. Changes to `index.html` on `main` go live on GitHub Pages within a minute or two.

### Running your own scanner
The scanner is a Claude Code scheduled task that follows `scanner/RUN.md`. RUN.md points at Eddie's private dashboard, so to run your own copy:
1. Publish `dashboard/striper-watch.html` as your own Claude Artifact, with the `db`, `user` and `assets` capabilities.
2. Replace the artifact URL and the `/mnt/project-files/striper-watch` paths in `RUN.md`, `SOCIAL.md` and the scripts with your own.
3. Copy the files in `scanner/config-example/` to their real names (for example `keys/social.json`) and fill in your own keys. Never commit them.
4. Create a scheduled task in Claude Code that says "Follow scanner/RUN.md".

Changes to the scanner logic, such as scoring rules, capture methods or zones, can be tested on your copy and sent back as a pull request.

---

## 6. File map

```
index.html                  public live wall (GitHub Pages)
dashboard/striper-watch.html  dashboard artifact source
scanner/RUN.md              runbook each scheduled scan follows
scanner/scan.py             captures frames for a zone
scanner/grab.js             headless-browser frame grabber (visitor-style)
scanner/cams.json           master cam list with capture fields
scanner/publog.py           writes the public scan log
scanner/social.py, SOCIAL.md  social reports step
scanner/config-example/     templates for private settings
scanner/capture.js, sheets.sh, snap.py, mapcams.py, SCAN.md, scanner-prompt.txt
                            older NJ-only scanner pieces, kept for reference
ais/                        boat tracking (GitHub Action)
tools/scanlog.py            folds relayed log entries into log/scanlog.json
.github/workflows/          ais.yml (boats), scanlog.yml (public log)
```
