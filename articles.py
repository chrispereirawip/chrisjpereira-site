"""Full text of Chris's own articles, readable on this site: /writing/<slug>/ (English) and /zh/writing/<slug>/ (Chinese).

Asked for by Chris, 30 Dec 2026: the site is a media and insights source first, so everything he writes on LinkedIn,
Substack or WeChat should be readable here in full, with the short summary kept and the site still simple.
Text lives in data/fulltext.json, keyed by the same id as the list entry (w-xxxxxxxx). Text only: many pictures in the
originals are agency or newspaper photos, so they are not copied here. Pieces posted straight on the site (type "post"
in data/writing.json) get a page too. An entry with no full text keeps its summary and its link out.
The page shell (styles, header, footer, phone menu) comes from the built homepage, like ideas.py. Runs at the end of build.py.
"""
import html
import json
import os
import re
import shutil

SITE = "https://chrisjpereira.com"
PERSON = SITE + "/#person"
CHRIS = "Chris Pereira 彭家荣"
FULL = json.load(open("data/fulltext.json", encoding="utf-8"))
ZH_NAME = {"LinkedIn": "领英", "WeChat": "微信公众号", "Qizan 奇赞": "奇赞"}


def esc(s):
    return html.escape(s or "", quote=True)


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower().replace("'", "").replace("’", "")).strip("-")[:70].strip("-")


def is_post(w):
    return len(w) > 7 and w[7] == "post"


def path_for(w, wid, lang="en"):
    """Page address for a list entry, or "" when there is no full text for it."""
    if is_post(w):
        return ("/zh" if lang == "zh" and w[9] else "") + "/writing/" + slugify(w[2]) + "/"
    f = FULL.get(wid)
    return (("/zh" if f["lang"] == "zh" else "") + "/writing/" + f["slug"] + "/") if f else ""


def also(n, k, lang):
    """Link text for the k-th other place a piece is posted: "Also posted on LinkedIn", then "and on Substack"."""
    if lang == "zh":
        return ("也发布于" if k == 0 else "以及") + ZH_NAME.get(n, n)
    return ("Also posted on " if k == 0 else "and on ") + n


def elsewhere(w):
    """Where else the piece is published: [(url, name)]."""
    us = ([w[4]] if w[4] else []) + ([w[7]] if len(w) > 7 and str(w[7]).startswith("http") else [])
    return [(u, "Substack" if "substack.com" in u else ("LinkedIn" if "linkedin.com" in u else ("WeChat" if "weixin" in u else "Qizan 奇赞"))) for u in us]


