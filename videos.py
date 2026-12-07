"""TV and video interviews hosted on YouTube, played on this site (Chris, 7 Dec 2026: "the hosting can be done on youtube and not the website").

A media entry (data/media.json) plays a video when m[13] is "yt:<YouTube id>". Details for each video are in data/videos.json:
  {"<id>": {"slug": "...", "seconds": 500, "uploaded": "YYYY-MM-DD", "name": "YouTube title"}}
The cover image is video/<slug>.jpg when present, otherwise YouTube's own thumbnail.

This module gives:
  player(m, lang, base)  click-to-play YouTube player for the media list (loads nothing from YouTube until clicked)
  ld_nodes(MEDIA)        schema.org VideoObject nodes for the homepage structured data
  build()                one watch page per video at /video/<slug>/ (so search engines can index each video) and sitemap-video.xml
"""
import json, os, re

SITE = "https://chrisjpereira.com"
PERSON = SITE + "/#person"
VIDEOS = json.load(open("data/videos.json", encoding="utf-8")) if os.path.exists("data/videos.json") else {}


def esc(s):
    import html
    return html.escape(s or "", quote=True)


def yt_id(m):
    v = m[13] if len(m) > 13 else ""
    return v[3:] if isinstance(v, str) and v.startswith("yt:") else ""


def cover(vid, absolute=False):
    meta = VIDEOS.get(vid, {})
    p = "video/" + meta.get("slug", "") + ".jpg"
    if meta.get("slug") and os.path.exists(p):
        return (SITE + "/" if absolute else "/") + p
    return "https://i.ytimg.com/vi/" + vid + "/hqdefault.jpg"


