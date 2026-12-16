import os, re, shutil, subprocess, sys, zipfile
from urllib.parse import urljoin
UA='Mozilla/5.0 (Linux; Android 15; SM-S928B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.135 Mobile Safari/537.36'
def run(cmd):
    print('+',' '.join(cmd)[:200],flush=True)
    return subprocess.run(cmd,capture_output=True,text=True)
def names(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception as e:
        return ['zip-err '+str(e)]
def upload(fn):
    for label,url in [('TMPFILES','https://tmpfiles.org/api/v1/upload'),('TEMPSH','https://temp.sh/upload')]:
        u=run(['curl','-s','-A',UA,'-F','file=@'+fn,url])
        print('UPLOAD',label,fn,u.stdout.strip())
def check(label,fn):
    if not os.path.exists(fn):
        return False
    ns=names(fn)
    print(label,'size',os.path.getsize(fn),ns[:12])
    if os.path.getsize(fn)>100000000 and 'AndroidManifest.xml' in ns and any('arm64' in n for n in ns):
        shutil.copy(fn,'roblox.apk')
        upload('roblox.apk')
        return True
    return False
def try_url(label,url,ref=''):
    fn=label+'.bin'
    cmd=['curl','-sL','--max-time','240','-A',UA,'-o',fn,'-w','%{http_code} %{size_download} %{url_effective}',url]
    if ref:
        cmd[2:2]=['-e',ref]
    r=run(cmd)
    print(label,r.stdout[:300])
    return check(label,fn)
def fetch(url):
    r=run(['curl','-sL','--max-time','60','-A',UA,url])
    print('FETCH',url,len(r.stdout))
    return r.stdout
def scrape(label,url,depth=0):
    html=fetch(url)
    for kw in ['download-button','data-url','dw.uptodown','dlapk','turnstile','apk-download','btn-download']:
        for m in re.finditer(kw,html):
            print(label,'CTX',kw,html[max(0,m.start()-220):m.start()+320].replace('\n',' ')[:540])
            break
    cands=set()
    for m in re.findall(r'(?:href|src|data-[a-z-]+|action)="([^"]+)"',html):
        low=m.lower()
        if any(k in low for k in ['download','.apk','dw.uptodown','dlapk']) and not low.endswith(('.css','.js','.png','.jpg','.svg','.ico')):
            cands.add(urljoin(url,m))
    for c in sorted(cands):
        print(label,'CAND',c[:250])
    for i,c in enumerate(sorted(cands)):
        if try_url(label+str(i),c,url):
            return True
        if depth<1 and os.path.exists(label+str(i)+'.bin') and os.path.getsize(label+str(i)+'.bin')<500000:
            if scrape(label+'d'+str(i),c,depth+1):
                return True
    return False
for label,url in [('androidapks','https://roblox.androidapks.com/download/'),('uptodown','https://roblox.en.uptodown.com/android/download'),('apkcombo','https://apkcombo.com/roblox/com.roblox.client/old-versions/2.749.1427/')]:
    if scrape(label,url):
        sys.exit(0)
print('DEEP FAILED')
