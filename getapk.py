import os, re, subprocess, sys, zipfile
UA='Mozilla/5.0 (Linux; Android 15; SM-S928B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.135 Mobile Safari/537.36'
def run(cmd):
    print('+', ' '.join(cmd)[:220], flush=True)
    return subprocess.run(cmd, capture_output=True, text=True)
def names(p):
    try:
        return zipfile.ZipFile(p).namelist()
    except Exception as e:
        return ['zip-err '+str(e)]
def try_url(label,url,ref=''):
    fn=label+'.bin'
    cmd=['curl','-sL','-A',UA,'-o',fn,'-w','%{http_code} %{size_download} %{url_effective}',url]
    if ref:
        cmd[2:2]=['-e',ref]
    r=run(cmd)
    print(label, r.stdout, r.stderr[:200])
    if os.path.exists(fn):
        print(label,'size',os.path.getsize(fn),names(fn)[:15])
        if os.path.getsize(fn)>100000000 and any('arm64' in n for n in names(fn)) and 'AndroidManifest.xml' in names(fn):
            os.rename(fn,'roblox.apk')
            u=run(['curl','-s','-A',UA,'-F','file=@roblox.apk','https://temp.sh/upload'])
            print('UPLOAD TEMPSH roblox.apk',u.stdout.strip())
            return True
    return False
def fetch(label,url):
    r=run(['curl','-sL','-A',UA,'-w','\nHTTP %{http_code} %{size_download} %{url_effective}',url])
    print(label, r.stdout[-300:])
    return r.stdout
# APKMirror direct
if try_url('apkmirror','https://www.apkmirror.com/wp-content/themes/APKMirror/download.php?id=17729520&key=c3713f8433e48ca3c2c66557dbdf6e76b3941ffd&forcebaseapk=true','https://www.apkmirror.com/apk/roblox-corporation/roblox/roblox-2-749-1427-release/roblox-2-749-1427-android-apk-download/'):
    sys.exit(0)
# APKCombo page scrape
html=fetch('apkcombo','https://apkcombo.com/roblox/com.roblox.client/old-versions/2.749.1427/')
for m in sorted(set(re.findall(r'https?://[^"\'<> ]+',html))):
    if any(k in m for k in ['dlapk','download','apk']):
        print('APKCOMBO URL',m[:250])
for m in sorted(set(re.findall(r'(?:href|data-[a-z-]+)="([^"]+)"',html))):
    if 'download' in m:
        print('APKCOMBO HREF',m[:250])
# Uptodown scrape
for u in ['https://roblox.en.uptodown.com/android/download','https://roblox.en.uptodown.com/android']:
    html=fetch('uptodown',u)
    for m in sorted(set(re.findall(r'https?://[^"\'<> ]+',html))):
        if 'dw.uptodown' in m or 'download' in m:
            print('UPTODOWN URL',m[:250])
    for m in sorted(set(re.findall(r'data-url="([^"]+)"',html))):
        print('UPTODOWN DATAURL',m[:250])
# Xiaomi / Huawei pages
for label,u in [('xiaomi','https://global.app.mi.com/details?id=com.roblox.client'),('huawei','https://appgallery.huawei.com/search/Roblox')]:
    html=fetch(label,u)
    for m in sorted(set(re.findall(r'https?://[^"\'<> ]+\.apk[^"\'<> ]*',html))):
        print(label,'APKURL',m[:250])
print('DONE')
