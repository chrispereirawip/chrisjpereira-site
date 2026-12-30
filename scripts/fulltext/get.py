import json,subprocess,time,re,os
w=json.load(open('/home/claude/chrisjpereira-site/data/writing.json'))
def get(u):
    return subprocess.run(['curl','-sL','-m','30','-A','Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36',u],capture_output=True).stdout
for i,x in enumerate(w):
    us=[x[4]]+([x[7]] if len(x)>7 and str(x[7]).startswith('http') else [])
    for u in us:
        if 'substack.com/p/' in (u or ''):
            s=u.split('/p/')[1].split('?')[0]; f=f'substack/{s}.json'
            if os.path.exists(f): continue
            b=get('https://insightsfromchina.substack.com/api/v1/posts/'+s)
            try:
                d=json.loads(b); json.dump(d,open(f,'w')); print(i,s,d.get('audience'),d.get('wordcount'),len(d.get('body_html') or ''),[a['name'] for a in d.get('publishedBylines',[])],(d.get('body_html') or '').count('<img'))
            except Exception as e: print(i,s,'FAIL',b[:80])
            time.sleep(1.5)
        elif 'qizansea' in (u or ''):
            b=get(u); open(f'qizan/{i}.html','wb').write(b); print(i,'qizan',len(b)); time.sleep(1.5)
        elif 'mp.weixin' in (u or ''):
            b=get(u); open(f'wechat/{i}.html','wb').write(b); print(i,'wx',len(b),b'js_content' in b, '环境异常'.encode() in b); time.sleep(3)
