Full text of Chris's articles (data/fulltext.json), set up 30 Dec 2026.
Own pieces posted only on the site go in data/writing.json as type "post" with an English (field 5) and Chinese (field 16) short summary.
New piece: add the entry to data/writing.json, then add ONE record to data/fulltext.json under its id (w-xxxxxxxx, see writing_id in build.py):
{"slug", "lang": "en"|"zh", "by": [], "title", "blocks": [["p","html"],["h","heading"],["quote",[..]],["ul",[..]]]}. Then python3 build.py.
get.py / li.py / extract.py / clean.py did the first bulk import and OVERWRITE the whole file: use their functions, don't rerun them.
Text only, no pictures (many are agency photos). WeChat may ask for a human check: stop there and ask the team for the text.
