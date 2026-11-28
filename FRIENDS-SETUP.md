# Get your own Striper Watch (step by step)

This gives you your own copy of Striper Watch:

- your own dashboard web page,
- your own bird scanner that looks at the beach cams and scores them,
- your own phone alerts.

It uses **your own** AI account (Claude or ChatGPT/OpenAI) and **your own** alert channel. Nothing is shared with Eddie's account, and you pay only for your own AI use. A scan of about 40 cams usually costs a few cents to roughly 25 cents, depending on the AI model.

**Two ways to join in. You can do either one, or both:**
- **Help improve the shared project (collaborator):** Eddie adds you as a collaborator on his repo. You suggest changes there, and once Eddie approves one it goes live for everyone: the public page, his scanner and his dashboard. See TUTORIAL.md section 6. This guide isn't needed for that.
- **Run your own scanner, alerts and dashboard (your own copy):** follow this guide. It's a separate copy because a scanner needs its own AI key, alert topic and on/off settings, and those can't be shared in one repo. Your copy picks up Eddie's approved improvements with one click (see "Keeping your copy up to date").

If you only want to watch, Eddie's public page needs no setup: https://eddiemo0915.github.io/Striper-watch/

You need about 20 minutes, a computer, and your phone. You don't need to know anything about coding.

---

## Step 1. Make a free GitHub account
1. Go to **https://github.com/signup** and sign up (email, password, username).
2. Remember your **username**. Your dashboard address will be `https://YOUR-USERNAME.github.io/Striper-watch/`.

## Step 2. Copy the project (a "fork")
1. Go to **https://github.com/eddiemo0915/Striper-watch**.
2. Click **Fork** near the top right, then **Create fork**.
3. You now have your own copy at `https://github.com/YOUR-USERNAME/Striper-watch`. Every step below happens in **your** copy.

## Step 3. Get an AI key (pick ONE)
The scanner sends each cam picture to an AI that counts birds, anglers and boats.

**Claude (Anthropic)**
1. Go to **https://console.anthropic.com**, sign up, and add a payment method under **Billing**. $5 lasts a long time.
2. Open **API Keys** → **Create Key**, name it "striper", and copy the key (it starts with `sk-ant-`).

**ChatGPT (OpenAI)**
1. Go to **https://platform.openai.com**, sign up, and add credit under **Billing**. A ChatGPT Plus subscription does not cover this; it is billed separately.
2. Open **API keys** → **Create new secret key** and copy it (it starts with `sk-`).

Treat the key like a password. Never paste it into a file, an issue or a chat.

## Step 4. Set up phone alerts (free)
1. Install the **ntfy** app (iPhone App Store or Google Play).
2. Make up a long, private topic name that nobody could guess, for example `striper-yourname-8h3k29xq`. **Anyone who knows this name can read your alerts and send you fake ones**, so keep it secret.
3. In the app, tap **+** and subscribe to that topic name (server: ntfy.sh).
4. Turn on notifications for ntfy in your phone settings. For blitz alarms, also allow it through Do Not Disturb or Focus mode.

Optional, and the loudest option: a **Pushover** account ($5 one-time on your phone) can sound a siren that repeats until you open it. You'll need its user key and an app token from pushover.net.

## Step 5. Put your keys into GitHub (kept secret)
1. In your copy on GitHub, click **Settings** (top bar) → **Secrets and variables** (left side) → **Actions** → **New repository secret**.
2. Add these, one at a time. The **Name** must match exactly; paste your value into **Secret**:

| Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | your Claude key (if you picked Claude) |
| `OPENAI_API_KEY` | your OpenAI key (if you picked ChatGPT) |
| `NTFY_TOPIC` | your secret ntfy topic name from step 4 |
| `PUSHOVER_TOKEN` and `PUSHOVER_USER` | only if you use Pushover |

GitHub keeps these hidden. Nobody can see them, including you after you save them, and they never show up on your web page.

## Step 6. Turn on the scanner
1. In your copy, click the **Actions** tab. If you see "Workflows aren't being run on this forked repository", click **I understand my workflows, go ahead and enable them**.
2. In the left list, click **My bird scan**. If you see "This scheduled workflow is disabled", click **Enable workflow**.

