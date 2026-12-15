#!/usr/bin/env python3
import subprocess, os, time, json, sys
REPO = os.environ.get('GITHUB_REPOSITORY', 'tehygh-hue/roblox-emu-public')
OWNER = REPO.split('/')[0]
MINUTES = int(os.environ.get('MINUTES', '110'))
def run(*a):
    return subprocess.run(a, capture_output=True, text=True)
def comment(msg):
    run('gh', 'issue', 'comment', '1', '-R', REPO, '-b', msg)
def shot_upload(label):
    name = 'shot-' + label + '-' + time.strftime('%H%M%S') + '.png'
    p = '/tmp/' + name
    with open(p, 'wb') as f:
        subprocess.run(['adb', 'exec-out', 'screencap', '-p'], stdout=f)
    run('gh', 'release', 'create', 'evidence', '-R', REPO, '-t', 'evidence', '-n', 'evidence')
    r = run('gh', 'release', 'upload', 'evidence', p, '-R', REPO, '--clobber')
    url = 'https://github.com/' + REPO + '/releases/download/evidence/' + name
    print('SHOT', name, os.path.getsize(p) if os.path.exists(p) else 0, r.returncode, flush=True)
    return name, url
def comments():
    r = run('gh', 'api', 'repos/' + REPO + '/issues/1/comments?per_page=100')
    try:
        return json.loads(r.stdout)
    except Exception:
        print('API_FAIL', r.returncode, r.stderr[-300:], flush=True)
        return []
def execute(cmd):
    parts = cmd.split()
    if not parts:
        return 'empty'
    c = parts[0]
    if c == 'tap' and len(parts) == 3:
        run('adb', 'shell', 'input', 'tap', parts[1], parts[2]); time.sleep(2); return 'tapped'
    if c == 'swipe' and len(parts) == 6:
        run('adb', 'shell', 'input', 'swipe', parts[1], parts[2], parts[3], parts[4], parts[5]); time.sleep(2); return 'swiped'
    if c == 'key' and len(parts) == 2:
        run('adb', 'shell', 'input', 'keyevent', parts[1]); time.sleep(2); return 'key'
    if c == 'wait' and len(parts) == 2:
        time.sleep(min(int(parts[1]), 120)); return 'waited'
    if c == 'shot':
        return 'shot'
    if c == 'launch':
        run('adb', 'shell', 'monkey', '-p', 'com.roblox.client', '-c', 'android.intent.category.LAUNCHER', '1'); time.sleep(20); return 'launched'
    if c == 'deeplink' and len(parts) == 2:
        run('adb', 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'roblox://placeId=' + parts[1]); time.sleep(20); return 'deeplink'
    if c == 'playtest':
        tag = parts[1] if len(parts) > 1 else 'recheck4'
        games = parts[2] if len(parts) > 2 else 'nest-raider,brew-rush,relic-restore,echo-catch'
        r = subprocess.run(['python3', 'playtest.py', tag, games])
        return 'playtest rc=' + str(r.returncode)
    if c == 'quit':
        return 'quit'
    return 'unknown command'
def main():
    name, url = shot_upload('ready')
    comment('emu ready ' + name + ' ' + url)
    last = 0
    for cm in comments():
        last = max(last, cm.get('id', 0))
    deadline = time.time() + MINUTES * 60
    while time.time() < deadline:
        time.sleep(10)
        for cm in comments():
            cid = cm.get('id', 0)
            if cid <= last:
                continue
            last = cid
            user = (cm.get('user') or {}).get('login', '')
            body = (cm.get('body') or '').strip()
            if user != OWNER or not body.startswith('cmd:'):
                continue
            cmd = body[4:].strip()
            print('CMD', cmd, flush=True)
            result = execute(cmd)
            name, url = shot_upload('after')
            comment('ack ' + cmd + ' -> ' + result + ' ' + name + ' ' + url)
            if result == 'quit':
                return
    comment('emu time up')
if __name__ == '__main__':
    main()
