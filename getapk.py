import glob, os, shutil, subprocess, zipfile
UA='Mozilla/5.0'
def run(cmd,timeout=180):
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
        print('+',' '.join(cmd)[:190]); print((r.stdout+r.stderr)[-1200:])
        return r
    except Exception as e:
        print('ERR',cmd[0],e)
base='https://github.com/cloudx-m/roblox-apk-mirror/releases/download/2.749.1427/roblox.apk'
for p in ['https://gh-proxy.com/','https://ghproxy.net/','https://mirror.ghproxy.com/','https://ghps.cc/','https://gh.llkk.cc/','https://ghproxy.homeboyc.cn/','https://hub.gitmirror.com/']:
    run(['curl','-sI','--max-time','20','-A',UA,p+base],30)
run(['curl','-sL','--max-time','180','-A',UA,'-o','orig.apk','-w','%{http_code} %{size_download}',base])
zin=zipfile.ZipFile('orig.apk')
print('LIBS',sorted(set(n.split('/')[1] for n in zin.namelist() if n.startswith('lib/') and len(n.split('/'))>2)))
with zipfile.ZipFile('stripped.apk','w',zipfile.ZIP_DEFLATED) as z:
    for item in zin.infolist():
        n=item.filename
        if n.startswith('lib/') and not n.startswith('lib/arm64-v8a/'):
            continue
        if n.startswith('META-INF/'):
            continue
        z.writestr(item,zin.read(n))
print('STRIPPED',os.path.getsize('stripped.apk'))
run(['curl','-sL','--max-time','60','-o','signer.jar','https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar'])
run(['java','-jar','signer.jar','--apks','stripped.apk','--out','signed','--overwrite'])
signed=glob.glob('signed/*.apk')
print('SIGNED',signed)
if signed:
    shutil.copy(signed[0],'roblox.apk')
    print('ROBLOXAPK',os.path.getsize('roblox.apk'))
    r=run(['curl','-s','--max-time','240','-A',UA,'-F','file=@roblox.apk','https://tmpfiles.org/api/v1/upload'],260)
    if r:
        print('UPLOAD TMPFILES',r.stdout.strip())
print('DONE')
