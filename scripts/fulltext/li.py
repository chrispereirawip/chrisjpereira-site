import json,subprocess,time,re
w=json.load(open('/home/claude/chrisjpereira-site/data/writing.json'))
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36'
for i,x in enumerate(w):
    if x[1]!='LinkedIn' or not x[4]: continue
    r=subprocess.run(['curl','-sL','-m','30','-A',UA,'-w','\n%{http_code}',x[4]],capture_output=True).stdout
    code=r[-3:].decode(); open(f'linkedin/{i}.html','wb').write(r)
    t=r.decode('utf8','ignore')
    print(i,code,len(r),'article-main' in t or 'article-content' in t, 'attributed-text-segment-list' in t, x[2][:40],flush=True)
    if code in('429','403','401','999'): print('STOP'); break
    time.sleep(6)
