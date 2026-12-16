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
shutil.rmtree('out', ignore_errors=True)
os.makedirs('out', exist_ok=True)
r = run(['./apkeep','-a','com.roblox.client','-d','apk-pure','-o','acknowledge_dangers=true,arch=arm64-v8a','out'])
print(r.stdout, r.stderr, 'exit', r.returncode)
for root, dirs, files in os.walk('out'):
    for f in files:
        p = os.path.join(root, f)
        print(p, os.path.getsize(p), names(p)[:30])
        if os.path.getsize(p) < 50000000:
            continue
        shutil.copy(p, 'roblox.zip')
        m = run(['java','-jar','APKEditor.jar','m','-i',p,'-o','roblox.apk'])
        print(m.stdout[-500:], m.stderr[-500:])
        binname = 'rbx'+uuid.uuid4().hex[:16]
        for fn in ['roblox.apk','roblox.zip']:
            if not os.path.exists(fn):
                continue
            print(fn, os.path.getsize(fn))
            cmds = [
                ('LITTER', ['curl','-s','-A',UA,'-F','reqtype=fileupload','-F','time=72h','-F','fileToUpload=@'+fn,'https://litterbox.catbox.moe/resources/internals/api.php']),
                ('TMPFILES', ['curl','-s','-A',UA,'-F','file=@'+fn,'https://tmpfiles.org/api/v1/upload']),
                ('GOFILE', ['curl','-s','-A',UA,'-F','file=@'+fn,'https://upload.gofile.io/uploadfile']),
                ('FILEBIN', ['curl','-s','-A',UA,'-T',fn,'https://filebin.net/'+binname+'/'+fn]),
                ('TEMPSH', ['curl','-s','-A',UA,'-F','file=@'+fn,'https://temp.sh/upload']),
                ('UGUU', ['curl','-s','-A',UA,'-F','files[]=@'+fn,'https://uguu.se/upload.php']),
            ]
            for label, cmd in cmds:
                u = run(cmd)
                print('UPLOAD', label, fn, u.stdout.strip()[:500], u.stderr.strip()[:200])
        sys.exit(0)
print('NO ARM64 APK')
sys.exit(1)
