#!/usr/bin/env python3
"""Pre-render the Writing and Commentary lists into index.html and zh/index.html.

data/writing.json and data/media.json are the single source of truth (one entry per line).
Run this after editing either file:  python3 build.py
It rewrites the <ul id="writing-list"> and <ul id="media-list"> contents on both
pages so every entry, summary and quote is in the static HTML (readable by search
engines and AI crawlers without running JavaScript), and regenerates the
coverage structured data (<script id="ld-coverage">) on the English page.
"""
import articles  # full text of his own pieces, one page each (articles.py)
import footer
import videos  # YouTube-hosted videos: player, watch pages, VideoObject data (videos.py)
import html, json, re, sys

SITE = "https://chrisjpereira.com"
PERSON = SITE + "/#person"
WLIMIT, MLIMIT = 8, 12
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def esc(s):
    return html.escape(s or "", quote=True)


def grab(src, name):
    i = src.index("var " + name + "=[")
    i = src.index("[", i)
    j = src.index("\n];", i)
    return json.loads(src[i:j + 2])


def has_zh(s):
    return bool(re.search(r"[一-鿿]", s or ""))


def d_en(d):
    p = d.split("-")
    return (str(int(p[2])) + " " if len(p) > 2 else "") + MON[int(p[1]) - 1] + " " + p[0]


def d_zh(d):
    p = d.split("-")
    return p[0] + "年" + str(int(p[1])) + "月" + (str(int(p[2])) + "日" if len(p) > 2 else "")


def kind(url, typ):
    if re.search(r"podcast|radio", typ or "", re.I) or re.search(r"podcast|spotify|apple\.com/podcast|bbc\.co\.uk/(programmes|sounds)/", url or "", re.I):
        return "p"
    if re.match(r"^(tv|video)$", typ or "", re.I) or re.search(
            r"youtube\.com|youtu\.be|bilibili\.com|weibo\.com|dailymotion\.com|channels\.weixin", url or "", re.I):
        return "v"
    return "a"


LBL = {
    "en": {"a": "Read the full article ↗", "v": "Watch the full video ↗", "p": "Listen to the full episode ↗"},
    "zh": {"a": "阅读全文 ↗", "v": "观看完整视频 ↗", "p": "收听完整节目 ↗"},
}
UI = {
    "en": {"sum": "Short summary", "wmore": "Show more", "more": "Show all {n}",
           "wx": 'WeChat does not allow its articles to be linked from outside the app. For the full article, please <a href="#contact">contact me</a>.'},
    "zh": {"sum": "摘要", "wmore": "查看更多", "more": "查看全部 {n} 条",
           "wx": '微信公众号文章无法在站外提供链接。如需阅读全文，请<a href="#contact">与我联系</a>。'},
}


def is_quote_line(x):
    x = x.strip()
    return x[:1] in ('"', "“") or x.startswith("Paraphrased:") or x.startswith("转述：")


def attribution(m, lang):
    outlet, typ, date = m[2], (m[4] or "").lower(), m[0]
    if lang == "zh":
        return "彭家荣（Chris Pereira）· " + outlet + " · " + d_zh(date)
    verb = {"interview": "interviewed by", "tv": "speaking on", "video": "speaking on", "podcast": "speaking on",
            "speaking": "speaking at", "column": "writing in", "reprint": "writing in",
            "feature": "featured in"}.get(typ, "quoted in")
    return "Chris Pereira (彭家荣), " + verb + " " + outlet + ", " + d_en(date)


def sum_p(t):
    out = []
    for x in [l for l in t.split("\n") if l.strip()]:
        if x.startswith("EN: "):
            out.append('<p class="en">' + esc(x[4:]) + "</p>")
        else:
            if has_zh(x):  # Chinese paragraphs carry Chinese labels (visitor review, 23 Dec 2026)
                x = re.sub(r"^Paraphrased: ", "转述：", re.sub(r"^Summary: ", "摘要：", x))
            out.append("<p" + (' class="zh"' if has_zh(x) else "") + ">" + esc(x) + "</p>")
    return "".join(out)


def eid(prefix, key):
    import hashlib
    return prefix + "-" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def media_id(m):
    return eid("m", m[6] or (m[2] + m[3]))


def writing_id(w):
    return eid("w", w[4] or (w[1] + w[2]))


POST_UI = {"en": ("My take", "Read more", "Hide"), "zh": ("我的观点", "阅读全文", "收起")}


def md_p(t):
    """Own posts: one paragraph per line, [text](url) becomes a link, **text** is bold, lines starting "> " become a quote block."""
    def mostly_zh(x):
        c = len(re.findall(r"[\u4e00-\u9fff]", x)); l = len(re.findall(r"[A-Za-z]", x))
        return c > 0 and c * 2 >= l
    def para(x):
        h = esc(x)
        h = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda mo: '<a class="inl" href="' + mo.group(2) + '" target="_blank" rel="noopener">' + mo.group(1) + "</a>", h)
        h = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", h)
        return "<p" + (' class="zh"' if mostly_zh(x) else "") + ">" + h + "</p>"
    out, q = [], []
    for x in [l for l in t.split("\n") if l.strip()] + [""]:
        if x.startswith("> "):
            q.append(para(x[2:])); continue
        if q:
            out.append("<blockquote>" + "".join(q) + "</blockquote>"); q = []
        if x:
            out.append(para(x))
    return "".join(out)


def post_li(m, i, lang):
    """Chris's own commentary posted directly on the site (type "post"): m[7] English text, m[13] Chinese text, m[8] Chinese title."""
    lbl, b_off, b_on = POST_UI[lang]
    title = m[8] if (lang == "zh" and len(m) > 8 and m[8]) else m[3]
    body = m[13] if (lang == "zh" and len(m) > 13 and m[13]) else m[7]
    b = '<button type="button" class="sumbtn" aria-expanded="false" data-off="' + b_off + '" data-on="' + b_on + '">' + b_off + "</button>"
    paras = md_p(body)
    if len(w) > 12 and w[12]:  # optional photo, shown after the first paragraph
        cap = (w[15] if zh and len(w) > 15 and w[15] else (w[14] if len(w) > 14 else ""))
        img = ('<figure><img src="/' + esc(w[12]) + '" alt="' + esc(w[13] if len(w) > 13 else "") + '" loading="lazy" width="1200" height="900">'
               + ('<figcaption>' + esc(cap) + '</figcaption>' if cap else "") + "</figure>")
        k = paras.find("</p>") + 4
        paras = paras[:k] + img + paras[k:]
    sm = '<div class="sum post" hidden>' + paras + '<p class="attr">' + esc(("Chris Pereira (彭家荣), " + d_en(m[0])) if lang == "en" else ("彭家荣 · " + d_zh(m[0]))) + "</p></div>"
    date = d_en(m[0]) if lang == "en" else d_zh(m[0])
    cls = ' class="x"' if i >= MLIMIT else ""
    return ("<li" + cls + ' id="' + media_id(m) + '"><time datetime="' + m[0] + '">' + date + '</time><span class="outlet" title="' + lbl + '">'
            + lbl + '</span><span class="what' + (" zh" if lang == "zh" else "") + '">' + esc(title) + "</span>" + b + sm + "</li>")


