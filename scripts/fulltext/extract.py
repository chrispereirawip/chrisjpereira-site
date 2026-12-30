import json,re,glob,os,html
from bs4 import BeautifulSoup,NavigableString
W=json.load(open('/home/claude/chrisjpereira-site/data/writing.json'))
KEEP={'p','h2','h3','h4','ul','ol','li','blockquote','strong','em','a','br'}
def inl(n):
    o=''
    for c in n.children:
        if isinstance(c,NavigableString):
            if type(c) is NavigableString: o+=html.escape(str(c),quote=False)
            continue
        t=c.name
        if t in('script','style','svg','button','img','picture','input'): continue
        x=inl(c)
        if t in('strong','b') and x.strip(): x='<strong>'+x+'</strong>'
        elif t in('em','i') and x.strip(): x='<em>'+x+'</em>'
        elif t=='br': x='<br>'
        elif t=='a' and (c.get('href') or '').startswith('http') and x.strip():
            u=c['href']
            m=re.search(r'linkedin\.com/redir/redirect\?url=([^&]+)',u)
            if m:
                from urllib.parse import unquote; u=unquote(m.group(1))
            u=re.sub(r'[?&](trk|utm_\w+)=[^&]*','',u)
            x='<a href="'+html.escape(u)+'">'+x+'</a>'
        o+=x
    return re.sub(r'[ \t\n\xa0]+',' ',o)
BLK={'p','h1','h2','h3','h4','h5','ul','ol','blockquote','figure','hr'}
def blocks(n,out):
    for c in n.children:
        if isinstance(c,NavigableString):
            if type(c) is NavigableString and c.strip(): out.append(['p',html.escape(c.strip(),quote=False)])
            continue
        t=c.name; cl=' '.join(c.get('class') or [])
        if t in('script','style','svg','button','form','input','template') or re.search('button-wrapper|subscription|preamble|cta-caption|directMessage|captioned-button|share|contextual-sign|modal',cl): continue
        if t=='figure' or 'captioned-image' in cl:
            im=c.find('img'); cap=c.find('figcaption')
            if im: out.append(['img',im.get('data-delayed-url') or im.get('src'),cap.get_text(' ',strip=True) if cap else '',im.get('alt') or ''])
            continue
        if t=='blockquote' or 'pullquote' in cl:
            sub=[];blocks(c,sub)
            out.append(['quote',[s[1] for s in sub if s[0] in('p','h')] or [inl(c)]]); continue
        if t in('ul','ol'): out.append([t,[inl(l).strip() for l in c.find_all('li',recursive=False)]]); continue
        if t in('h1','h2','h3','h4','h5'):
            x=inl(c).strip()
            if x: out.append(['h',x])
            continue
        if t=='p' or not c.find(list(BLK|{'section','div'})):
            if c.find('img') and not c.get_text(strip=True): out.append(['img',c.find('img').get('data-src') or c.find('img').get('src'),'','']); continue
            x=inl(c).strip()
            for y in re.split(r'(?:<br>\s*){2,}',x):
                y=re.sub(r'^(<br>\s*)+|(\s*<br>)+$','',y).strip()
                if re.sub('<[^>]+>','',y).strip(): out.append(['p',y])
            continue
        blocks(c,out)
res={}
for i,x in enumerate(W):
    src=None;out=[];meta={}
    subs=[u for u in (x[4],x[7] if len(x)>7 else '') if u and 'substack.com/p/' in str(u)]
    if subs:
        s=subs[0].split('/p/')[1].split('?')[0]; d=json.load(open(f'substack/{s}.json'))
        b=BeautifulSoup(d['body_html'],'lxml').body; meta={'by':[a['name'] for a in d['publishedBylines']],'cover':d.get('cover_image'),'sub':d.get('subtitle')}; src='substack'; blocks(b,out)
    elif os.path.exists(f'linkedin/{i}.html'):
        b=BeautifulSoup(open(f'linkedin/{i}.html',encoding='utf8',errors='ignore'),'lxml')
        n=b.select_one('[data-test-id="article-content-blocks"], .article-main__content, article .article-content, .article-content') or b.select_one('[data-test-id="main-feed-activity-card__commentary"], .attributed-text-segment-list__content')
        src='linkedin'
        if n: blocks(n,out) if n.name!='p' else out.append(['p',inl(n)])
    elif os.path.exists(f'wechat/{i}.html'):
        b=BeautifulSoup(open(f'wechat/{i}.html',encoding='utf8',errors='ignore'),'lxml'); src='wechat'; blocks(b.select_one('#js_content'),out)
    elif os.path.exists(f'qizan/{i}.html'):
        b=BeautifulSoup(open(f'qizan/{i}.html',encoding='utf8',errors='ignore'),'lxml'); src='qizan'; blocks(b.select_one('.entry-content'),out)
    if out: res[i]={'src':src,'blocks':out,**meta}
    txt=sum(len(re.sub('<[^>]+>','',str(o[1]))) for o in out if o[0]!='img')
    print(i,src,len(out),txt,sum(o[0]=='img' for o in out),x[2][:34])
json.dump(res,open('raw.json','w'),ensure_ascii=False,indent=1)
