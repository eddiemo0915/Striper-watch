# NJ Striper Watch: bird scan runbook

Artifact: https://claude.ai/artifact/Xf8WhnE55AA56kR5j9xEqd (collections `birds`, `feed`; assets hold the stills).

Each scan:
1. `node /mnt/project-files/striper-watch/capture.js <scratch>/scan-<HHMM>` (run in background, takes ~8 min; opens each cam's own public page and grabs one frame; 26 of 54 cams work, the rest use other players).
2. `/mnt/project-files/striper-watch/sheets.sh <scratch>/scan-<HHMM>` then Read each `sheet_NN.jpg`. Open a full-size frame only when a sheet shows something that might be birds.
3. Score each cam 0-10 for birds over WATER: 0 none; 1-3 a few scattered or resting birds; 4-6 a loose group working or circling one area; 7-10 a tight flock diving, especially with whitewater or bait showing. Ignore birds on sand, roofs, poles. A fogged lens or no water in view is 0 with a note saying so.
4. Upload `up/*.jpg` as assets (Artifact publish, `asset: true`, `url`, `file_paths`, max 25 per call). ArtifactData `list` birds to get versions and old `frame` ids, then one `batch` of `update` writes: `{score, note, at: <UTC ISO now>, frame: <new asset id>}` with `if_version`. Then delete the old frame assets (Artifact `delete` with `url` + `path` = old id).
5. Refresh `feed/conditions` with NOAA latest wind / water_temperature / air_temperature for stations 8531680 (Monmouth), 8534720 (Ocean wind + Atlantic), 8536110 (Cape May): `{at, r:{Monmouth:{wind,gust,dir,water,air},Ocean:{...},Atlantic:{...},"Cape May":{...}}}`. NOAA is reachable with curl now that the environment network is unrestricted.
6. If any cam scores at or above 6: post one short message in the thread naming the cams and scores, and send a push notification. Otherwise stay silent and end the turn with no reply.
7. If the tide table in the page is within 3 days of running out (it ends Dec 7, 2026), write `feed/tides` `{stations:{sh,mq,bg,ac,cm}}` in the page's compact format ("MMDDhhmmH4.8 ..." space-separated, EST) for the next 10 days.