OUTLET_TR = json.load(open("data/outlet_en.json", encoding="utf-8"))


def outlet_span(name):
    """Outlet cell: a Chinese outlet name gets its English name on a second line (Chris, 7 Dec 2026)."""
    en = OUTLET_TR.get(name, "")
    return ('<span class="outlet" title="' + esc(name) + (' / ' + esc(en) if en else '') + '">' + esc(name)
            + (('<span class="oen">' + esc(en) + '</span>') if en else '') + '</span>')


def media_li(m, i, lang):
    if (m[4] or "") == "post":
        return post_li(m, i, lang)
    zh = " zh" if m[5] == "中文" else ""
    d = ('<a class="what' + zh + '" href="' + esc(m[6]) + '" target="_blank" rel="noopener">' + esc(m[3]) + "</a>") if m[6] \
        else '<span class="what' + zh + '">' + esc(m[3]) + "</span>"
    if len(m) > 8 and m[8]:
        d = '<span class="tcell">' + d + '<span class="en">' + esc(m[8]) + "</span></span>"
    q = m[7] if len(m) > 7 else ""
    b = ('<button type="button" class="sumbtn" aria-expanded="false">' + UI[lang]["sum"] + "</button>") if q else "<span></span>"
    sm = ""
    if q:
        links = ""
        if m[6] and not (len(m) > 13 and m[13] and m[6].lstrip("/") == m[13].lstrip("/")):
            links += '<a href="' + esc(m[6]) + '" target="_blank" rel="noopener">' + LBL[lang][kind(m[6], "" if (len(m) > 9 and m[9]) else m[4])] + "</a>"
        if len(m) > 9 and m[9] and m[9] != m[6]:
            links += '<a href="' + esc(m[9]) + '" target="_blank" rel="noopener">' + LBL[lang][kind(m[9], "video")] + "</a>"
        for rp in (m[11] if len(m) > 11 and m[11] else []):
            links += '<a href="' + esc(rp[1]) + '" target="_blank" rel="noopener">' + (("Also in " + esc(rp[0])) if lang == "en" else ("转载：" + esc(rp[0]))) + "</a>"
        attr = ('<p class="attr">' + esc(attribution(m, lang)) + "</p>") if any(is_quote_line(l) for l in q.split("\n")) else ""
        pic = ""
        if len(m) > 10 and m[10]:
            pic = '<img class="mthumb" src="' + ("" if lang == "en" else "../") + esc(m[10]) + '" alt="' + esc(("Chris Pereira interviewed by " + ({"第一财经": "Yicai"}.get(m[2], m[2]))) if lang == "en" else ("彭家荣接受" + m[2] + "采访")) + '" width="900" height="704" loading="lazy">'
        if len(m) > 12 and m[12]:
            alt = ("Chris Pereira on " + m[2]) if lang == "en" else ("彭家荣在" + m[2])
            pic = '<div class="mpics">' + "".join('<img src="' + ("" if lang == "en" else "../") + esc(p) + '" alt="' + esc(alt) + '" width="1000" height="562" loading="lazy">' for p in m[12]) + "</div>"
        aud = ""
        if videos.yt_id(m):
            pic = ""  # the video cover replaces the still photo
            aud = videos.player(m, lang)
        elif len(m) > 13 and m[13]:
            src = "/" + m[13].lstrip("/")
            if src.endswith(".mp4"):
                poster = src[:-4] + ".jpg"
                aud = ('<video class="mvid" controls preload="none" playsinline poster="' + esc(poster) + '" src="' + esc(src) + '"></video>'
                       + '<a href="' + esc(src) + '" download>' + ("Download the video ↓" if lang == "en" else "下载视频 ↓") + "</a>")
            else:
                aud = ('<audio class="maud" controls preload="none" src="' + esc(src) + '"></audio>'
                       + '<a href="' + esc(src) + '" download>' + ("Download the audio ↓" if lang == "en" else "下载音频 ↓") + "</a>")
        sm = '<div class="sum" hidden>' + pic + aud + sum_p(q) + attr + links + "</div>"
    date = d_en(m[0]) if lang == "en" else d_zh(m[0])
    cls = ' class="x"' if i >= MLIMIT else ""
    return ("<li" + cls + ' id="' + media_id(m) + '"><time datetime="' + m[0] + '">' + date + '</time>' + outlet_span(m[2])
            + d + b + sm + "</li>")


def src_label(s, lang):
    if lang == "zh":
        return {"WeChat": "公众号", "LinkedIn": "领英", "Qizan": "奇赞"}.get(s, s)
    return s


def writing_post_li(w, i, lang):
    """Chris's own piece posted directly on the site: w[7]=="post", w[8] English text, w[9] Chinese text, w[10] Chinese title, w[11] Chinese dek."""
    lbl, b_off, b_on = POST_UI[lang]
    zh = lang == "zh"
    title = w[10] if zh and w[10] else w[2]
    dek = w[11] if zh and len(w) > 11 and w[11] else w[3]
    body = w[9] if zh and w[9] else w[8]
    b = '<button type="button" class="sumbtn" aria-expanded="false" data-off="' + b_off + '" data-on="' + b_on + '">' + b_off + "</button>"
    paras = md_p(body)
    if len(w) > 12 and w[12]:  # optional photo, shown after the first paragraph
        cap = (w[15] if zh and len(w) > 15 and w[15] else (w[14] if len(w) > 14 else ""))
        img = ('<figure><img src="/' + esc(w[12]) + '" alt="' + esc(w[13] if len(w) > 13 else "") + '" loading="lazy" width="1200" height="900">'
               + ('<figcaption>' + esc(cap) + '</figcaption>' if cap else "") + "</figure>")
        k = paras.find("</p>") + 4
        paras = paras[:k] + img + paras[k:]
    sm = '<div class="sum post" hidden>' + paras + '<p class="attr">' + esc(("Chris Pereira (彭家荣), " + d_en(w[0])) if not zh else ("彭家荣 · " + d_zh(w[0]))) + "</p></div>"
    date = d_zh(w[0]) if zh else d_en(w[0])
    cls = ' class="x"' if i >= WLIMIT else ""
    return ("<li" + cls + ' id="' + writing_id(w) + '"><time datetime="' + w[0] + '">' + date + '</time><a class="what in' + (" zh" if zh else "") + '" href="' + articles.path_for(w, writing_id(w), lang) + '">' + esc(title) + '</a><span class="dek">' + esc(dek) + "</span>" + b + sm + "</li>")


