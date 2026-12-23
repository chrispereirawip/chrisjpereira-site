"""Phone menu for the pages with their own header (Books, Quotes); the homepages and Ideas get theirs from mobile.py.
Added 23 Dec 2026 after the visitor review: on phones these pages had no menu at all."""
CSS = (".menubtn,.nav .mcontact{display:none}"
       "@media (max-width:760px){.bar .wrap{flex-wrap:wrap}.bar .wrap>.btn{display:none}.bar .mark{white-space:nowrap}"
       ".menubtn{display:inline-flex;align-items:center;gap:6px;margin-left:8px;font:600 14px var(--display);color:var(--ink);background:none;border:1px solid var(--hair);border-radius:999px;padding:8px 13px;cursor:pointer}"
       ".menubtn svg{width:16px;height:16px;stroke:currentColor;stroke-width:2;fill:none}"
       ".bar.open .nav{display:flex;order:3;width:100%;flex-direction:column;gap:0;padding:6px 0 10px;white-space:normal;overflow:visible}"
       ".bar.open .nav a{font-size:17px;padding:11px 2px;border-top:1px solid var(--hair)}.nav .mcontact{display:block;color:var(--red)!important;font-weight:600}}"
       "@media (max-width:380px){.bar .mark{font-size:15px;gap:7px}.bar .langsw{padding:5px 8px}.menubtn{padding:7px 10px;margin-left:4px}}")


def html(lang="en"):
    home, menu, contact = ("/zh/", "菜单", "联系") if lang == "zh" else ("/", "Menu", "Contact")
    return ("<style>" + CSS + "</style><script>(function(){var bar=document.querySelector('header.bar'),nav=bar&&bar.querySelector('.nav');if(!nav)return;"
            "var c=document.createElement('a');c.className='mcontact';c.href='" + home + "#contact';c.textContent='" + contact + "';nav.appendChild(c);"
            "var b=document.createElement('button');b.type='button';b.className='menubtn';b.setAttribute('aria-expanded','false');"
            "b.innerHTML='<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M4 7h16M4 12h16M4 17h16\"/></svg>" + menu + "';bar.querySelector('.wrap').appendChild(b);"
            "b.onclick=function(){var o=bar.classList.toggle('open');b.setAttribute('aria-expanded',o?'true':'false')}})();</script>")
