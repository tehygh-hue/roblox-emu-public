#!/usr/bin/env python3
import subprocess, os, time, json, sys
REPO = os.environ.get('GITHUB_REPOSITORY', 'tehygh-hue/roblox-emu-public')
OWNER = REPO.split('/')[0]
ISSUE = os.environ.get('ISSUE', '1')
MINUTES = int(os.environ.get('MINUTES', '110'))
def run(*a):
    return subprocess.run(a, capture_output=True, text=True)
def comment(msg):
    run('gh', 'issue', 'comment', ISSUE, '-R', REPO, '-b', msg)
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
    r = run('gh', 'api', 'repos/' + REPO + '/issues/' + ISSUE + '/comments?per_page=100')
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
        run('adb', 'shell', 'input', 'keyevent', parts[1]); time.sleep(1); return 'key'
    if c == 'wait' and len(parts) == 2:
        time.sleep(min(int(parts[1]), 300)); return 'waited'
    if c == 'shot':
        return 'shot'
    if c == 'launch':
        run('adb', 'shell', 'monkey', '-p', 'com.roblox.client', '-c', 'android.intent.category.LAUNCHER', '1'); time.sleep(20); return 'launched'
    if c == 'deeplink' and len(parts) == 2 and parts[1].isdigit():
        run('adb', 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'roblox://placeId=' + parts[1]); time.sleep(5); return 'deeplinked'
    if c == 'vpn':
        r = subprocess.run([sys.executable, 'vpn.py'], capture_output=True, text=True, timeout=900)
        print(r.stdout[-2000:], r.stderr[-500:], flush=True)
        tail = ' | '.join(r.stdout.strip().splitlines()[-3:])
        return 'vpn rc=' + str(r.returncode) + ' ' + tail[:300]
    if c == 'killvpn':
        run('sudo', 'pkill', 'openvpn'); time.sleep(3); return 'vpn killed'
    if c == 'playtest':
        tag = parts[1] if len(parts) > 1 else 'recheck4'
        games = parts[2] if len(parts) > 2 else ''
        r = subprocess.run([sys.executable, 'playtest.py', tag, games], capture_output=True, text=True, timeout=3600)
        print(r.stdout[-3000:], r.stderr[-1000:], flush=True)
        return 'playtest rc=' + str(r.returncode)
    if c == 'quit':
        return 'quit'
    return 'unknown'
def main():
    seen = set(x['id'] for x in comments())
    name, url = shot_upload('ready')
    comment('emu ready ' + name + ' ' + url + '\n\n![ready](' + url + ')')
    start = time.time()
    while time.time() - start < MINUTES * 60:
        time.sleep(10)
        for x in comments():
            if x['id'] in seen:
                continue
            seen.add(x['id'])
            if x.get('user', {}).get('login') != OWNER:
                continue
            body = (x.get('body') or '').strip()
            if not body.startswith('cmd:'):
                continue
            cmd = body[4:].strip()
            print('CMD', cmd, flush=True)
            try:
                res = execute(cmd)
            except Exception as e:
                res = 'error ' + str(e)
            name, url = shot_upload('after')
            comment('ack ' + cmd + ' -> ' + res + ' ' + name + ' ' + url + '\n\n![shot](' + url + ')')
            if res == 'quit':
                return
if __name__ == '__main__':
    main()