CSS = """<style>
main#top{padding:0}
.art{max-width:720px;margin:0 auto;padding:34px max(20px,env(safe-area-inset-right,0px)) 46px max(20px,env(safe-area-inset-left,0px))}
.art .back{font:600 14.5px var(--display);text-decoration:none}
.art h1{font-size:clamp(31px,5vw,46px);line-height:1.13;margin:16px 0 10px;overflow-wrap:break-word}
.art .dek{font-size:20px;line-height:1.45;color:var(--muted);margin:0 0 14px}
.art .meta{font:500 14.5px/1.5 var(--display);color:var(--muted);margin:0 0 22px}
.art .short{background:var(--surface);border:1px solid var(--hair);border-left:3px solid var(--red);padding:15px 20px;margin:0 0 28px}
.art .short b{display:block;font:600 14px var(--display);color:var(--red);margin-bottom:4px}
.art .short p{margin:0;font-size:17px;line-height:1.55}
.art .body{font-size:19px;line-height:1.68;overflow-wrap:break-word}
.art .body p{margin:0 0 1.05em}
.art .body h2{font-size:25px;line-height:1.28;margin:1.5em 0 .55em}
.art .body blockquote{margin:0 0 1.1em;padding-left:18px;border-left:3px solid var(--hair)}
.art .body ul,.art .body ol{margin:0 0 1.05em;padding-left:1.3em}
.art .body li{margin-bottom:.45em}
.art .body figure{margin:0 0 1.2em}.art .body figure img{width:100%;height:auto}.art .body figcaption{font-size:15px;color:var(--muted);margin-top:6px}
.art[lang^=zh] h1,.art .body.zhb h2{font-family:var(--zh);font-weight:700;letter-spacing:0}
.art[lang^=zh] h1{font-size:clamp(27px,4.4vw,38px);line-height:1.32}
.art .body.zhb,.art .short p.zhb{font-family:var(--zh);line-height:1.85}.art .body.zhb{font-size:17.5px}.art .body.zhb h2{font-size:21px}
.bk{display:grid;grid-template-columns:104px minmax(0,1fr);gap:22px;align-items:center;background:#1c1a18;color:#fff;padding:20px 24px;margin:36px 0 0}
.bk img{width:104px;height:auto;display:block}
.bk small{display:block;font:600 13.5px var(--display);color:#f0b9b4;margin-bottom:3px}
.bk h2{font:700 23px/1.25 var(--display);color:#fff;margin:0 0 6px}
.bk p{font-size:16.5px;line-height:1.5;margin:0 0 13px;color:#ece8e2}
.bk a{display:inline-block;background:var(--red);color:#fff;font:600 15px var(--display);padding:10px 16px;text-decoration:none}
.bk a:hover{background:#fff;color:#1c1a18}
.nx{margin:34px 0 0}
.nx h2{font:700 23px/1.25 var(--display);margin:0 0 8px}
.nx ul{list-style:none;margin:0;padding:0;border-top:1px solid var(--hair)}
.nx li{border-bottom:1px solid var(--hair);margin:0}
.nx a{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:16px;align-items:baseline;padding:12px 0;text-decoration:none;color:var(--ink);font:600 17px/1.4 var(--display)}
.nx a:hover{color:var(--red)}
.nx time{font-weight:400;font-size:14px;color:var(--muted);white-space:nowrap}
.alsoon{font-size:16px;color:var(--muted);margin:20px 0 0}
.art[lang^=zh] .bk h2,.art[lang^=zh] .bk p,.art[lang^=zh] .nx h2,.art[lang^=zh] .nx a{font-family:var(--zh)}
@media (max-width:600px){.art{padding-top:22px}.bk{grid-template-columns:76px minmax(0,1fr);gap:16px;padding:18px 16px;align-items:start}.bk img{width:76px}.nx a{grid-template-columns:1fr;gap:2px}.art .body{font-size:18px}.art .dek{font-size:18px}}
</style>"""


def body_html(blocks):
    out = []
    for kind, c in blocks:
        if kind == "p":
            out.append("<p>" + c + "</p>")
        elif kind == "h":
            out.append("<h2>" + c + "</h2>")
        elif kind == "quote":
            out.append("<blockquote>" + "".join("<p>" + x + "</p>" for x in c) + "</blockquote>")
        elif kind in ("ul", "ol"):
            out.append("<" + kind + ">" + "".join("<li>" + x + "</li>" for x in c) + "</" + kind + ">")
    h = "\n".join(out)
    return re.sub(r'<a href="(https?://(?!(?:www\.)?chrisjpereira\.com)[^"]+)">', r'<a href="\1" target="_blank" rel="noopener">', h)