def writing_li(w, i, lang):
    if len(w) > 7 and w[7] == "post":
        return writing_post_li(w, i, lang)
    zh = " zh" if has_zh(w[2]) else ""
    full = articles.path_for(w, writing_id(w), lang)  # full text on this site (articles.py; Chris, 30 Dec 2026)
    t = ('<a class="what in' + zh + '" href="' + full + '">' + esc(w[2]) + "</a>") if full \
        else ('<a class="what' + zh + '" href="' + esc(w[4]) + '" target="_blank" rel="noopener">' + esc(w[2]) + "</a>") if w[4] \
        else '<span class="what' + zh + '">' + esc(w[2]) + "</span>"
    if len(w) > 6 and w[6]:
        t = '<span class="tcell">' + t + '<span class="en">' + esc(w[6]) + "</span></span>"
    b = ('<button type="button" class="sumbtn" aria-expanded="false">' + UI[lang]["sum"] + "</button>") if w[5] else "<span></span>"
    sm = ""
    if w[5]:
        tail = ('<a href="' + esc(w[4]) + '" target="_blank" rel="noopener">' + LBL[lang]["a"] + "</a>") if w[4] \
            else ('<p class="wxnote">' + UI[lang]["wx"] + "</p>" if w[1] == "WeChat" else "")
        if len(w) > 7 and str(w[7]).startswith("http"):  # same piece also on Substack: w[7] = Substack URL
            tail = (('<a href="' + esc(w[4]) + '" target="_blank" rel="noopener">' + ("Read on LinkedIn ↗" if lang == "en" else "在领英阅读 ↗") + "</a>") if w[4] else "") \
                + '<a href="' + esc(w[7]) + '" target="_blank" rel="noopener">' + ("Read on Substack ↗" if lang == "en" else "在 Substack 阅读 ↗") + "</a>"
        if full:
            tail = '<a href="' + full + '">' + ("Read the full article →" if lang == "en" else "阅读全文 →") + "</a>" \
                + "".join('<a class="also" href="' + esc(u) + '" target="_blank" rel="noopener">' + articles.also(n, k, lang) + " ↗</a>"
                          for k, (u, n) in enumerate(articles.elsewhere(w)))
        sm = '<div class="sum" hidden><p>' + esc(w[5]) + "</p>" + tail + "</div>"
    date = d_en(w[0]) if lang == "en" else d_zh(w[0])
    cls = ' class="x"' if i >= WLIMIT else ""
    return ("<li" + cls + ' id="' + writing_id(w) + '"><time datetime="' + w[0] + '">' + date + "</time>" + t + '<span class="dek">' + esc(w[3]) + "</span>" + b + sm + "</li>")


def put_list(page, ul_id, items_html):
    pat = re.compile(r'(<ul class="[^"]*" id="' + ul_id + r'">)(.*?)(</ul>)', re.S)
    assert len(pat.findall(page)) == 1, ul_id
    return pat.sub(lambda mo: mo.group(1) + "\n" + "\n".join(items_html) + "\n      " + mo.group(3), page)


def latest_html(WRITING, MEDIA, lang):
    """"Latest" strip under the hero: the 3 newest pieces he wrote and the 3 newest media pieces (Chris, 30 Dec 2026: easy to see new updates)."""
    zh = lang == "zh"
    dt = lambda d: '<time datetime="' + d + '">' + (d_zh(d) if zh else d_en(d)) + "</time>"
    def row(href, d, src, title, out):
        return ('<li><a href="' + esc(href) + '"' + (' target="_blank" rel="noopener"' if out else "") + '><span class="lm">' + dt(d) + ("<b>" + esc(src) + "</b>" if src else "") + "</span>"
                + '<span class="lt' + (" zh" if has_zh(title) else "") + '" title="' + esc(title) + '">' + esc(title) + "</span></a></li>")
    wr, md = "", ""
    # the Chinese page shows pieces in Chinese; the English page shows everything, with the translated title for Chinese pieces
    own = [w for w in WRITING if has_zh(w[2]) or (articles.is_post(w) and w[9])] if zh else WRITING
    mine = [m for m in MEDIA if m[5] == "中文"] if zh else MEDIA
    for w in own[:3]:
        p = articles.path_for(w, writing_id(w), lang)
        title = (w[6] if len(w) > 6 and w[6] and not zh and has_zh(w[2]) else (w[10] if zh and articles.is_post(w) and w[10] else w[2]))
        wr += row(p or w[4] or "#writing", w[0], "In Chinese" if not zh and has_zh(w[2]) else "", title, bool(w[4] and not p))
    for m in mine[:3]:
        title = m[8] if (not zh and len(m) > 8 and m[8] and has_zh(m[3])) else m[3]
        md += row("#" + media_id(m), m[0], (OUTLET_TR.get(m[2]) or m[2]) if not zh else m[2], title, False)
    h = ("我的新文章", "媒体报道更新") if zh else ("Latest writing", "Latest in the media")
    return ('<!--latest--><section class="latest" aria-label="' + ("最新内容" if zh else "Latest") + '"><div class="wrap"><div><h2>' + h[0] + "</h2><ul>" + wr + "</ul></div><div><h2>" + h[1] + "</h2><ul>" + md + "</ul></div></div></section><!--/latest-->")


