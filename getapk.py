import os, shutil, subprocess, sys, zipfile
def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    return subprocess.run(cmd, capture_output=True, text=True)
def names(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception as e:
        print('zip err', p, e)
        return []
print(run(['curl','-L','-o','apkeep','https://github.com/EFForg/apkeep/releases/download/1.1.0/apkeep-x86_64-unknown-linux-gnu']).stderr[-500:])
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
        print(m.stdout[-1000:], m.stderr[-1000:])
        for fn in ['roblox.apk','roblox.zip']:
            if os.path.exists(fn):
                print(fn, os.path.getsize(fn))
                u = run(['curl','-s','-F','file=@'+fn,'https://0x0.st'])
                print('UPLOAD0X0', fn, u.stdout.strip(), u.stderr.strip())
                u2 = run(['curl','-s','-F','reqtype=fileupload','-F','fileToUpload=@'+fn,'https://catbox.moe/user/api.php'])
                print('UPLOADCATBOX', fn, u2.stdout.strip(), u2.stderr.strip())
        sys.exit(0)
print('NO ARM64 APK')
sys.exit(1)
