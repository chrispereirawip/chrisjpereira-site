"""Premium visual layer for index.html and zh/index.html. Run after simple.py (build.py imports it last).
1 Jan 2027, Chris: "keep the general color scheme but upgrade the visuals and design to be more premium".
Same cream, ink and deep red; adds one antique-gold accent. What it changes, and nothing else:
- the four facts sit on a deep wine band with cream figures and gold hairlines (the page's one dark anchor below the hero)
- the three media quotes become cards with a gold opening mark
- section labels get a short gold rule; section headings a little larger
- buttons, tiles and list rows get a quiet lift or tint on hover
Content, order and links are untouched."""
import re
CSS = """
:root{--gold:#B08D57;--gold-l:#D9BE8F;--wine:#3A0D0C}
.hero .copy{position:relative}
.hero h1{letter-spacing:-.02em}
.hero .label{display:inline-flex;align-items:center;gap:12px}
.hero .label::before{content:"";width:34px;height:1px;background:var(--gold)}
.btn{transition:background .18s,border-color .18s,color .18s,box-shadow .18s,transform .18s}
.btn.solid{background:linear-gradient(180deg,#B30C0A 0%,var(--red) 55%,#8E0605 100%);box-shadow:0 8px 18px -10px rgba(122,5,4,.75)}
@media (hover:hover){.btn:hover{transform:translateY(-1px);box-shadow:0 10px 20px -10px rgba(122,5,4,.7)}}
.facts{background:var(--wine);background-image:radial-gradient(120% 220% at 100% 0%,#8E1A12 0%,#5A0F0C 38%,var(--wine) 78%);border-block:0;position:relative}
.facts::before,.facts::after{content:"";position:absolute;left:0;right:0;height:1px;background:linear-gradient(90deg,transparent,var(--gold) 18%,var(--gold-l) 50%,var(--gold) 82%,transparent);opacity:.75}
.facts::before{top:0}.facts::after{bottom:0}
.facts .f+.f{border-left-color:rgba(217,190,143,.28)}
.facts strong{font-family:var(--head);font-weight:600;font-size:clamp(28px,3vw,38px);color:#FBF3E4;letter-spacing:-.01em}
.facts span{color:#E6CFB9}
.facts a.f{transition:background .2s}
@media (hover:hover){.facts a.f:hover{background:rgba(255,255,255,.06)}.facts a.f:hover strong{text-decoration-color:var(--gold-l)}}
.seen{background:var(--surface)}
.seen .wrap{border-top:0}
section .head .label,.hsplit .label,.ftop .label{display:inline-flex;align-items:center;gap:10px}
section .head .label::after,.hsplit .label::after,.ftop .label::after{content:"";width:28px;height:1px;background:var(--gold)}
.picks{gap:18px}
.picks li{position:relative;padding:34px 22px 18px;border-left:0;border:1px solid var(--hair);border-top:2px solid var(--red);border-radius:2px 2px 8px 8px;background:linear-gradient(180deg,#FFFDF8 0%,var(--paper) 100%);box-shadow:0 14px 30px -24px rgba(58,13,12,.45)}
.picks li::before{content:"\\201C";position:absolute;left:18px;top:2px;font:700 54px/1 var(--head);color:var(--gold)}
.picks blockquote{font-size:18.5px;line-height:1.45}
.ftiles a{position:relative;transition:border-color .15s,transform .18s,box-shadow .18s;background:linear-gradient(180deg,#FFFDF8 0%,var(--paper) 100%)}
@media (hover:hover){.ftiles a:hover{transform:translateY(-2px);box-shadow:0 14px 26px -20px rgba(58,13,12,.5)}
 .media li:hover,.wlist li:hover{background:rgba(176,141,87,.07)}}
footer{background:var(--wine);background-image:radial-gradient(120% 300% at 0% 100%,#7A0504 0%,var(--wine) 70%);border-top:1px solid var(--gold)}
@media (max-width:700px){
 .hero .label::before,section .head .label::after,.hsplit .label::after{display:none}
 .picks li{padding:30px 16px 14px}
 .facts strong{font-size:24px}
}
"""
BLOCK = "<!--premium--><style>" + CSS.strip() + "</style><!--/premium-->"
for f in ["index.html", "zh/index.html"]:
    s = open(f, encoding="utf-8").read()
    s = re.sub(r"<!--premium-->.*?<!--/premium-->\n?", "", s, flags=re.S)
    s = s.replace("</body>", BLOCK + "\n</body>", 1)
    open(f, "w", encoding="utf-8").write(s)