def shell(lang, title, desc, url, alt=None):
    """(head, header, footer + phone menu) for a page in this language, taken from the built homepage."""
    home = open("zh/index.html" if lang == "zh" else "index.html", encoding="utf-8").read()
    base = "/zh/" if lang == "zh" else "/"
    head = home[:home.index("</head>")]
    head = re.sub(r"<title>.*?</title>", lambda _: "<title>" + esc(title) + "</title>", head, count=1, flags=re.S)
    for pat, val in ((r'(<meta name="description" content=")[^"]*(")', desc), (r'(<link rel="canonical" href=")[^"]*(")', url),
                     (r'(<meta property="og:url" content=")[^"]*(")', url), (r'(<meta property="og:title" content=")[^"]*(")', title),
                     (r'(<meta property="og:description" content=")[^"]*(")', desc), (r'(<meta property="og:type" content=")[^"]*(")', "article"),
                     (r'(<meta name="twitter:title" content=")[^"]*(")', title), (r'(<meta name="twitter:description" content=")[^"]*(")', desc)):
        head = re.sub(pat, lambda m: m.group(1) + esc(val) + m.group(2), head, count=1)
    head = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n?', "", head)
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>\n?', "", head, flags=re.S)
    if alt:
        head += "".join('<link rel="alternate" hreflang="' + l + '" href="' + SITE + p + '">\n' for l, p in alt)
    top = home[home.index("<body>"):home.index("<main")].replace('href="#', 'href="' + base + "#")
    if alt:
        other = dict(alt).get("en" if lang == "zh" else "zh-CN")
        if other:
            top = re.sub(r'class="langsw" href="[^"]*"', 'class="langsw" href="' + other + '"', top)
    foot = home[home.index("<footer"):home.index("</footer>") + len("</footer>")].replace('href="#', 'href="' + base + "#")
    a, b = "<!--mobile-->", "<!--/mobile-->"
    tail = home[home.index(a):home.index(b) + len(b)].replace("c.href='#contact'", "c.href='" + base + "#contact'")
    return head, top, foot + '\n<script defer src="/a.js"></script>\n' + tail


def no_book_signoff(h):
    """The newsletter's closing book blurb is left out of the text: every page ends with the same book panel instead (Chris, 30 Dec 2026)."""
    return re.sub(r"\s*<(p|h2)>(?:<[^>]+>)*(?:About my book,? Trust|On trust)(?:</[^>]+>)*</\1>\s*<p>(?:(?!</p>).)*</p>\s*$", "", h, flags=re.S | re.I)


def ending(it, more, zh):
    """What follows the text, in three clearly separate parts: the book, what to read next, where else he posts."""
    from build import d_en, d_zh
    if zh:
        book = ("book-trust.webp", 400, 605, "我的书", "《信任》", "无论在中国还是其他地方，做全球生意最重要的就是学会建立信任。这本书讲企业如何在不同市场赢得客户、合作伙伴、媒体和政府的信任。", "/zh/books/", "了解并购买")
        also_on = '<p class="alsoon">我也在微信公众号“美讯彭家荣”上发文章。</p>'
    else:
        book = ("trust-en-cover.webp", 800, 1200, "My book", "Trust", "If you do business globally, in China or anywhere else, trust is the most important thing you can learn to build. This book shows how companies earn it with customers, partners, media and governments.", "/books/", "Get the book")
        also_on = '<p class="alsoon">I also post on <a href="https://insightsfromchina.substack.com/subscribe" target="_blank" rel="noopener">Substack</a> and <a href="https://www.linkedin.com/newsletters/insights-from-china-7523031887427301376/" target="_blank" rel="noopener">LinkedIn</a>.</p>'
    f, iw, ih, label, name, text, href, btn = book
    h = ('<aside class="bk"><img src="/img/' + f + '" width="' + str(iw) + '" height="' + str(ih) + '" alt="' + name + '" loading="lazy"><div><small>' + label + "</small><h2>" + name
         + "</h2><p>" + text + '</p><a href="' + href + '">' + btn + "</a></div></aside>")
    h += '<nav class="nx" aria-labelledby="nx"><h2 id="nx">' + ("继续阅读" if zh else "Read next") + "</h2><ul>"
    for x in more:
        d = x["w"][0]
        h += '<li><a href="' + x["path"] + '"><span>' + esc(x["title"]) + '</span><time datetime="' + d + '">' + (d_zh(d) if zh else d_en(d)) + "</time></a></li>"
    return h + "</ul></nav>" + also_on


