import os, subprocess
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36'
def run(cmd):
    r=subprocess.run(cmd,capture_output=True,text=True)
    print('+',' '.join(cmd)[:200]); print((r.stdout+r.stderr)[-1500:])
    return r
url='https://github.com/cloudx-m/roblox-apk-mirror/releases/download/2.749.1427/roblox.apk'
run(['curl','-sL','--max-time','300','-A',UA,'-o','roblox.apk','-w','%{http_code} %{size_download}',url])
print('SIZE',os.path.getsize('roblox.apk'))
tests=[
 ('LITTERBOX',['curl','-s','--max-time','300','-A',UA,'-F','reqtype=fileupload','-F','time=72h','-F','fileToUpload=@roblox.apk','https://litterbox.catbox.moe/resources/internals/api.php']),
 ('0X0',['curl','-s','--max-time','300','-A',UA,'-F','file=@roblox.apk','https://0x0.st']),
 ('PIXELDRAIN',['curl','-s','--max-time','300','-A',UA,'-T','roblox.apk','https://pixeldrain.com/api/file/roblox.apk']),
 ('BASHUPLOAD',['curl','-s','--max-time','300','-A',UA,'-T','roblox.apk','https://bashupload.com/roblox.apk']),
 ('CATBOX',['curl','-s','--max-time','300','-A',UA,'-F','reqtype=fileupload','-F','fileToUpload=@roblox.apk','https://catbox.moe/user/api.php']),
]
for label,cmd in tests:
    r=run(cmd)
    print('UPLOAD',label,r.stdout.strip()[:500])
print('DONE')