def iso_dur(sec):
    sec = int(sec or 0)
    return "PT" + (str(sec // 3600) + "H" if sec >= 3600 else "") + str(sec % 3600 // 60) + "M" + str(sec % 60) + "S"


def mmss(sec):
    sec = int(sec or 0)
    return (str(sec // 3600) + ":" + str(sec % 3600 // 60).zfill(2) if sec >= 3600 else str(sec // 60)) + ":" + str(sec % 60).zfill(2)


def player(m, lang):
    vid = yt_id(m)
    meta = VIDEOS.get(vid, {})
    zh = lang == "zh"
    alt = ("彭家荣在" + m[2]) if zh else ("Chris Pereira on " + m[2])
    play = "播放视频" if zh else "Play video"
    dur = ('<span class="ytd">' + mmss(meta["seconds"]) + "</span>") if meta.get("seconds") else ""
    links = ""
    if meta.get("slug"):
        links += '<a href="/video/' + meta["slug"] + '/">' + ("视频页面 →" if zh else "Video page →") + "</a>"
    links += '<a href="https://youtu.be/' + vid + '" target="_blank" rel="noopener">' + ("在 YouTube 观看 ↗" if zh else "Watch on YouTube ↗") + "</a>"
    return ('<div class="ytf" data-yt="' + esc(vid) + '"><img src="' + esc(cover(vid)) + '" alt="' + esc(alt) + '" width="1280" height="720" loading="lazy">'
            '<button type="button" class="ytp" aria-label="' + play + '"></button>' + dur + "</div>"
            '<p class="ytl">' + links + "</p>")


# One click handler for every page with players: swaps the cover for the YouTube player (youtube-nocookie, starts playing).
JS = ('document.addEventListener("click",function(e){var f=e.target.closest(".ytf");if(!f||f.querySelector("iframe"))return;'
      'var i=document.createElement("iframe");i.src="https://www.youtube-nocookie.com/embed/"+f.dataset.yt+"?autoplay=1&rel=0&playsinline=1";'
      'i.title=f.querySelector("img").alt;i.allow="autoplay; encrypted-media; picture-in-picture; fullscreen";i.allowFullscreen=true;'
      'f.innerHTML="";f.appendChild(i);f.classList.add("on")});')

CSS = ('.ytf{position:relative;display:block;width:100%;max-width:560px;aspect-ratio:16/9;background:#000;margin:4px 0 4px;border-radius:2px;overflow:hidden;cursor:pointer}'
       '.ytf img{display:block;width:100%;height:100%;object-fit:cover;margin:0}'
       '.ytf iframe{position:absolute;inset:0;width:100%;height:100%;border:0}'
       '.ytp{position:absolute;left:50%;top:50%;width:68px;height:48px;margin:-24px 0 0 -34px;border:0;border-radius:12px;background:rgba(164,7,6,.92);cursor:pointer}'
       '.ytp::after{content:"";position:absolute;left:27px;top:14px;border-style:solid;border-width:10px 0 10px 17px;border-color:transparent transparent transparent #fff}'
       '.ytf:hover .ytp{background:#A40706}'
       '.ytd{position:absolute;right:8px;bottom:8px;background:rgba(0,0,0,.75);color:#fff;font:600 12px/1 "Jost",Arial,sans-serif;padding:4px 6px;border-radius:3px}'
       '.ytl{display:flex;flex-wrap:wrap;gap:4px 16px;margin:0 0 12px;font-family:var(--display);font-size:13px}.ytl a{text-decoration:none}')


def en_summary(m):
    for l in (m[7] or "").split("\n"):
        l = l[4:] if l.startswith("EN: ") else l
        if l.startswith("Summary:") and not re.search(r"[一-鿿]", l[8:60]):
            return l[8:].strip()
    return ""


def split_lines(m):
    """m[7] -> (summaries, quotes), each a list of (english, chinese) pairs; an "EN: " line is the English of the line before it."""
    rows = []
    for l in [x.strip() for x in (m[7] or "").split("\n") if x.strip()]:
        if l.startswith("EN: ") and rows:
            rows[-1][0] = l[4:]
        elif re.search(r"[一-鿿]", l[:60]):
            rows.append(["", l])
        else:
            rows.append([l, ""])
    summ = [(e.replace("Summary:", "", 1).strip(), z.replace("Summary:", "", 1).strip()) for e, z in rows if (z or e).startswith("Summary:")]
    quotes = [(e, z) for e, z in rows if not (z or e).startswith("Summary:")]
    return summ, quotes


def pairs_html(pairs, quote=False):
    out = ""
    for e, z in pairs:
        inner = (("<p>" + esc(e) + "</p>") if e else "") + (('<p class="zh" lang="zh-Hans">' + esc(z) + "</p>") if z else "")
        out += ("<blockquote>" + inner + "</blockquote>") if quote else inner
    return out


def video_node(m, vid, page_url=None):
    meta = VIDEOS.get(vid, {})
    desc = en_summary(m) or (m[8] if len(m) > 8 else "") or m[3]
    node = {"@type": "VideoObject", "@id": SITE + "/video/" + meta.get("slug", vid) + "/#video",
            "name": meta.get("name") or ((m[8] + " | " + m[3]) if len(m) > 8 and m[8] else m[3]),
            "description": desc, "thumbnailUrl": [cover(vid, True)],
            "uploadDate": meta.get("uploaded", m[0]), "embedUrl": "https://www.youtube.com/embed/" + vid,
            "url": "https://youtu.be/" + vid, "inLanguage": "zh" if m[5] == "中文" else "en",
            "publisher": {"@type": "Organization", "name": m[2]}, "actor": {"@id": PERSON}, "about": {"@id": PERSON}}
    if meta.get("seconds"):
        node["duration"] = iso_dur(meta["seconds"])
    if m[6]:
        node["isBasedOn"] = m[6]
    if page_url:
        node["mainEntityOfPage"] = page_url
    return node


def ld_nodes(MEDIA):
    return [video_node(m, yt_id(m)) for m in MEDIA if yt_id(m)]


def _page_shell():
    """Header, styles and footer from the quotes page template, so watch pages look like the rest of the site."""
    import build, footer
    t = build.QUOTES_PAGE
    head = t.split("<title>")[0]
    style = re.search(r"<style>.*?</style>", t, re.S).group(0).replace("__FOOTCSS__", footer.CSS)
    header = re.search(r'<header class="bar">.*?</header>', t, re.S).group(0).replace('aria-current', 'data-x')
    return head, style, header, footer.html("en")


def build():
    if not VIDEOS:
        return
    import build as B
    MEDIA = json.load(open("data/media.json", encoding="utf-8"))
    head, style, header, foot = _page_shell()
    extra = ('<style>' + CSS + '.watch{padding-top:34px;padding-bottom:48px}.watch .ytf{max-width:880px;margin:18px 0 6px}'
             '.watch .zt{font-family:"Noto Sans SC",system-ui,sans-serif;color:var(--muted);font-size:17px;margin:10px 0 0}'
             '.watch .meta{font-family:var(--display);font-size:14px;color:var(--muted);margin:6px 0 0}'
             '.watch .sum{max-width:70ch}.watch .sum p{margin:0 0 10px}.watch blockquote{margin:0 0 14px;padding-left:14px;border-left:3px solid var(--red)}.watch blockquote p{margin:0 0 4px}.watch .sum .zh{font-family:"Noto Sans SC",system-ui,sans-serif;font-size:15.5px;color:#3a3838}'
             '.watch h2{margin:26px 0 10px}.watch .src{font-family:var(--display);font-size:14px;display:flex;flex-wrap:wrap;gap:6px 18px}'
             '@media (max-width:760px){.watch{padding-top:22px}.watch .ytf{margin:14px -16px 6px;width:calc(100% + 32px);max-width:none;border-radius:0}}</style>')
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">']
    made = set()
    for m in MEDIA:
        vid = yt_id(m)
        meta = VIDEOS.get(vid)
        if not vid or not meta or not meta.get("slug"):
            continue
        slug = meta["slug"]
        url = SITE + "/video/" + slug + "/"
        node = video_node(m, vid, url)
        title = (m[8] if len(m) > 8 and m[8] else m[3])
        page_title = "Chris Pereira on " + B.OUTLET_TR.get(m[2], m[2]) if hasattr(B, "OUTLET_TR") else "Chris Pereira on " + m[2]
        desc = node["description"]
        sp, qp = split_lines(m)
        qhtml = pairs_html(qp, True)
        summ = pairs_html(sp)
        src = ""
        if m[6]:
            src += '<a href="' + esc(m[6]) + '" target="_blank" rel="noopener">Original broadcast ↗</a>'
        src += '<a href="https://youtu.be/' + vid + '" target="_blank" rel="noopener">Watch on YouTube ↗</a>'
        src += '<a href="/#' + B.media_id(m) + '">All media appearances →</a>'
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "@id": url, "url": url, "name": page_title, "mainEntity": {"@id": node["@id"]}, "about": {"@id": PERSON}},
            node, {"@type": "Person", "@id": PERSON, "name": "Chris Pereira", "alternateName": "彭家荣", "url": SITE + "/"}]}
        og = cover(vid, True)
        out = (head + "<title>" + esc(page_title) + " | Video</title>\n"
               '<meta name="description" content="' + esc(desc[:300]) + '">\n'
               '<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1">\n'
               '<meta name="theme-color" content="#A40706">\n<link rel="canonical" href="' + url + '">\n'
               '<meta property="og:type" content="video.other">\n<meta property="og:title" content="' + esc(title) + '">\n'
               '<meta property="og:description" content="' + esc(desc[:300]) + '">\n<meta property="og:image" content="' + esc(og) + '">\n'
               '<meta property="og:url" content="' + url + '">\n<meta property="og:video" content="https://www.youtube.com/embed/' + vid + '">\n'
               '<link rel="icon" href="/favicon.ico" sizes="any">\n<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n'
               '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
               '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500;600;700&family=Playfair+Display:wght@600;700&family=Tinos:ital,wght@0,400;0,700;1,400&display=swap">\n'
               + style + "\n" + extra + "\n"
               '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + "</script>\n</head>\n<body>\n"
               + header + '\n<main class="wrap watch">\n<span class="label">Video · ' + esc(B.d_en(m[0])) + "</span>\n"
               "<h1>" + esc(title) + "</h1>\n"
               + ('<p class="zt" lang="zh-Hans">' + esc(m[3]) + "</p>\n" if m[3] != title else "")
               + '<p class="meta">' + esc(B.OUTLET_TR.get(m[2], "") or m[2]) + (" · " + esc(m[2]) if B.OUTLET_TR.get(m[2]) else "")
               + (" · " + mmss(meta.get("seconds")) if meta.get("seconds") else "") + "</p>\n"
               + player(m, "en").split('<p class="ytl">')[0] + "\n"
               + '<div class="sum">' + summ + "</div>\n"
               + (("<h2>What Chris said</h2>\n<div class=\"sum\">" + qhtml + "</div>\n") if qhtml else "")
               + '<p class="src">' + src + "</p>\n</main>\n" + foot + "\n<script>" + JS + "</script>\n"
               '<script defer src="/a.js"></script>\n</body>\n</html>\n')
        os.makedirs("video/" + slug, exist_ok=True)
        open("video/" + slug + "/index.html", "w", encoding="utf-8").write(out)
        made.add(slug)
        sm.append("  <url><loc>" + url + "</loc><lastmod>" + meta.get("uploaded", "") + "</lastmod>"
                  "<video:video><video:thumbnail_loc>" + esc(og) + "</video:thumbnail_loc>"
                  "<video:title>" + esc(title[:100]) + "</video:title><video:description>" + esc(desc[:2000]) + "</video:description>"
                  "<video:player_loc>https://www.youtube.com/embed/" + vid + "</video:player_loc>"
                  + ("<video:duration>" + str(int(meta["seconds"])) + "</video:duration>" if meta.get("seconds") else "")
                  + "<video:publication_date>" + meta.get("uploaded", "") + "</video:publication_date>"
                  "<video:family_friendly>yes</video:family_friendly><video:live>no</video:live></video:video></url>")
    sm.append("</urlset>")
    open("sitemap-video.xml", "w", encoding="utf-8").write("\n".join(sm) + "\n")
    print("video pages:", len(made))