def page(it, more):
    w, lang = it["w"], it["lang"]
    zh = lang == "zh"
    from build import d_en, d_zh
    url = SITE + it["path"]
    head, top, foot = shell(lang, it["title"] + " | " + ("彭家荣" if zh else "Chris Pereira"), it["desc"], url, it.get("alt"))
    by = it["by"]
    names = [n.replace(CHRIS, "彭家荣" if zh else "Chris Pereira") for n in by]
    byline = ("" if zh else "By ") + ("、".join(names) if zh else (", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]))
    date = '<time datetime="' + w[0] + '">' + (d_zh(w[0]) if zh else d_en(w[0])) + "</time>"
    first = ""  # where else it is posted goes at the foot of the page only (Chris, 30 Dec 2026)
    meta = byline + " · " + date + (" · " + first if first else "")
    back = ('<a class="back" href="/zh/#writing">← 全部文章</a>' if zh else '<a class="back" href="/#writing">← My Writing</a>')
    short = ""
    if w[5] and not is_post(w):
        s_zh = bool(re.search(r"[\u4e00-\u9fff]", w[5][:40]))
        short = '<div class="short"><b>' + ("英文摘要" if zh and not s_zh else ("摘要" if zh else "Short summary")) + "</b><p" + (' class="zhb"' if s_zh else (' lang="en"' if zh else "")) + ">" + esc(w[5]) + "</p></div>"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "@id": url + "#article", "url": url, "mainEntityOfPage": url, "headline": it["title"][:110], "description": it["desc"],
         "datePublished": w[0], "inLanguage": "zh-CN" if zh else "en", "isAccessibleForFree": True,
         "author": [({"@id": PERSON, "@type": "Person", "name": "Chris Pereira", "alternateName": "彭家荣", "url": SITE + "/"} if n == CHRIS else {"@type": "Person", "name": n}) for n in by],
         "publisher": {"@id": PERSON}, "image": SITE + "/img/hero-websummit-b.jpg"},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "彭家荣" if zh else "Chris Pereira", "item": SITE + ("/zh/" if zh else "/")},
                                                        {"@type": "ListItem", "position": 2, "name": it["title"], "item": url}]}]}
    if zh and len(w) > 6 and w[6]:
        ld["@graph"][0]["alternativeHeadline"] = w[6]
    if elsewhere(w):
        ld["@graph"][0]["sameAs"] = [u for u, _ in elsewhere(w)]
    dek = it["dek"]
    return (head + CSS + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script></head>\n" + top
            + '<main id="top"><article class="art" lang="' + ("zh-CN" if zh else "en") + '">' + back + "<h1>" + esc(it["title"]) + "</h1>"
            + ('<p class="dek"' + (' lang="en"' if zh and not re.search(r"[\u4e00-\u9fff]", dek) else "") + ">" + esc(dek) + "</p>" if dek else "")
            + '<p class="meta">' + meta + "</p>" + short + '<div class="body' + (" zhb" if zh else "") + '">' + no_book_signoff(it["body"]) + "</div>"
            + ending(it, more, zh) + "</article></main>\n\n" + foot + "\n</body>\n</html>\n")