print("premium ok")

# ---- every other page (Chris, 1 Jan 2027: "yes", carry the same treatment to Books, Ideas, Quotes and the article pages) ----
SUB = """
:root{--gold:#B08D57;--gold-l:#D9BE8F;--wine:#3A0D0C}
.btn{transition:background .18s,border-color .18s,color .18s,box-shadow .18s,transform .18s}
.btn.solid{background:linear-gradient(180deg,#B30C0A 0%,var(--red) 55%,#8E0605 100%);box-shadow:0 8px 18px -10px rgba(122,5,4,.75)}
@media (hover:hover){.btn:hover{transform:translateY(-1px);box-shadow:0 10px 20px -10px rgba(122,5,4,.7)}}
footer{background:var(--wine);background-image:radial-gradient(120% 300% at 0% 100%,#7A0504 0%,var(--wine) 70%);border-top:1px solid var(--gold)}
.label,.ekicker{display:inline-flex;align-items:center;gap:10px}
.label::after,.ekicker::after{content:"";width:28px;height:1px;background:var(--gold)}
/* article pages */
.art h1{letter-spacing:-.015em}
.art .dek{position:relative;padding-bottom:14px}
.art .dek::after{content:"";position:absolute;left:0;bottom:0;width:56px;height:2px;background:linear-gradient(90deg,var(--gold),var(--gold-l))}
html:not([lang^=zh]) .art .body>p:first-of-type::first-letter{font:700 3.1em/.86 var(--head);float:left;padding:6px 10px 0 0;color:var(--red)}
.art .bk{background:var(--wine);background-image:radial-gradient(120% 220% at 100% 0%,#8E1A12 0%,#5A0F0C 40%,var(--wine) 80%);border:0;border-top:1px solid var(--gold);border-radius:4px;box-shadow:0 22px 40px -28px rgba(58,13,12,.8)}
.art .nx li{transition:background .15s}
@media (hover:hover){.art .nx li:hover{background:rgba(176,141,87,.08)}}
/* quotes page */
.qs>h2,.topic>h2{position:relative;padding-bottom:10px}
.qs>h2::after,.topic>h2::after{content:"";position:absolute;left:0;bottom:-1px;width:56px;height:2px;background:linear-gradient(90deg,var(--red),var(--gold))}
@media (hover:hover){.qs li:hover{background:rgba(176,141,87,.07)}}
/* books page */
.ed,.panel{box-shadow:0 22px 44px -34px rgba(58,13,12,.55)}
.ed{transition:transform .2s,box-shadow .2s}
@media (hover:hover){.ed:hover{transform:translateY(-3px);box-shadow:0 30px 50px -32px rgba(58,13,12,.6)}}
.tag.live{background:linear-gradient(180deg,#B30C0A,#8E0605);box-shadow:0 6px 14px -8px rgba(122,5,4,.8)}
/* ideas page */
#ideas .ideas>li{transition:background .15s}
@media (hover:hover){#ideas .ideas>li:hover{background:rgba(176,141,87,.06)}}
@media (max-width:700px){.label::after,.ekicker::after{display:none}html:not([lang^=zh]) .art .body>p:first-of-type::first-letter{font-size:2.6em}}
"""
SUB_BLOCK = "<!--premium--><style>" + SUB.strip() + "</style><!--/premium-->"
HOME = {"index.html", "zh/index.html"}


def sync_pages():
    """put the shared layer at the end of every built page except the two homepages (they have the fuller one above)"""
    import glob
    n = 0
    for f in sorted(glob.glob("**/index.html", recursive=True)):
        f = f.replace("\\", "/")
        if f in HOME or f.startswith(("agents/", "api/", "node_modules/")):
            continue
        s = open(f, encoding="utf-8").read()
        if "</body>" not in s or 'http-equiv="refresh"' in s:  # redirect stubs stay as they are
            continue
        t = re.sub(r"<!--premium-->.*?<!--/premium-->\n?", "", s, flags=re.S).replace("</body>", SUB_BLOCK + "\n</body>", 1)
        if t != s:
            open(f, "w", encoding="utf-8").write(t)
            n += 1
    print("premium pages", n)


if __name__ == "__main__":
    sync_pages()
