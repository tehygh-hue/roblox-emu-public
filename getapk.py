import glob, json, os, shutil, subprocess, sys, zipfile
UA='Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36'
def run(cmd,show=True):
    r=subprocess.run(cmd,capture_output=True,text=True)
    if show:
        print('+',' '.join(cmd)[:160]); print((r.stdout+r.stderr)[-2500:])
    return r
def fetch(url):
    return run(['curl','-sL','--max-time','60','-A',UA,url],False).stdout
def upload(fn):
    u=run(['curl','-s','-A',UA,'-F','file=@'+fn,'https://tmpfiles.org/api/v1/upload'],False)
    print('UPLOAD',fn,u.stdout.strip())
def walk(o,out):
    if isinstance(o,dict):
        if o.get('package')=='com.roblox.client':
            out.append(o)
        for v in o.values():
            walk(v,out)
    elif isinstance(o,list):
        for v in o:
            walk(v,out)
best=[]
for q in ['com.roblox.client','roblox']:
    for off in [0,25,50,75,100,125]:
        url='https://ws75.aptoide.com/api/7/apps/search/query='+q+'/limit=25/offset='+str(off)
        try:
            data=json.loads(fetch(url))
        except Exception as e:
            print('APTOIDE ERR',url,e); continue
        found=[]; walk(data,found)
        for a in found:
            f=a.get('file') or {}
            print('APTOIDE',a.get('name'),a.get('vername'),a.get('vercode'),f.get('filesize'),f.get('path'))
            if f.get('path'):
                best.append((int(a.get('vercode') or 0),f['path']))
best=sorted(set(best),reverse=True)
print('APTOIDE BEST',best[:5])
for code,path in best[:3]:
    if code>22294:
        r=run(['curl','-sL','--max-time','300','-A',UA,'-o','roblox.apk','-w','%{http_code} %{size_download}',path])
        print('APTOIDE DL',code,r.stdout)
        if os.path.exists('roblox.apk') and os.path.getsize('roblox.apk')>100000000:
            upload('roblox.apk'); sys.exit(0)
for q in ['roblox+apk','title%3Aroblox+AND+mediatype%3Asoftware']:
    url='https://archive.org/advancedsearch.php?q='+q+'&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=date&sort%5B%5D=date+desc&rows=15&output=json'
    print('ARCHIVE',fetch(url)[:2500])
print('GITHUB SEARCH',fetch('https://api.github.com/search/repositories?q=roblox+apk+in:name&sort=updated&per_page=10')[:2500])
run(['curl','-sL','-o','apkeep','https://github.com/EFForg/apkeep/releases/download/1.1.0/apkeep-x86_64-unknown-linux-gnu'])
run(['chmod','+x','apkeep'])
run(['./apkeep','-a','com.roblox.client','-d','apk-pure','-o','acknowledge_dangers=true,arch=arm64-v8a','out'])
print('OUT',glob.glob('out/**',recursive=True))
xapk=[p for p in glob.glob('out/**',recursive=True) if p.endswith(('.xapk','.zip','.apk'))]
if xapk:
    src=xapk[0]
    print('XAPK',src,os.path.getsize(src),zipfile.ZipFile(src).namelist())
    os.makedirs('splits',exist_ok=True)
    zipfile.ZipFile(src).extractall('splits')
    apks=[p for p in glob.glob('splits/**/*.apk',recursive=True)]
    print('SPLITS',[(p,os.path.getsize(p)) for p in apks])
    with zipfile.ZipFile('roblox.zip','w',zipfile.ZIP_STORED) as z:
        for p in apks:
            z.write(p,os.path.basename(p))
    upload('roblox.zip')
    run(['curl','-sL','-o','apkeditor.jar','https://github.com/REAndroid/APKEditor/releases/download/V1.4.9/APKEditor-1.4.9.jar'])
    run(['java','-jar','apkeditor.jar','m','-i','splits','-o','merged.apk'])
    if os.path.exists('merged.apk'):
        print('MERGED',os.path.getsize('merged.apk'),zipfile.ZipFile('merged.apk').namelist()[:15])
        run(['curl','-sL','-o','signer.jar','https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar'])
        run(['java','-jar','signer.jar','--apks','merged.apk','--out','signed','--overwrite'])
        signed=glob.glob('signed/*.apk')
        print('SIGNED',signed)
        if signed:
            shutil.copy(signed[0],'roblox.apk')
            upload('roblox.apk')
print('DONE')
