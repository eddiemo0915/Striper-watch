# Striper Watch: tutorial

Striper Watch helps surf fishermen find striped bass blitzes from the beach. It watches about 146 public beach, inlet and bay cams from New Jersey down to Virginia Beach and the Chesapeake. It looks for diving birds over the water and tracks party and charter boats. It also collects same-day fishing reports from social media and pushes an alert to your phone when something is happening.

This guide covers what each part does, how the pieces fit together, and how to improve it with your own Claude.

---

## 1. The parts

| Part | Where it lives | Who can use it |
|---|---|---|
| **Live wall + public dashboard** | `index.html` (GitHub Pages: https://eddiemo0915.github.io/Striper-watch/) | Anyone with the link |
| **Control dashboard** | `dashboard/striper-watch.html`, published as a private Claude Artifact | Eddie, plus anyone he shares it with (needs a Claude account) |
| **Private alerts** | ntfy alarm topic + Pushover + Claude push (section 3) | Eddie, plus friends he gives the topic to |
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
        ├─ pubfeed.py   publishes scores, notes and reports for the public dashboard
        └─ notifies     phone push every scan, loud alarm at 7+ or "FISH ON"

GitHub Action (ais.yml) ──> boat positions ──> data branch ──> dashboard + wall
GitHub Action (scanlog.yml) ──> scan log ──> log branch ──> wall
```

---

## 2. Features

### Live wall and public dashboard (`index.html`)
The first page to open. Anyone with the link can see it, no Claude account needed.
- **Birds right now:** the best cams from the latest scan, with each one's score, the scanner's note, angler and boat counts, and points from social reports. Tap a cam's name to jump to it.
- **Boats:** party and charter boats from AIS, including gatherings of boats sitting together and which way they are heading. This currently covers New Jersey and western Long Island waters only.
- **Fishing reports:** same-day first-hand reports the scanner kept after checking them.
- **Conditions:** live NOAA wind, gusts, water temperature and the next tide at Sandy Hook, Atlantic City, Cape May, Lewes, Ocean City Inlet, Annapolis and the Chesapeake Bay Bridge-Tunnel.
- A grid of every cam with a recent still and a "Birds n/10" badge from the last scan. Tap a cam to play the operator's own live player.
- Region and state filters: Monmouth, Ocean, Atlantic, Cape May, Delaware Bay, Delaware, Ocean City MD, Chesapeake MD, Chesapeake VA and Virginia Beach.
- **Scan log:** the latest scan results, including the best cams, birds seen, anglers and boats. Friends can follow along without a Claude account.

### Control dashboard (`dashboard/striper-watch.html`)
This is the page that runs the scanner. It's a private Claude Artifact because its controls start scans that run on Eddie's Claude account. It shows everything the public page shows, plus the controls and the frames the scanner judged.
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

## 3. Private alerts

Alerts are the most important part of the project: they buzz your phone while the birds are still working. They are kept **private** on purpose. If an alert topic leaks, strangers can read every blitz call, and anyone can send fake alarms.

### What gets sent
| Alert | When | How |
|---|---|---|
| **Scan summary** | After every scan | Claude push notification to Eddie's phone (the Claude app). Optional email or text, set on the control dashboard. Includes cams scanned, why others weren't, anglers, boats and links to the top 3 cams. |
| **Blitz alarm** | A cam scores 7+ (the threshold can be changed) confirmed on more than one frame, a confirmed "FISH ON", a fresh high-confidence report, or a tight gathering of party boats within 1.5 nm of the beach | **ntfy** urgent priority, repeated 6 times over 2.5 minutes, with buttons to open the top 3 cams. Plus a **Pushover** emergency siren if Pushover keys are set up. |

### Getting the blitz alarm on your phone (friends)
1. Install the free **ntfy** app (iPhone App Store or Google Play).
2. Ask Eddie for the alarm topic name in a **private** message, such as a text. It's a long random word. It is never in this repo and must never be posted in a group chat, issue, pull request or social media.
3. In ntfy, tap **+**, enter the topic and keep the server as `ntfy.sh`, then subscribe.
4. Make it loud: open the topic's settings and allow urgent notifications to break through Do Not Disturb. On iPhone, also allow Critical Alerts or Time Sensitive notifications for ntfy in Settings → Notifications.
5. Ask Eddie to send a test, or wait for the next blitz.

If the topic ever leaks, Eddie picks a new random name, puts it in `ntfy-topic.txt` in his project folder (never in the repo), and sends the new name privately to friends.

### Pushover (optional, loudest)
Pushover's emergency priority keeps sounding a siren until you acknowledge it. It costs a one-time ~$5 per platform.
- **To add a friend to Eddie's alarm:** Eddie can create a Pushover delivery group with the friend's user key and use the group key as `user`.
- **For your own scanner:** create an application at pushover.net and copy `scanner/config-example/pushover.example.json` to `pushover.json` in your scanner folder with your app token and user key. Never commit it.

### Your own scanner's alerts
If you run your own copy (section 6), copy `scanner/config-example/ntfy-topic.example.txt` to `ntfy-topic.txt` next to the scripts and put your own long random topic in it. Generate a random topic with, for example, `python3 -c "import secrets;print('sw-'+secrets.token_hex(8))"`. `.gitignore` already keeps it out of git.

### Rules for alert code
- Never print, log or commit topic names, Pushover keys, emails or phone numbers. `publog.py` and `pubfeed.py` refuse entries that look like they contain private info.
- The public scan log uses a separate **public** relay topic (`ntfy-log-topic.txt`). Never send alarms there, and never send log data to the private alarm topic.

---

## 4. Adding a cam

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

## 5. Rules

These rules keep the project fair to cam owners and safe for everyone:

1. **Only watch cams the way a normal visitor would.** Never fake a `Referer` or `Origin` header, and never build a relay or proxy that hides where requests come from. Some networks, such as Coastal Camera Network (NJ Beach Cams and The Surfers View), protect their streams with ads. Their pages are only opened as a visitor.
2. **Never commit secrets.** API keys, tokens, the private ntfy alarm topic, Pushover keys and phone numbers all stay out of the repo. `.gitignore` already blocks the usual files. Use the templates in `scanner/config-example/`, and put GitHub Action keys in **Settings → Secrets and variables → Actions**.
3. **Keep scan log entries clean.** No emails, phone numbers or keys. `publog.py` refuses entries that look like they contain them.
4. **Never put other files on the `data` branch.** The boat tracking Action force-pushes it, so anything else there gets wiped.

---

## 6. Improving it with your own Claude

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
3. Ask Claude to **open a pull request** that explains what changed. `main` is protected, so every change needs Eddie's approval before it merges.
4. After a merge:
   - `index.html` (the public page) goes live on GitHub Pages within a minute or two.
   - Anything in `scanner/` goes live on Eddie's next scan. Each scan runs `scanner/sync.sh`, which copies the latest `main` into his scanner folder, but only if every script compiles and `cams.json` is valid.
   - `dashboard/striper-watch.html` (Eddie's private Claude dashboard) updates itself on his next scan. `sync.sh` sees the approved change, checks that its scripts parse, and the scanner republishes the dashboard. Nobody has to ask.

**Note for Eddie when reviewing:** approving a PR is what lets it reach your scanner and your Claude dashboard, so the `Main` ruleset must be Active for that approval step to exist. `scanner/RUN.md` and the scripts are instructions your own Claude follows with access to your alert topic and API keys. Read changes to them carefully before approving. Never approve anything that sends keys, topics or private settings anywhere, or that changes who gets the alarms. The same goes for `dashboard/striper-watch.html`, which runs inside your Claude account and can read your dashboard data: look for new `fetch(` calls to unfamiliar sites.

### Running your own scanner and dashboard
Anyone can run their own Striper Watch with their own AI key (Claude or ChatGPT/OpenAI) and their own phone alerts, at their own cost. **Follow [FRIENDS-SETUP.md](FRIENDS-SETUP.md)**, a step-by-step guide that needs no coding. In short:
- fork the repo,
- add your AI key and private ntfy topic as GitHub secrets,
- enable Actions and Pages,
- set `myscan/settings.json`.

How it works:
- **`.github/workflows/myscan.yml`** runs `scanner/friendscan.py` every 15 minutes. It runs on forks only and never on Eddie's repo.
- `friendscan.py gate` reads `myscan/settings.json` (start/stop, interval, area, hours, AI provider and model, blitz score) and decides whether to scan.
- `friendscan.py scan` runs the same `scan.py` capture, sends each cam's frames to your AI with the scoring rules, writes `feed.json`, `scanlog.json` and `state.json` to your fork's `log` branch, and sends your ntfy and Pushover alerts.
- The wall (`index.html`) detects whose copy it is from the web address. On a fork it reads that fork's own data and shows a **My scan controls** card with buttons for Change settings, Scan now, and How to set up. Boats fall back to Eddie's public boat feed unless the fork runs its own.
- Eddie's own scanner is a Claude Code scheduled task that follows `scanner/RUN.md` with his private Claude dashboard. It is separate and unchanged.

---

## 7. File map

```
index.html                  public live wall (GitHub Pages)
dashboard/striper-watch.html  dashboard artifact source
scanner/RUN.md              runbook each scheduled scan follows
scanner/scan.py             captures frames for a zone
scanner/grab.js             headless-browser frame grabber (visitor-style)
scanner/cams.json           master cam list with capture fields
scanner/publog.py           writes the public scan log
scanner/pubfeed.py          publishes scores/notes/reports for the public dashboard
scanner/sync.sh             pulls approved scanner code from main before each scan, and stages approved dashboard changes
scanner/friendscan.py       friends' own scanner on GitHub Actions (their AI key, their alerts)
myscan/settings.json        friends' scan controls (start/stop, interval, area, AI provider)
FRIENDS-SETUP.md            step-by-step guide to your own copy
scanner/social.py, SOCIAL.md  social reports step
scanner/config-example/     templates for private settings
scanner/capture.js, sheets.sh, snap.py, mapcams.py, SCAN.md, scanner-prompt.txt
                            older NJ-only scanner pieces, kept for reference
ais/                        boat tracking (GitHub Action)
tools/scanlog.py            folds relayed log entries and the feed into log/scanlog.json and log/feed.json
.github/workflows/          ais.yml (boats), scanlog.yml (public log, Eddie's repo only), myscan.yml (friends' scanner, forks only)
```