LATEST_CSS = ("@media(min-width:601px){.media.wlist li{grid-template-columns:96px minmax(0,1.5fr) minmax(0,1.1fr) 118px}html[lang^=zh] .media.wlist li{grid-template-columns:116px minmax(0,1.5fr) minmax(0,1.1fr) 118px}}"
              ".latest{padding-block:26px 28px;background:var(--paper)}.latest .wrap{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto auto auto auto;column-gap:44px}.latest .wrap>div{display:grid;grid-row:span 4;grid-template-rows:subgrid}.latest ul{display:contents!important}"
              ".latest h2{font:600 13px var(--display);letter-spacing:.02em;color:var(--red);margin:0 0 4px;padding-bottom:8px;border-bottom:1px solid var(--ink)}"
              ".latest ul{list-style:none;margin:0;padding:0}.latest li{border-bottom:1px solid var(--hair)}.latest li a{display:block;padding:10px 0 11px;color:var(--ink);text-decoration:none}"
              ".latest li a:hover .lt{color:var(--red);text-decoration:underline;text-underline-offset:3px}"
              ".lm{display:flex;gap:10px;font:500 13px var(--display);color:var(--muted)}.lm b{font-weight:600;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.lm time{white-space:nowrap}"
              ".lt{display:block;margin-top:2px;font:600 17px/1.35 var(--display)}.media a.what.in::after{content:none}.sum a.also{font-weight:500;margin-left:16px}"
              # even spacing (Chris, 30 Dec 2026): one-line titles so every row is the same height; sections, facts and lists tightened and lined up
              "@media (max-width:900px){main .seen .wrap{padding-inline:20px}main .facts .f:first-child,main .facts .f:nth-child(3){padding-left:0}}"
              "@media (min-width:701px){.lt{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.latest .wrap>div,.latest li,.latest li a{min-width:0}.latest .wrap>div{grid-template-columns:minmax(0,1fr)}.latest{padding-block:22px 24px}}"
              "@media (min-width:901px){#media,#writing,#speaking,#about{padding-block:40px}.facts .f{padding-block:20px}.facts .f:first-child{padding-left:0}"
              "main .seen .wrap{width:calc(100% - 40px);max-width:1080px;padding-inline:0}"
              ".media.wlist li{grid-template-columns:96px minmax(0,1.5fr) minmax(0,1.1fr) 118px}html[lang^=zh] .media.wlist li{grid-template-columns:116px minmax(0,1.5fr) minmax(0,1.1fr) 118px}"
              ".wlist .tcell{min-width:0}.wlist .tcell .en{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.finder .fbiz{margin-top:-4px}.finder .wrap{gap:16px;padding-block:24px 22px}"
              ".talks{margin-bottom:28px}.topics,.tkl{margin-bottom:14px}.logowall.two{margin-top:28px}.logowall.two>div+div{margin-top:18px}.training{margin-top:20px}"
              ".ab-h{margin-top:26px;padding-top:22px}.press{margin-top:26px;padding-top:22px}.press .ab-h{margin-top:8px;padding-top:0}}"
              "@media (max-width:700px){.latest{padding-block:18px 20px}.latest .wrap{grid-template-columns:1fr;grid-template-rows:none}.latest .wrap>div+div{margin-top:18px}.sum a.also{display:block;width:fit-content;margin:8px 0 0}}")


def put_latest(page, WRITING, MEDIA, lang):
    page = re.sub(r"<!--latest-->.*?<!--/latest-->\n?", "", page, flags=re.S)
    page = re.sub(r"<style>/\*latest\*/.*?</style>\n?", "", page, flags=re.S)
    page = page.replace("</head>", "<style>/*latest*/" + LATEST_CSS + "</style>\n</head>", 1)
    assert page.count('<div class="facts">') == 1
    return page.replace('<div class="facts">', latest_html(WRITING, MEDIA, lang) + '\n<div class="facts">', 1)


def put_btn(page, btn_id, text, hide):
    pat = re.compile(r'<button class="btn" type="button" id="' + btn_id + r'"[^>]*>[^<]*</button>')
    assert len(pat.findall(page)) == 1, btn_id
    return pat.sub('<button class="btn" type="button" id="' + btn_id + '"' + (" hidden" if hide else "") + ">" + text + "</button>", page)


def coverage_ld(MEDIA, WRITING):
    graph, subj = [], []
    for m in MEDIA:
        url = m[6]
        if not url:
            continue
        k = kind(url, m[4])
        node = {"@type": "CreativeWork", "@id": url, "url": url, "name": m[3],
                "genre": {"v": "Video", "p": "Podcast"}.get(k, "News coverage"),
                "datePublished": m[0], "inLanguage": "zh" if m[5] == "中文" else ("en" if m[5] == "EN" else m[5].lower()),
                "publisher": {"@type": "Organization", "name": m[2]}, "mentions": {"@id": PERSON}}
        if len(m) > 8 and m[8]:
            node["alternativeHeadline"] = m[8]
        graph.append(node)
        subj.append({"@id": url})
        for line in (m[7] or "").split("\n"):
            s = line.strip()
            if s[:1] in ('"', "“"):
                graph.append({"@type": "Quotation", "text": s.strip('"“”'), "creator": {"@id": PERSON}, "isPartOf": {"@id": url}})
    for w in WRITING:
        if not w[4]:
            continue
        full = articles.path_for(w, writing_id(w))
        home = SITE + full if full else w[4]
        node = {"@type": "Article" if full else "CreativeWork", "@id": home + ("#article" if full else ""), "url": home, "name": w[2], "genre": "Article",
                "datePublished": w[0], "author": {"@id": PERSON}, "inLanguage": "zh" if has_zh(w[2]) else "en"}
        if w[5]:
            node["abstract"] = w[5]
        graph.append(node)
    graph.extend(videos.ld_nodes(MEDIA))
    graph.insert(0, {"@id": PERSON, "subjectOf": subj})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))


TOGGLE_JS = {
    "en": ('function sumToggle(e){var t=e.target.closest(".sumbtn");if(!t)return;var sm=t.parentNode.querySelector(".sum"),open=sm.hidden;'
           'sm.hidden=!open;t.setAttribute("aria-expanded",open?"true":"false");t.textContent=open?(t.dataset.on||"Hide summary"):(t.dataset.off||"Short summary")}',
           "Show less"),
    "zh": ('function sumToggle(e){var t=e.target.closest(".sumbtn");if(!t)return;var sm=t.parentNode.querySelector(".sum"),open=sm.hidden;'
           'sm.hidden=!open;t.setAttribute("aria-expanded",open?"true":"false");t.textContent=open?(t.dataset.on||"收起摘要"):(t.dataset.off||"摘要")}',
           "收起"),
}


