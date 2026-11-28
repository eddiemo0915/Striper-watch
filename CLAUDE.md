# Notes for Claude working on Striper Watch

Read TUTORIAL.md first. It explains every part of the project.

Hard rules:
- Never spoof Referer/Origin or build a relay/proxy to get around a cam network's protections, especially Coastal Camera Network (NJ Beach Cams, The Surfers View). Opening a cam's own public page as a normal visitor (grab.js) is fine.
- Never commit secrets: API keys, tokens, the private ntfy alarm topic, Pushover keys, emails or phone numbers. Use scanner/config-example/ templates and GitHub Actions secrets.
- Private alerts (ntfy alarm topic, Pushover) are the most important feature: never print, log, commit or redirect them, and never send alarms to the public log relay topic.
- Changes under scanner/ go live on Eddie's next scan via scanner/sync.sh, so keep scripts compiling and cams.json valid.
- Never write files to the `data` branch (the AIS Action force-pushes it). The public log lives on the `log` branch.
- A cam must be added to all three lists with the same id: scanner/cams.json, the CAMS array in dashboard/striper-watch.html, and the CAMS array in index.html.
- Test before opening a PR: python3 scanner/scan.py <zone> for capture changes; load index.html in a browser for wall changes.
- Work on a branch and open a pull request. Don't push directly to main unless the repo owner asks.
