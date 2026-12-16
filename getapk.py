import os, shutil, subprocess, sys, zipfile, uuid
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    return subprocess.run(cmd, capture_output=True, text=True)
def names(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception as e:
        print('zip err', p, e)
        return []
run(['curl','-L','-o','apkeep','https://github.com/EFForg/apkeep/releases/download/1.1.0/apkeep-x86_64-unknown-linux-gnu'])
os.chmod('apkeep', 0o755)
run(['curl','-L','-o','APKEditor.jar','https://github.com/REAndroid/APKEditor/releases/download/V1.4.9/APKEditor-1.4.9.jar'])
for arch in ['arm64-v8a','universal']:
    shutil.rmtree('out', ignore_errors=True)
    os.makedirs('out', exist_ok=True)
    r = run(['./apkeep','-a','com.roblox.client','-d','apk-pure','-o','acknowledge_dangers=true,arch='+arch,'out'])
    print(arch, r.stdout, r.stderr, 'exit', r.returncode)
    for root, dirs, files in os.walk('out'):
        for f in files:
            print(os.path.join(root,f), os.path.getsize(os.path.join(root,f)), names(os.path.join(root,f))[:30])
shutil.rmtree('out', ignore_errors=True)
os.makedirs('out', exist_ok=True)
r = run(['./apkeep','-a','com.roblox.client','-d','apk-pure','-o','acknowledge_dangers=true,arch=arm64-v8a','out'])
print(r.stdout, r.stderr)
for root, dirs, files in os.walk('out'):
    for f in files:
        p = os.path.join(root, f)
        if os.path.getsize(p) < 50000000:
            continue
        m = run(['java','-jar','APKEditor.jar','m','-i',p,'-o','roblox.apk'])
        print(m.stdout[-500:], m.stderr[-500:])
        with zipfile.ZipFile('bundle.zip','w',zipfile.ZIP_STORED) as z:
            z.write('roblox.apk')
        zin = zipfile.ZipFile(p)
        with zipfile.ZipFile('splits.zip','w',zipfile.ZIP_STORED) as z:
            for n in zin.namelist():
                if n.endswith('.apk'):
                    z.writestr(n, zin.read(n))
        binname = 'rbx'+uuid.uuid4().hex[:16]
        for fn in ['roblox.apk','bundle.zip','splits.zip']:
            print(fn, os.path.getsize(fn))
            u = run(['curl','-s','-A',UA,'-F','file=@'+fn,'https://temp.sh/upload'])
            print('UPLOAD TEMPSH', fn, u.stdout.strip())
            if fn.endswith('.zip'):
                u2 = run(['curl','-s','-A',UA,'-T',fn,'https://filebin.net/'+binname+'/'+fn])
                print('UPLOAD FILEBIN', fn, 'https://filebin.net/'+binname+'/'+fn, u2.stdout.strip()[:200])
        sys.exit(0)
print('NO APK')
sys.exit(1)
