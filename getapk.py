import os, shutil, subprocess, sys, zipfile
def run(cmd):
    print('+', ' '.join(cmd), flush=True)
    return subprocess.run(cmd)
def names(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception as e:
        print('zip err', p, e)
        return []
run(['curl','-L','-o','apkeep','https://github.com/EFForg/apkeep/releases/download/1.1.0/apkeep-x86_64-unknown-linux-gnu'])
os.chmod('apkeep', 0o755)
run(['curl','-L','-o','APKEditor.jar','https://github.com/REAndroid/APKEditor/releases/download/V1.4.9/APKEditor-1.4.9.jar'])
for source in ['apk-pure','apk-combo']:
    shutil.rmtree('out', ignore_errors=True)
    os.makedirs('out', exist_ok=True)
    r = run(['./apkeep','-a','com.roblox.client','-d',source,'-o','arch=arm64-v8a','out'])
    print(source, 'exit', r.returncode)
    for root, dirs, files in os.walk('out'):
        for f in files:
            p = os.path.join(root, f)
            print(p, os.path.getsize(p))
            ns = names(p)
            print(ns[:30])
            if os.path.getsize(p) < 50000000:
                continue
            if any(n.endswith('.apk') for n in ns) and 'AndroidManifest.xml' not in ns:
                if not any('arm64' in n for n in ns):
                    print('no arm64 split in', p)
                    continue
                run(['java','-jar','APKEditor.jar','m','-i',p,'-o','roblox.apk'])
            else:
                if not any('arm64' in n for n in ns):
                    print('no arm64 lib in', p)
                    continue
                shutil.copy(p, 'roblox.apk')
            if os.path.exists('roblox.apk') and os.path.getsize('roblox.apk') > 50000000:
                print('final', os.path.getsize('roblox.apk'))
                sys.exit(0)
print('NO ARM64 APK')
sys.exit(1)
