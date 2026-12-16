import os, re, shutil, subprocess, sys, zipfile, uuid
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
    u=run(['curl','-s','-A',UA,'-F','file=@'+fn,'https://tmpfiles.org/api/v1/upload'])
    print('UPLOAD TMPFILES',fn,u.stdout.strip())
    u=run(['curl','-s','-A',UA,'-F','file=@'+fn,'https://temp.sh/upload'])
    print('UPLOAD TEMPSH',fn,u.stdout.strip())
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
    cmd=['curl','-sL','--max-time','180','-A',UA,'-o',fn,'-w','%{http_code} %{size_download} %{url_effective}',url]
    if ref:
        cmd[2:2]=['-e',ref]
    r=run(cmd)
    print(label,r.stdout[:300])
    return check(label,fn)
def fetch(url):
    r=run(['curl','-sL','--max-time','60','-A',UA,'-w','\nHTTP %{http_code} %{size_download} %{url_effective}',url])
    print(url,r.stdout[-200:])
    return r.stdout
pages=[
 ('techspot','https://www.techspot.com/downloads/7256-roblox-apk.html'),
 ('androidapksfree','https://androidapksfree.com/roblox/com.roblox.client/'),
 ('apkfab','https://apkfab.com/roblox/com.roblox.client'),
 ('apksfree','https://apksfree.com/roblox/com.roblox.client/'),
 ('apkgold','https://apk.gold/com.roblox.client'),
 ('apkhere','https://www.apkhere.com/app/com.roblox.client'),
 ('apkmonk','https://www.apkmonk.com/app/com.roblox.client/'),
 ('uptodown','https://roblox.en.uptodown.com/android/download'),
]
for label,url in pages:
    html=fetch(url)
    cands=set()
    for m in re.findall(r'(?:href|src|data-[a-z-]+)="([^"]+)"',html):
        if any(k in m.lower() for k in ['download','.apk','dw.uptodown','dlapk']):
            cands.add(urljoin(url,m))
    for m in re.findall(r'https?://[^"\'<> ]+',html):
        if any(k in m.lower() for k in ['dw.uptodown','dlapk','.apk']):
            cands.add(m)
    for c in sorted(cands)[:25]:
        print(label,'CAND',c[:250])
    for i,c in enumerate(sorted(cands)):
        if c.rstrip('/').endswith(('.html','.png','.jpg','.svg')):
            continue
        if try_url(label+str(i),c,url):
            sys.exit(0)
print('MIRRORS FAILED')
