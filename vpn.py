#!/usr/bin/env python3
import subprocess, time, base64, csv, io, json, socket, os, random, struct
def run(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)
def route_exception():
    r = run('ip', 'route', 'show', 'default')
    print('default route', r.stdout.strip(), flush=True)
    parts = r.stdout.split()
    if 'via' not in parts:
        return
    gw = parts[parts.index('via') + 1]
    dev = parts[parts.index('dev') + 1] if 'dev' in parts else 'eth0'
    for host in ['api.github.com', 'github.com', 'uploads.github.com', 'objects.githubusercontent.com', 'release-assets.githubusercontent.com']:
        try:
            ips = set(x[4][0] for x in socket.getaddrinfo(host, 443, socket.AF_INET))
        except Exception as e:
            print('dns fail', host, e, flush=True); continue
        for ip in ips:
            run('sudo', 'ip', 'route', 'add', ip, 'via', gw, 'dev', dev)
            print('route exception', host, ip, flush=True)
def geo():
    r = run('curl', '-s', '--max-time', '8', 'http://ip-api.com/json')
    try:
        d = json.loads(r.stdout)
        return d.get('countryCode', ''), d.get('city', '') + '/' + d.get('regionName', ''), d.get('query', '')
    except Exception:
        return '', '', r.stdout[:100]
def udp_ok():
    for host, port in [('stun.l.google.com', 19302), ('stun.cloudflare.com', 3478), ('stun1.l.google.com', 19302)]:
        try:
            ip = socket.gethostbyname(host)
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(4)
            tid = os.urandom(12)
            req = struct.pack('>HHI', 0x0001, 0, 0x2112A442) + tid
            s.sendto(req, (ip, port))
            data, _ = s.recvfrom(2048)
            s.close()
            if len(data) >= 20:
                print('udp ok via', host, flush=True)
                return True
        except Exception as e:
            print('udp fail', host, e, flush=True)
    return False
def connect(cfg):
    with open('/tmp/vpn.ovpn', 'w') as f:
        f.write(cfg)
    with open('/tmp/vpn-auth.txt', 'w') as f:
        f.write('vpn\nvpn\n')
    run('sudo', 'pkill', 'openvpn')
    time.sleep(2)
    subprocess.Popen(['sudo', 'openvpn', '--config', '/tmp/vpn.ovpn', '--daemon', '--log', '/tmp/openvpn.log'])
    time.sleep(13)
def main():
    route_exception()
    print('geo before', geo(), 'udp', udp_ok(), flush=True)
    r = run('curl', '-s', '--max-time', '30', 'https://www.vpngate.net/api/iphone/')
    rows = []
    for line in r.stdout.splitlines():
        if line.startswith('#') or line.startswith('*') or ',' not in line:
            continue
        try:
            row = next(csv.reader(io.StringIO(line)))
        except Exception:
            continue
        if len(row) >= 15 and row[6] == 'KR':
            rows.append(row)
    print('KR servers', len(rows), flush=True)
    random.shuffle(rows)
    fallback = None
    seoul_noudp = None
    for i, row in enumerate(rows[:20]):
        cfg = base64.b64decode(row[14]).decode('utf-8', 'ignore')
        cfg = cfg.replace('auth-user-pass', 'auth-user-pass /tmp/vpn-auth.txt')
        cfg += '\nscript-security 2\nup /etc/openvpn/update-resolv-conf\ndown /etc/openvpn/update-resolv-conf\n'
        proto = [l.strip() for l in cfg.splitlines() if l.strip().startswith(('proto', 'remote '))]
        connect(cfg)
        cc, city, ip = geo()
        u = udp_ok() if cc == 'KR' else False
        print('try', i, row[0], proto, cc, city, ip, 'udp', u, flush=True)
        if cc == 'KR' and u and any(k in city for k in ('Seoul','Incheon','Daejeon','Gwangju','Jeju','Sejong','Suwon','Seongnam','Cheongju','Jeonju','Chuncheon','Gangwon','Chungcheong','Jeolla','Gyeonggi','Miryang','Geoje','Tongyeong','Sacheon')):
            print('SEOUL-OK', ip, flush=True)
            return 0
        if cc == 'KR' and u and fallback is None:
            fallback = (row, cfg)
        if cc == 'KR' and any(k in city for k in ('Seoul','Incheon','Daejeon','Gwangju','Jeju','Sejong','Suwon','Seongnam','Cheongju','Jeonju','Chuncheon','Gangwon','Chungcheong','Jeolla','Gyeonggi')) and seoul_noudp is None:
            seoul_noudp = (row, cfg)
    for name, fb in [('KR-FALLBACK', fallback), ('SEOUL-NOUDP', seoul_noudp)]:
        if fb:
            row, cfg = fb
            connect(cfg)
            print(name, geo(), 'udp', udp_ok(), flush=True)
            return 0
    print('VPN-FAIL', geo(), flush=True)
    return 1
if __name__ == '__main__':
    raise SystemExit(main())