OUTLET_MAP = {"Financial Times": ["Financial Times"], "金融时报": ["Financial Times"],
    "Wall Street Journal": ["Wall Street Journal"], "华尔街日报": ["Wall Street Journal"],
    "BBC": ["BBC", "BBC Global News"], "CBC": ["CBC News"], "Bloomberg": ["Bloomberg"], "彭博社": ["Bloomberg"],
    "Reuters": ["Reuters"], "路透社": ["Reuters"], "CNBC": ["CNBC"], "Nikkei Asia": ["Nikkei Asia"], "日经亚洲": ["Nikkei Asia"],
    "SCMP": ["SCMP"], "南华早报": ["SCMP"], "CCTV": ["CCTV 央视网", "CCTV-13《新闻直播间》", "CCTV-13《朝闻天下》"], "央视": ["CCTV 央视网", "CCTV-13《新闻直播间》", "CCTV-13《朝闻天下》"],
    "CGTN": ["CGTN", "CGTN Europe", "CGTN, The Heat", "CGTN Global Business"], "Phoenix TV": ["凤凰卫视"], "凤凰卫视": ["凤凰卫视"],
    "Xinhua": ["新华社", "Xinhua", "新华网", "新华国际"], "新华社": ["新华社", "Xinhua", "新华网", "新华国际"]}


def link_highlights(page, MEDIA, lang):
    def latest(names):
        for m in MEDIA:
            if m[2] in names:
                return "#" + media_id(m)
        return "#media"
    def outlets(mo):
        names = re.findall(r"<(?:span|a)[^>]*>([^<]+)</(?:span|a)>", mo.group(1))
        return '<div class="outlets">' + "".join('<a href="' + latest(OUTLET_MAP.get(n, [n])) + '">' + esc(n) + "</a>" for n in names) + "</div>"
    page = re.sub(r'<div class="outlets">(.*?)</div>', outlets, page, count=1, flags=re.S)
    forbes = next((m for m in MEDIA if "1787878427776611768" in (m[6] or "")), None)
    work = "https://www.impact5r.com/work/" if lang == "en" else "https://www.impact5r.com/zh/work/"
    targets = ['href="#about"', 'href="' + ("#" + media_id(forbes) if forbes else "#about") + '"', 'href="#books"', 'href="' + work + '" target="_blank" rel="noopener"']
    blocks = re.findall(r'<(?:div|a) class="f"[^>]*>.*?</(?:div|a)>(?=\s*(?:<(?:div|a) class="f"|</div>))', page, flags=re.S)
    for b, t in zip(blocks[:4], targets):
        inner = re.sub(r'^<(?:div|a) class="f"[^>]*>|</(?:div|a)>$', "", b)
        page = page.replace(b, '<a class="f" ' + t + ">" + inner + "</a>", 1)
    page = page.replace('<div class="books">', '<div class="books" id="books">', 1)
    return page


def lists_js(lang, wmore, more):
    fn, less = TOGGLE_JS[lang]
    return ("<script>/* lists are pre-rendered by build.py */\n(function(){" + fn +
            'function wire(ul,btn,sec,label){ul=document.getElementById(ul);btn=document.getElementById(btn);ul.addEventListener("click",sumToggle);'
            'if(!btn)return;btn.addEventListener("click",function(){var on=ul.classList.toggle("all");btn.textContent=on?"' + less + '":label;'
            'if(!on)document.getElementById(sec).scrollIntoView({behavior:"smooth"})})}'
            'wire("writing-list","wmore","writing",' + json.dumps(wmore, ensure_ascii=False) + ');'
            'wire("media-list","more","media",' + json.dumps(more, ensure_ascii=False) + ");"
            'function deep(){var h=location.hash.slice(1);if(!/^[mw]-[0-9a-f]{8}$/.test(h))return;var li=document.getElementById(h);if(!li)return;'
            'var ul=li.parentNode;if(li.classList.contains("x")&&!ul.classList.contains("all")){ul.classList.add("all");var b=document.getElementById(ul.id==="media-list"?"more":"wmore");if(b)b.textContent="' + less + '"}'
            'var sb=li.querySelector(".sumbtn"),sm=li.querySelector(".sum");if(sb&&sm&&sm.hidden)sb.click();'
            'li.classList.add("hit");setTimeout(function(){li.scrollIntoView({block:"center"})},60);setTimeout(function(){li.classList.remove("hit")},2600)}'
            'deep();window.addEventListener("hashchange",deep);'
            "})();" + videos.JS + "\n</script>")


CITY_EN = {"上海": "Shanghai", "深圳": "Shenzhen", "北京": "Beijing", "广州": "Guangzhou", "杭州": "Hangzhou", "苏州": "Suzhou", "香港": "Hong Kong", "新加坡": "Singapore", "成都": "Chengdu", "郑州": "Zhengzhou", "三亚": "Sanya", "迪拜": "Dubai", "里斯本": "Lisbon", "柏林": "Berlin", "伦敦": "London", "纽约": "New York", "拉斯维加斯": "Las Vegas", "线上": "Online"}


def talk_li(t, lang):
    zh = lang == "zh"
    title = (t["title_zh"] if zh else t["title_en"]) or t["title_en"] or t["title_zh"]
    summ = (t["summary_zh"] if zh else t["summary_en"]) or ""
    q = (t["quote_zh"] if zh else t["quote_en"]) or ""
    city = t.get("city") or ""
    if not zh:
        city = CITY_EN.get(city) or re.sub(r"[一-鿿]+", " ", city).strip()
    meta = " · ".join(x for x in ((d_zh(t["date"]) if zh else d_en(t["date"])) if t.get("date") else "", city) if x)
    img = ('<img src="' + ("../" if zh else "") + "img/talks/" + esc(t["img"]) + '" alt="' + esc(t.get("caption") or title) + '" loading="lazy">') if t.get("img") else ""
    return ("        <li>" + img + '<span class="tmeta">' + esc(meta) + "</span><h3>" + esc(title) + "</h3>"
            + ("<p>" + esc(summ) + "</p>" if summ else "") + ("<blockquote>" + esc(q) + "</blockquote>" if q else "") + "</li>")


def put_talks(page, TALKS, lang):
    items = [talk_li(t, lang) for t in TALKS[:3]]
    pat = re.compile(r'(<ul class="tlist" id="talks-list">)(.*?)(</ul>)', re.S)
    assert len(pat.findall(page)) == 1, "talks-list"
    page = pat.sub(lambda mo: mo.group(1) + "\n" + "\n".join(items) + "\n      " + mo.group(3), page)
    return re.sub(r'<div class="talks" id="talks"( hidden)?>', '<div class="talks" id="talks"' + ("" if items else " hidden") + ">", page)


