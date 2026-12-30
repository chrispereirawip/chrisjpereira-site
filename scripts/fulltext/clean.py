"""raw.json -> chrisjpereira-site/data/fulltext.json (one record per piece, keyed by its position-independent id)."""
import json,re,html,sys,hashlib
from bs4 import BeautifulSoup
S='/home/claude/chrisjpereira-site/'
W=json.load(open(S+'data/writing.json')); raw=json.load(open('raw.json'))
plain=lambda h:html.unescape(re.sub('<[^>]+>','',h)).strip()
def wid(w): return 'w-'+hashlib.sha1((w[4] or (w[1]+w[2])).encode()).hexdigest()[:8]
def slug(t): return re.sub(r'-+','-',re.sub(r"[^a-z0-9]+",'-',t.lower().replace("'","").replace("’",""))).strip('-')[:70].strip('-')
BIO=re.compile(r'^(关注美讯iMpact|往期推荐|注册后即可下载|联系我或美讯|美讯\s*(iMpact)?\s*创始人|来源公众号|Global Connect Show\s*创始人|中国企业国际化领域的|曾任华为|关注[“"]美讯彭家荣|全球化品牌信任促进会|彭家荣.{0,12}(Chris|简介)|关于(作者|彭家荣)|作者简介|本文由 @)')
out={}
for i,w in enumerate(W):
    r=raw.get(str(i)); B=[]
    if i in(53,67,70,73):
        b=BeautifulSoup(open(f'linkedin/{i}.html',encoding='utf8',errors='ignore'),'lxml')
        n=b.select_one('[data-test-id="main-feed-activity-card__commentary"]') or b.select_one('.attributed-text-segment-list__content')
        B=[['p',html.escape(x.strip(),quote=False)] for x in n.get_text().split('\n') if x.strip()]; r={'src':'linkedin'}
    elif i==71:
        b=BeautifulSoup(open('linkedin/71.html',encoding='utf8',errors='ignore'),'lxml'); m=b.find('meta',{'property':'og:description'})
        print('71 len',len(m['content']),repr(m['content'][-160:])); B=[['p',html.escape(x.strip(),quote=False)] for x in m['content'].split('\n') if x.strip()]; r={'src':'linkedin'}
    elif r:
        prev=None
        for x in r['blocks']:
            if x[0]=='img': prev='img'; continue
            if x[0] in('p','h'):
                t=plain(x[1])
                if prev=='img' and r['src'] in('wechat','qizan') and x[0]=='p' and len(t)<60 and not re.search(r'[。！？…：:]$',t): prev='cap'; continue
                if x[0]=='p' and re.fullmatch(r'\s*<strong>.*</strong>\s*',x[1]) and x[1].count('<strong>')==1 and len(t)<(40 if r['src'] in('wechat','qizan') else 110): x=['h',x[1]]
                if r['src'] in('wechat','qizan') and x[0]=='p' and 3<len(t)<=34 and '<a ' not in x[1] and not re.search(r'[。！？…：:；，、）)”.!?]$|^（',t) and not re.search(r'[。；]',t): x=['h',x[1]]
                if re.search(r'^(点击文章下方|Insights from China also comes out|Photos?:|点击[“"]阅读原文|关注彭家荣)',t): continue
                if r['src'] in('wechat','qizan') and x[0]=='h' and len(t)>45: x=['p',x[1]]
                if x[0]=='h': x=['h',re.sub(r'</?strong>','',x[1])]
            B.append(x[:2]); prev=x[0]
        if r['src'] in('wechat','qizan'):
            for k in range(max(0,len(B)-32),len(B)):
                if B[k][0] in('p','h') and BIO.search(plain(B[k][1])): B=B[:k]; break
        norm=lambda s:re.sub(r'\W','',s)
        if B and norm(plain(str(B[0][1])))==norm(w[2]): B=B[1:]
        while B and B[-1][0]=='h': B.pop()
    B=[x for x in B if not (x[0]=='p' and re.search(r'^(Send your feedback|Email me feedback)',plain(str(x[1]))))]
    B=[[a,re.sub(r' ?I can be reached at Chris@ecoinst\.ca\.?','',c) if isinstance(c,str) else c] for a,c in B]
    B=[[a,re.sub(r' \| \d+ comments on LinkedIn$','',c) if isinstance(c,str) else c] for a,c in B]
    if not B: print('no text',i,w[0],w[2]); continue
    fix=lambda s:s.replace('incumbants','incumbents').replace('brand iremain','brand is')
    B=[[a,[fix(z) for z in c] if isinstance(c,list) else fix(c)] for a,c in B]
    zh=bool(re.search('[一-鿿]',w[2])) and w[1] in('WeChat','Qizan')
    by=[a for a in r.get('by',[])]
    out[wid(w)]={'slug':slug(w[6] if zh else w[2]),'lang':'zh' if zh else 'en','by':by,'title':w[2],'blocks':B}
sl=[(o['lang'],o['slug']) for o in out.values()]; assert len(set(sl))==len(sl),[x for x in sl if sl.count(x)>1]
json.dump(out,open(S+'data/fulltext.json','w'),ensure_ascii=False,indent=1); print(len(out))
for k,o in out.items():
    print(o['lang'],o['slug'],len(o['blocks']),'|',plain(str(o['blocks'][-1][1]))[-70:],'|',o['by'] if len(o['by'])>1 else '')
