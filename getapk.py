import hashlib, os, subprocess, zipfile
UA='Mozilla/5.0'
def run(cmd):
    r=subprocess.run(cmd,capture_output=True,text=True)
    print('+',' '.join(cmd)[:180]); print((r.stdout+r.stderr)[-2000:])
    return r
url='https://github.com/cloudx-m/roblox-apk-mirror/releases/download/2.749.1427/roblox.apk'
run(['curl','-sL','--max-time','300','-A',UA,'-o','roblox.apk','-w','%{http_code} %{size_download} %{url_effective}',url])
print('SIZE',os.path.getsize('roblox.apk'))
print('SHA256',hashlib.sha256(open('roblox.apk','rb').read()).hexdigest())
ns=zipfile.ZipFile('roblox.apk').namelist()
print('ENTRIES',len(ns),[n for n in ns if 'arm64' in n][:5],'AndroidManifest.xml' in ns)
for label,u in [('TMPFILES','https://tmpfiles.org/api/v1/upload'),('TEMPSH','https://temp.sh/upload')]:
    r=run(['curl','-s','--max-time','300','-A',UA,'-F','file=@roblox.apk',u])
    print('UPLOAD',label,r.stdout.strip())
print('DONE')