def items():
    from build import writing_id, md_p
    W = json.load(open("data/writing.json", encoding="utf-8"))
    out = []
    for w in W:
        wid = writing_id(w)
        if is_post(w):
            alt = [("en", path_for(w, wid)), ("zh-CN", path_for(w, wid, "zh"))] if w[9] else None
            for lang in ("en", "zh") if w[9] else ("en",):
                zh = lang == "zh"
                b = md_p(w[9] if zh else w[8])
                if len(w) > 12 and w[12]:
                    cap = w[15] if zh and len(w) > 15 and w[15] else (w[14] if len(w) > 14 else "")
                    k = b.find("</p>") + 4
                    b = b[:k] + '<figure><img src="/' + esc(w[12]) + '" alt="' + esc(w[13]) + '" loading="lazy">' + ("<figcaption>" + esc(cap) + "</figcaption>" if cap else "") + "</figure>" + b[k:]
                dek = w[11] if zh and len(w) > 11 and w[11] else w[3]
                out.append(dict(w=w, id=wid, lang=lang, path=path_for(w, wid, lang), title=w[10] if zh and w[10] else w[2], dek=dek,
                                desc=dek[:300], body=b, by=[CHRIS], alt=alt))
            continue
        f = FULL.get(wid)
        if not f:
            continue
        by = f["by"] or [CHRIS]
        if f["blocks"] and "guest post by Oliver Pearce" in str(f["blocks"][0][1]):
            by = ["Oliver Pearce"]
        dek = (w[6] if len(w) > 6 and f["lang"] == "zh" else "") or w[3]
        out.append(dict(w=w, id=wid, lang=f["lang"], path=path_for(w, wid), title=w[2], dek=dek,
                        desc=(w[5] or w[3])[:300].rsplit(" ", 1)[0] if len(w[5] or w[3]) > 300 else (w[5] or w[3]), body=body_html(f["blocks"]), by=by))
    return out


def sitemap(its):
    s = open("sitemap.xml", encoding="utf-8").read()
    s = re.sub(r"\n?<!--articles-->.*?<!--/articles-->\n?", "", s, flags=re.S)
    rows = "".join("<url><loc>" + SITE + it["path"] + "</loc><lastmod>" + it["w"][0] + "</lastmod></url>\n" for it in its)
    s = s.replace("</urlset>", "\n<!--articles-->\n" + rows + "<!--/articles-->\n</urlset>")
    newest = its[0]["w"][0]
    for u in ("/", "/zh/"):  # the homepages change whenever something is added
        s = re.sub("(<loc>" + re.escape(SITE + u) + r"</loc><lastmod>)[^<]*", lambda m: m.group(1) + newest, s)
    open("sitemap.xml", "w", encoding="utf-8").write(s)


def llms():
    """The Writing list in llms.txt, rebuilt from the data so AI tools are sent to the full text on this site."""
    from build import writing_id
    s = open("llms.txt", encoding="utf-8").read()
    rows = []
    for w in json.load(open("data/writing.json", encoding="utf-8")):
        p = path_for(w, writing_id(w))
        u = SITE + p if p else w[4]
        rows.append("- " + w[0] + " · " + w[1] + " · " + ("[" + w[2] + "](" + u + ")" if u else w[2]) + (" (" + w[6] + ")" if len(w) > 6 and w[6] else ""))
    i = s.index("## Writing\n")
    j = s.index("\n## ", i + 5)
    s = s[:i] + "## Writing\n\nFull articles, free to read on this site:\n\n" + "\n".join(rows) + "\n" + s[j:]
    open("llms.txt", "w", encoding="utf-8").write(s)


def build():
    its = items()
    assert len({it["path"] for it in its}) == len(its), "two articles share one address"
    for root in ("writing", "zh/writing"):  # remove pages whose article is gone; index.html stays
        for d in os.listdir(root) if os.path.isdir(root) else []:
            if os.path.isdir(root + "/" + d) and "/" + root + "/" + d + "/" not in {it["path"] for it in its}:
                shutil.rmtree(root + "/" + d)
    for lang in ("en", "zh"):
        L = [it for it in its if it["lang"] == lang]
        for i, it in enumerate(L):
            os.makedirs(it["path"].strip("/"), exist_ok=True)
            open(it["path"].strip("/") + "/index.html", "w", encoding="utf-8").write(page(it, [L[(i + k) % len(L)] for k in (1, 2, 3)]))
    sitemap(its)
    llms()
    print("article pages:", len(its))


if __name__ == "__main__":
    build()
