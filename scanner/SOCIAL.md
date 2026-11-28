# Striper Watch: social reports step (for scanner runs)

Written by the "Add live social fishing reports feed" thread. RUN.md calls this between its steps 4 and 5.
ARTIFACT = https://claude.ai/artifact/Xf8WhnE55AA56kR5j9xEqd

S1. Run `python3 /mnt/project-files/striper-watch/social.py` (Bash timeout 240000 ms; start it in the background at the same time as scan.py so it costs no extra time). It prints JSON {at, ran, skipped, cost_est_usd, candidates, rejected_counts}. Paid sources (X, Instagram, Facebook, Reddit) only refresh every 60 minutes; between refreshes it reuses cached posts, so that is normal. If it fails, skip the whole social step and carry on with RUN.md.

S2. Review every candidate yourself. The script has already dropped posts that are old, reposted, ads, outside NJ or not about stripers; your job is the judgment a script cannot make. For each candidate read the text, and if it has img_file, Read that picture. Keep it only if ALL of these hold:
   - It is a first-hand report of fish caught, fish or bait seen, or birds working at a NJ shore spot (a tackle shop reporting a customer's catch counts). Not a question, a forecast, a sale, a meme, an article, a tournament promo, or a "fish are coming" hype post.
   - It reads as happening today ("this morning", "right now", "just now", "tonight", an hour) or gives no hint it is old. Drop anything that says yesterday, last week, a date before today, or that looks like a recap.
   - If there is a photo: it shows what the text claims, and nothing in it contradicts late-November NJ (summer crowds, bare legs and swimsuits on the beach, full green trees, a boat in a far-off setting, a stock or watermark photo, a screenshot of someone else's post). A flag "photo seen before" means drop it unless the same author is clearly posting their own new update.
   Give each kept post conf "high" (specific spot, today, photo or very specific detail like size and lure) or "med" (specific spot and today, but thin detail), and a why of at most 10 words. Drop "low".

S3. ArtifactData get feed/social (it may not exist). Build items = this run's kept posts plus previous items whose at is under 12 hours old, deduped by id, newest first, at most 40. Each item: {"id","src","author","at","text" (cut to 280 chars),"url","place","cams","kind" (blitz|catch|report),"conf","why","img" (the post's picture URL or null)}. Then ArtifactData set feed/social (with if_version if it existed) to:
   {"at": NOW, "items": items, "ran": <ran>, "skipped": <skipped>, "rejected": <rejected_counts>, "kept": <number kept this run>, "reviewed": <number of candidates>}

S4. Fold into this scan (RUN.md step 5 onward):
   - For each cam id in the cams of a kept item at most 3 hours old, add "r" (report points) to that cam's entry in feed/scan scores: blitz 2, catch 1, report 1 (max 3 per cam; high conf adds 1), and "rn": a note of at most 10 words like "X @user 25m ago: blitz at inlet". Do NOT change the cam's picture score "s"; the dashboard shows both. If the cam was not scanned this run, still add an entry {"s": null, "r": ..., "rn": ...}.
   - Ranking for the top three cams and the summary line uses s + r.
   - Summary line: after the birds part, add "Reports: <place> <kind> <age>m (<src>)" for up to two kept items under 3 hours old, or nothing if none. Keep it under 200 characters (cut this part first).
   - The report post (RUN.md step 7) gets a "Social:" line per kept item under 3 hours old: [place kind, age, src @author](url).
   - Blitz alarm (RUN.md step 6b) also fires for a kept item that is conf "high", kind blitz or catch, under 60 minutes old, and not already alarmed (its id is not in feed/social alarmed[]). Title "REPORT PLACE KIND", Click = the post url, first action button = the post, then the two best cams. Append its id to feed/social alarmed (keep the last 50).