def main():
    en = open("index.html", encoding="utf-8").read()
    zh = open("zh/index.html", encoding="utf-8").read()
    WRITING = json.load(open("data/writing.json", encoding="utf-8"))
    MEDIA = json.load(open("data/media.json", encoding="utf-8"))
    try:
        TALKS = json.load(open("data/talks.json", encoding="utf-8"))
    except FileNotFoundError:
        TALKS = []
    for page_name, lang in (("en", "en"), ("zh", "zh")):
        page = en if lang == "en" else zh
        page = put_list(page, "writing-list", [writing_li(w, i, lang) for i, w in enumerate(WRITING)])
        page = put_list(page, "media-list", [media_li(m, i, lang) for i, m in enumerate(MEDIA)])
        page = put_talks(page, TALKS, lang)
        page = put_latest(page, WRITING, MEDIA, lang)
        wmore, more = UI[lang]["wmore"], UI[lang]["more"].format(n=len(MEDIA))
        page = put_btn(page, "wmore", wmore, len(WRITING) <= WLIMIT)
        page = put_btn(page, "more", more, len(MEDIA) <= MLIMIT)
        page = link_highlights(page, MEDIA, lang)
        page = re.sub(r"<script>/\* lists are pre-rendered by build\.py \*/.*?</script>", lambda _: lists_js(lang, wmore, more), page, flags=re.S)
        if lang == "en":
            ld = '<script type="application/ld+json" id="ld-coverage">' + coverage_ld(MEDIA, WRITING) + "</script>"
            page = re.sub(r'<script type="application/ld\+json" id="ld-coverage">.*?</script>', lambda _: ld, page, flags=re.S)
            en = page
        else:
            zh = page
    open("index.html", "w", encoding="utf-8").write(en)
    open("zh/index.html", "w", encoding="utf-8").write(zh)
    print("built: writing", len(WRITING), "media", len(MEDIA))


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- quotes page
OUTLET_EN = {"河北特色产业国际贸易合作大会": "the Hebei Belt and Road International Trade Cooperation Conference", "美讯彭家荣": "WeChat 美讯彭家荣", "新浪财经": "Sina Finance 新浪财经", "福布斯中国": "Forbes China 福布斯中国", "36氪（授权转载）": "36Kr 36氪",
             "新华网": "Xinhua 新华网", "亿邦动力": "Ebrun 亿邦动力", "国际在线": "CRI Online 国际在线",
             "观察者网": "Guancha 观察者网", "深圳特区报": "Shenzhen Special Zone Daily 深圳特区报",
             "姐夫李": "姐夫李 (WeChat)", "深圳卫视": "Shenzhen TV 深圳卫视", "搜狐": "Sohu 搜狐", "虎嗅": "Huxiu 虎嗅"}


def quote_attr(q):
    if q.get("where"):  # anonymised sessions (closed-door trainings): "speaking at a training in Singapore for Chinese executives"
        return "Chris Pereira, speaking at " + q["where"] + ", " + d_en(q["date"])
    outlet = OUTLET_EN.get(q["outlet"], q["outlet"])
    t = (q.get("type") or "").lower()
    verb = {"interview": "interviewed by", "tv": "speaking on", "video": "speaking on", "podcast": "speaking on",
            "speaking": "speaking at", "column": "writing in", "reprint": "writing in", "feature": "featured in"}.get(t, "quoted in")
    return "Chris Pereira, " + verb + " " + outlet + ", " + d_en(q["date"])