## Step 7. Turn on your dashboard page
1. Click **Settings** → **Pages** (left side).
2. Under **Build and deployment**, set Source to **Deploy from a branch**, Branch to **main**, folder to **/ (root)**, then click **Save**.
3. After a minute or two, open `https://YOUR-USERNAME.github.io/Striper-watch/`. Add it to your phone's home screen: in Safari, use Share → Add to Home Screen; in Chrome, use the ⋮ menu → Add to Home screen.

## Step 8. Choose your settings and start
Your controls are in one small file. To open it, either use the **Change settings** button on your dashboard, or go to your copy → `myscan` folder → `settings.json` → the pencil icon.

```json
{
  "running": true,          <- true = scanning on, false = off
  "intervalMin": 30,        <- minutes between scans (15 or more)
  "until": "",              <- optional stop time, e.g. "2026-12-01T22:00:00Z" (UTC), or "" for no limit
  "zone": "north",          <- which cams (see the list below)
  "provider": "anthropic",  <- "anthropic" (Claude) or "openai" (ChatGPT)
  "model": "",              <- leave "" for the default, or name a model
  "blitzAt": 7,             <- bird score (0-10) that sets off the loud blitz alarm
  "pushEveryScan": true,    <- true = a quiet summary after every scan, false = blitz alarms only
  "startHourET": 6,         <- first hour to scan (Eastern time, 24h)
  "endHourET": 17,          <- stop scanning at this hour
  "maxCams": 60             <- most cams to send to the AI per scan (keeps cost down)
}
```

The arrows above are notes only. The real file has no arrows. Change only the values, keep the quotes and commas, then click **Commit changes**.

**Zones (areas):**
- `north`: Sandy Hook down to Island Beach SP
- `south`: LBI down to Cape May
- `nj`: all of New Jersey
- `de`: Delaware
- `md`: Maryland
- `va`: Virginia
- `ches`: Chesapeake
- `debay`: Delaware Bay
- `ocmd`: Ocean City MD
- `all`: every cam

You can combine areas with a comma (`"nj,de"`). You can also add `:ocean` or `:bay` to keep only ocean-side or bay cams (`"nj:ocean"`).

**Scan right now:** use the **Scan now** button on your dashboard, or go to **Actions** → **My bird scan** → **Run workflow**. You can type an area there for just that one scan. This works even when `running` is false.

Results appear on your dashboard within about 5 to 10 minutes, and an alert reaches your phone.

**About timing:** GitHub starts scheduled scans when it has room, so a scan can run a few minutes late. Scans only run during your hours.

---

## Keeping your copy up to date
When Eddie or friends improve the project:
1. Open your copy on GitHub.
2. Click **Sync fork** → **Update branch**.

Your settings file stays yours, unless the same lines changed in both copies. In that case GitHub asks you, and you should keep your own values.

## Sending your improvements back to Eddie
Make the change in your copy, using your own Claude or ChatGPT (see TUTORIAL.md section 6). Then click **Contribute** → **Open pull request**. Eddie reviews it. If he approves:
- the public page and his scanner pick it up automatically,
- his private Claude dashboard updates itself on his next scan.

## Troubleshooting
- **No results:** go to **Actions** → **My bird scan**, open the latest run and read the "Should it scan now?" step. It says why it skipped, for example that scanning is off, it's outside your hours, or it's too soon since the last scan.
- **"ANTHROPIC_API_KEY secret is missing" or "OPENAI_API_KEY ...":** the secret name in step 5 doesn't match `provider` in your settings.
- **"AI service answered 401":** the key is wrong. **"answered 429" or "402":** you're out of credit or hitting a rate limit.
- **No phone alerts:** check that the `NTFY_TOPIC` secret matches the topic in the app exactly.
- **Boats section:** it shows Eddie's public boat feed. That costs him nothing and works without setup. To run your own, get a free key at aisstream.io, add it as the secret `AISSTREAM_API_KEY`, and enable the **Boat tracking** workflow.
- **Fishing reports section:** this is empty on your copy. That part runs only on Eddie's Claude scanner.
