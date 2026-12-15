#!/usr/bin/env python3
import subprocess, time, os, sys, glob
VER = sys.argv[1] if len(sys.argv) > 1 else 'recheck4'
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else None
REPO = os.environ.get('GITHUB_REPOSITORY', 'tehygh-hue/roblox-emu-public')
ISSUE = os.environ.get('ISSUE', '1')
REL = 'evidence'
GAMES = [
    ('nest-raider', '90582796678569'),
    ('brew-rush', '73005504369760'),
    ('relic-restore', '87756453111584'),
    ('echo-catch', '137967216569940'),
]
def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)
def adb(*a):
    return sh('adb', *a)
def tap(x, y):
    adb('shell', 'input', 'tap', str(x), str(y))
def swipe(x1, y1, x2, y2, ms=600):
    adb('shell', 'input', 'swipe', str(x1), str(y1), str(x2), str(y2), str(ms))
def shot(path):
    with open(path, 'wb') as f:
        subprocess.run(['adb', 'exec-out', 'screencap', '-p'], stdout=f)
def upload(files):
    files = [f for f in files if os.path.exists(f) and os.path.getsize(f) > 0]
    if not files:
        return
    sh('gh', 'release', 'create', REL, '-R', REPO, '-t', 'evidence', '-n', 'evidence')
    r = sh('gh', 'release', 'upload', REL, *files, '-R', REPO, '--clobber')
    print('upload', [os.path.basename(f) for f in files], r.returncode, r.stderr[-300:], flush=True)
def comment(msg):
    sh('gh', 'issue', 'comment', ISSUE, '-R', REPO, '-b', msg)
def steps(name):
    s = []
    s += [('w', 60), ('p', 'enter'), ('w', 30), ('p', 'enter2')]
    s += [('t', 640, 500), ('w', 6), ('p', 'start')]
    s += [('s', 200, 580, 200, 430, 900), ('w', 3), ('p', 'move')]
    s += [('s', 900, 300, 700, 300, 500), ('w', 3), ('p', 'cam')]
    s += [('s', 200, 580, 200, 430, 900), ('w', 3), ('p', 'move2')]
    s += [('t', 1150, 560), ('w', 4), ('p', 'act')]
    s += [('s', 200, 580, 260, 430, 900), ('w', 3), ('p', 'move3')]
    s += [('t', 1150, 560), ('w', 20), ('p', 'late')]
    s += [('s', 200, 580, 200, 430, 1200), ('w', 5), ('p', 'end')]
    return s
def main():
    os.makedirs('/tmp/pt', exist_ok=True)
    for name, pid in GAMES:
        if ONLY and name not in ONLY:
            continue
        print('GAME', name, pid, flush=True)
        comment('playtest ' + VER + ' start ' + name)
        adb('shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', 'roblox://placeId=' + pid)
        rec = subprocess.Popen(['adb', 'shell', 'screenrecord', '--time-limit', '260', '/sdcard/pt.mp4'])
        shots = []
        for st in steps(name):
            if st[0] == 'w':
                time.sleep(st[1])
            elif st[0] == 't':
                tap(st[1], st[2])
            elif st[0] == 's':
                swipe(st[1], st[2], st[3], st[4], st[5])
            elif st[0] == 'p':
                p = '/tmp/pt/' + name + '-' + VER + '-' + st[1] + '.png'
                shot(p); shots.append(p)
                print('shot', p, flush=True)
        try:
            rec.wait(timeout=90)
        except Exception:
            rec.kill()
        video = '/tmp/pt/' + name + '-' + VER + '.mp4'
        adb('pull', '/sdcard/pt.mp4', video)
        sheet = '/tmp/pt/' + name + '-' + VER + '-sheet.jpg'
        inputs = []
        for p in shots:
            inputs += ['-i', p]
        n = len(shots)
        fc = ''.join('[%d:v]scale=480:-1[v%d];' % (i, i) for i in range(n))
        fc += ''.join('[v%d]' % i for i in range(n)) + 'xstack=inputs=%d:grid=3x3[v]' % n
        sh('ffmpeg', '-y', *inputs, '-filter_complex', fc, '-map', '[v]', '-frames:v', '1', sheet)
        upload([video, sheet] + shots)
        url = 'https://github.com/' + REPO + '/releases/download/' + REL + '/' + name + '-' + VER + '-sheet.jpg'
        comment('playtest ' + VER + ' done ' + name + ' ' + name + '-' + VER + '.mp4\n\n![' + name + '](' + url + ')')
        adb('shell', 'input', 'keyevent', '4')
        time.sleep(5)
if __name__ == '__main__':
    main()