QUOTES_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: https:; media-src 'self' https:; frame-src https://www.youtube.com https://www.youtube-nocookie.com https://player.bilibili.com; connect-src 'self' https://stats.chrisjpereira.com; object-src 'none'; base-uri 'self'; form-action 'self' mailto:; upgrade-insecure-requests">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>Chris Pereira on China, Trust and Global Brands | Quotes</title>
<meta name="description" content="Selected quotes from Chris Pereira (彭家荣), founder and CEO of iMpact and author of Trust 《信任》, on trust, Chinese brands going global, localization, Shenzhen, Europe and China, and tariffs. Each quote links to its original source.">
<meta name="robots" content="__ROBOTS__">
<meta name="theme-color" content="#A40706">
<link rel="canonical" href="https://chrisjpereira.com/quotes/">
<meta property="og:type" content="website">
<meta property="og:title" content="Chris Pereira on China, trust and global brands">
<meta property="og:description" content="Selected quotes from Chris Pereira (彭家荣), with links to the original sources.">
<meta property="og:image" content="https://chrisjpereira.com/img/press-headshot.jpg">
<meta property="og:url" content="https://chrisjpereira.com/quotes/">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jost:wght@400;500;600;700&family=Playfair+Display:wght@600;700&family=Tinos:ital,wght@0,400;0,700;1,400&display=swap">
<style>
:root{--paper:#F6F2E9;--surface:#FFFFFF;--ink:#151313;--muted:#626060;--hair:#E2DCD0;--red:#A40706;--red-deep:#7A0504;
--display:"Jost","Avenir Next","Helvetica Neue",Arial,sans-serif;--body:"Times New Roman","Tinos",Times,serif;--head:"Playfair Display","Times New Roman",Georgia,serif}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--body);font-size:17px;line-height:1.6}
a{color:var(--red);text-underline-offset:3px}
.wrap{max-width:1080px;margin:0 auto;padding:0 24px}
.bar{position:sticky;top:0;z-index:5;background:rgba(246,242,233,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--hair)}
.bar .wrap{display:flex;align-items:center;gap:18px;min-height:64px}
.mark{display:flex;align-items:center;gap:10px;font-family:var(--display);font-weight:600;font-size:18px;color:var(--ink);text-decoration:none;margin-right:auto}
.seal{background:var(--red);color:#fff;font-size:14px;padding:4px 7px;border-radius:3px}
.nav{display:flex;gap:22px}.nav a{font-family:var(--display);font-weight:500;font-size:15px;color:var(--ink);text-decoration:none}.nav a[aria-current]{color:var(--red)}
.btn{display:inline-flex;align-items:center;font-family:var(--display);font-weight:600;font-size:15px;padding:11px 20px;border-radius:999px;text-decoration:none;border:1.5px solid var(--red);background:var(--red);color:#fff}
.btn:hover{background:var(--red-deep);border-color:var(--red-deep)}
.label{font-family:var(--display);font-size:12.5px;font-weight:600;letter-spacing:.16em;text-transform:uppercase;color:var(--red)}
h1,h2{font-family:var(--head);margin:0;font-weight:700;letter-spacing:-.01em;text-wrap:balance}
h1{font-size:clamp(30px,4vw,42px);line-height:1.08;margin:8px 0 0}
h2{font-size:clamp(22px,2.4vw,26px);font-weight:600;line-height:1.15}
.intro{padding-top:40px;padding-bottom:6px}
.ihead{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px 40px;align-items:end}
.lede{margin:0;max-width:56ch;color:var(--muted);font-size:16.5px;line-height:1.55}
.toc{position:sticky;top:64px;z-index:4;background:rgba(246,242,233,.96);backdrop-filter:blur(8px);margin:22px 0 0;border-top:1px solid var(--ink);border-bottom:1px solid var(--hair)}
.toc ul{display:flex;flex-wrap:wrap;gap:4px 22px;list-style:none;margin:0;padding:9px 0;scrollbar-width:none}
.toc ul::-webkit-scrollbar{display:none}
.toc a{font-family:var(--display);font-size:13.5px;font-weight:500;color:var(--ink);text-decoration:none;white-space:nowrap;padding:3px 0;border-bottom:1px solid transparent}
.toc a span{color:var(--muted);font-size:12px;margin-left:2px}
.toc a:hover{color:var(--red);border-bottom-color:var(--red)}
section.topic{padding:26px 0 22px;scroll-margin-top:112px}
.qs{list-style:none;margin:12px 0 0;padding:0;border-top:1px solid var(--ink)}
.qs li{display:grid;grid-template-columns:80px 196px minmax(0,1fr) 70px;gap:0 16px;padding:9px 0;border-bottom:1px solid var(--hair);align-items:baseline}
.qs li:nth-child(even){background:rgba(0,0,0,.018)}
.qs:not(.all)>li.x{display:none}
.qs time{font-family:var(--display);font-size:13.5px;color:var(--muted);white-space:nowrap}
.qs .outlet{font-family:var(--display);font-weight:600;font-size:14.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.qs blockquote{margin:0;font-size:16.5px;line-height:1.45}
.qs blockquote p{margin:0;display:-webkit-box;-webkit-line-clamp:1;-webkit-box-orient:vertical;overflow:hidden}
.qs li.open blockquote p{-webkit-line-clamp:unset;display:block}
.qs .more,.showall{font-family:var(--display);font-size:12.5px;font-weight:600;color:var(--red);background:transparent;border:1px solid var(--red);border-radius:999px;padding:3px 10px;cursor:pointer;justify-self:end;white-space:nowrap}
.qs .more:hover,.qs .more[aria-expanded="true"],.showall:hover{background:var(--red);color:#fff}
.qs .det{grid-column:3/5;margin:8px 0 4px;padding:10px 14px;background:var(--surface);border-left:3px solid var(--red);font-size:15px}
.qs .det p{margin:0 0 6px}.qs .det p:last-child{margin:0}
.qs .orig{font-family:"Noto Sans SC",system-ui,sans-serif;font-size:14.5px;color:var(--muted)}
.qs .attr{font-family:var(--display);font-size:13.5px;color:var(--muted)}
.qs .det a{font-family:var(--display);font-weight:600;font-size:13.5px;text-decoration:none}
.showall{margin-top:12px;font-size:13.5px;padding:6px 14px}
.note{font-family:var(--display);font-size:12.5px;color:var(--muted)}
.cta{padding-top:36px;padding-bottom:56px;margin-top:12px;border-top:1px solid var(--ink)}
.cta p{max-width:60ch;color:var(--muted);margin:8px 0 18px}
__FOOTCSS__
@media (max-width:760px){.wrap{padding-left:16px;padding-right:16px}.nav{display:none}.ihead{grid-template-columns:1fr}.toc{margin-left:-16px;margin-right:-16px;padding:0 16px}.toc ul{flex-wrap:nowrap;overflow-x:auto}.qs li{grid-template-columns:auto minmax(0,1fr) auto;gap:2px 10px}.qs blockquote{grid-column:1/4;order:3;font-size:16px}.qs .more{grid-column:3;grid-row:1}.qs .det{grid-column:1/4;order:4}}
</style>
<script type="application/ld+json">__LD__</script>
<link rel="alternate" type="application/json" title="CGBB Website Trust Credential" href="/.well-known/trust.json">
</head>
<body>
<header class="bar"><div class="wrap">
  <a class="mark" href="/"><span class="seal" lang="zh-Hans">彭家荣</span>Chris Pereira</a>
  <nav class="nav" aria-label="Sections"><a href="/#media">In the Media</a><a href="/#writing">My Writing</a><a href="/ideas/">Ideas</a><a href="/#speaking">Speaking</a><a href="/#training">Training</a><a href="/books/">Books</a><a href="/#about">About</a></nav>
  <a class="btn" href="/#contact">Contact</a>
</div></header>
<main>
  <div class="wrap intro">
    <div class="ihead">
      <div><span class="label">Quotes</span><h1>Straight talk on China, trust and global brands</h1></div>
      <p class="lede">Selected quotes from Chris Pereira's interviews, talks and op-eds, each with its date and source, and a link where the original is public. Journalists are welcome to cite them with attribution.</p>
    </div>
    <nav class="toc" aria-label="Themes"><ul>__TOC__</ul></nav>
  </div>
__SECTIONS__
  <div class="wrap cta">
    <h2>Need a sharp take on China, fast?</h2>
    <p>Chris comments on Chinese brands going global, trust and localization, Shenzhen and consumer technology, and US, Europe and China business relations, in English and Mandarin.</p>
    <a class="btn" href="/#contact">Contact Chris</a>
  </div>
</main>
__FOOTER__
<script>document.addEventListener("click",function(e){var m=e.target.closest(".more");if(m){var li=m.parentNode,d=li.querySelector(".det"),o=d.hidden;d.hidden=!o;li.classList.toggle("open",o);m.setAttribute("aria-expanded",o?"true":"false");m.textContent=o?"Less":"More";return}var b=e.target.closest(".showall");if(b){var ul=b.previousElementSibling,on=ul.classList.toggle("all");b.textContent=on?"Show less":b.dataset.label;if(!on)b.closest("section").scrollIntoView({behavior:"smooth"})}});</script>
__MENU__
<script defer src="/a.js"></script>
</body>
</html>
"""


def norm_url(u):
    return re.sub(r"[?#].*$", "", (u or "").strip()).rstrip("/").lower()


def find_entry(q, MEDIA, WRITING):
    u = norm_url(q.get("url"))
    if u:
        for w in WRITING:
            if w[4] and norm_url(w[4]) == u:
                return "/#" + writing_id(w), "See it in Writing"
        for m in MEDIA:
            if (m[6] and norm_url(m[6]) == u) or (len(m) > 9 and m[9] and norm_url(m[9]) == u):
                return "/#" + media_id(m), "See it in the media list"
    cands = [m for m in MEDIA if m[0][:7] == q["date"][:7] and (m[2] == q["outlet"] or OUTLET_EN.get(m[2], m[2]) == OUTLET_EN.get(q["outlet"], q["outlet"]))]
    if cands:
        best = next((m for m in cands if q["text"][:25].lower() in (m[7] if len(m) > 7 else "").lower()), cands[0])
        return "/#" + media_id(best), "See it in the media list"
    return None, None


def build_quotes(QUOTES, robots):
    MEDIA = json.load(open("data/media.json", encoding="utf-8"))
    WRITING = json.load(open("data/writing.json", encoding="utf-8"))
    unmatched = []
    toc, secs, graph = [], [], []
    page = SITE + "/quotes/"
    for s in QUOTES:
        toc.append('<li><a href="#' + s["key"] + '">' + esc(s["title"]) + ' <span>' + str(len(s["quotes"])) + '</span></a></li>')
        cards = []
        for q in s["quotes"]:
            src = ('<a href="' + esc(q["url"]) + '" target="_blank" rel="noopener">Read the source ↗</a>') if q.get("url") else ""
            href, lbl = find_entry(q, MEDIA, WRITING)
            if href:
                src = '<a href="' + href + '">' + lbl + " →</a>" + (" · " + src if src else "")
            elif not q.get("where"):  # anonymised sessions have no public entry by design
                unmatched.append(q["outlet"] + " " + q["date"] + " " + q["text"][:40])
            orig = ""
            if q.get("lang") == "zh":
                orig = '<p class="orig" lang="zh-Hans">' + esc(q["original"]) + '</p><p class="note">Translated from the Chinese original above</p>'
            hide = ' class="x"' if len(cards) >= 4 else ""
            outlet = OUTLET_EN.get(q["outlet"], q["outlet"])
            cards.append('<li' + hide + '><time datetime="' + esc(q["date"]) + '">' + esc(d_en(q["date"])) + '</time>'
                         '<span class="outlet" title="' + esc(outlet) + '">' + esc(outlet) + '</span>'
                         '<blockquote' + (' cite="' + esc(q["url"]) + '"' if q.get("url") else "") + '><p>“' + esc(q["text"]) + '”</p></blockquote>'
                         '<button class="more" type="button" aria-expanded="false">More</button>'
                         '<div class="det" hidden>' + (('<p class="ctx">' + esc(q["context"]) + '</p>') if q.get("context") else "") + orig + '<p class="attr">' + esc(quote_attr(q)) + '</p>' + (src and '<p>' + src + '</p>') + '</div></li>')
            node = {"@type": "Quotation", "text": q["text"], "creator": {"@id": PERSON}, "about": s.get("topic", s["title"]), "dateCreated": q["date"]}
            if q.get("url"):
                node["isPartOf"] = {"@type": "CreativeWork", "@id": q["url"], "url": q["url"],
                                    "publisher": {"@type": "Organization", "name": OUTLET_EN.get(q["outlet"], q["outlet"])}}
            else:
                node["isPartOf"] = {"@type": "CreativeWork", "name": OUTLET_EN.get(q["outlet"], q["outlet"]), "dateCreated": q["date"], "creator": {"@id": PERSON}}
            if q.get("lang") == "zh":
                node["inLanguage"] = "en"
                node["translationOfWork"] = {"@type": "Quotation", "text": q["original"], "inLanguage": "zh"}
            graph.append(node)
        n = len(s["quotes"])
        allbtn = ('<button class="showall" type="button" data-label="Show all ' + str(n) + '">Show all ' + str(n) + '</button>') if n > 4 else ""
        secs.append('  <section class="topic" id="' + s["key"] + '"><div class="wrap"><h2>' + esc(s["title"]) +
                    '</h2><ul class="qs">' + "".join(cards) + "</ul>" + allbtn + "</div></section>")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": page, "url": page, "name": "Chris Pereira on China, trust and global brands",
         "about": {"@id": PERSON}, "mainEntity": {"@id": page + "#quotes"}, "inLanguage": "en"},
        {"@type": "ItemList", "@id": page + "#quotes", "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": g} for i, g in enumerate(graph)]},
        {"@type": "Person", "@id": PERSON, "name": "Chris Pereira", "alternateName": "彭家荣", "url": SITE + "/"}]}
    html_out = (QUOTES_PAGE.replace("__ROBOTS__", robots).replace("__TOC__", "".join(toc)).replace("__SECTIONS__", "\n".join(secs))
                .replace("__LD__", json.dumps(ld, ensure_ascii=False, separators=(",", ":")))
                .replace("__FOOTCSS__", footer.CSS).replace("__MENU__", __import__("menu").html("en")).replace("__FOOTER__", footer.html("en")))
    import os
    os.makedirs("quotes", exist_ok=True)
    open("quotes/index.html", "w", encoding="utf-8").write(html_out)
    print("quotes page:", sum(len(s["quotes"]) for s in QUOTES), "quotes,", robots)
    for x in unmatched: print("  no entry:", x)


if __name__ == "__main__":
    import os
    if os.path.exists("data/quotes.json"):
        import academy_lines
        cfg = academy_lines.quotes()  # data/quotes.json + best lines pulled daily from the Academy Desk
        build_quotes(cfg, "noindex,follow" if not os.path.exists("data/quotes.published") else "index,follow,max-snippet:-1")
    footer.sync("index.html", "en")  # one footer site-wide (footer.py)
    footer.sync("zh/index.html", "zh")
    import annc  # announcement bar above the header (annc.py)
    import mobile  # simplified phone layout (mobile.py)
    import simple  # simpler homepage, all widths (simple.py)
    for _p, _l in annc.PAGES:
        annc.sync(_p, _l)
    import agents  # agent-friendly layer: api/*.json, agents/, llms-full.txt (agents.py)
    agents.build()
    import shop  # book shop pages /books/ and /zh/books/ (shop.py; prices come live from the GCS site)
    shop.build()
    import ideas  # Ideas page /ideas/ and /zh/ideas/ (ideas.py; content in data/ideas_*.html)
    ideas.build()
    articles.build()  # /writing/<slug>/ and /zh/writing/<slug>/ + their sitemap rows
    videos.build()  # watch pages /video/<slug>/ and sitemap-video.xml
