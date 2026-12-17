#!/usr/bin/env python3
import subprocess, time, base64, csv, io, json, socket, os, random, struct
def run(*a, **k):
    k.setdefault('timeout', 25)
    try:
        return subprocess.run(a, capture_output=True, text=True, **k)
    except Exception as e:
        return subprocess.CompletedProcess(a, 1, '', str(e))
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
            run('bash','-c',f'echo {ip} {host} | sudo tee -a /etc/hosts')
def geo():
    r = run('curl', '-s', '--max-time', '8', 'http://ip-api.com/json')
    try:
        d = json.loads(r.stdout)
        return d.get('countryCode', ''), d.get('city', '') + '/' + d.get('regionName', ''), d.get('query', '')
    except Exception:
        return '', '', r.stdout[:100]
def udp_ok():
    # IP literals only: DNS through a bad VPN server can hang for minutes.
    for ip, port in [('74.125.250.129', 19302), ('162.159.207.1', 3478), ('74.125.250.130', 19302)]:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(4)
            tid = os.urandom(12)
            req = struct.pack('>HHI', 0x0001, 0, 0x2112A442) + tid
            s.sendto(req, (ip, port))
            data, _ = s.recvfrom(2048)
            s.close()
            if len(data) >= 20 and data[4:8] == struct.pack('>I', 0x2112A442):
                print('udp ok', ip, flush=True)
                return True
        except Exception as e:
            print('udp fail', ip, e, flush=True)
    return False
def connect(cfg):
    run('sudo', 'pkill', 'openvpn')
    time.sleep(2)
    open('/tmp/vpn.ovpn', 'wb').write(base64.b64decode(cfg))
    subprocess.Popen(['sudo', 'openvpn', '--config', '/tmp/vpn.ovpn', '--daemon', '--log', '/tmp/vpn.log', '--connect-timeout', '10', '--connect-retry-max', '1'])
    time.sleep(12)
def main():
    print('before', geo(), 'udp', udp_ok(), flush=True)
    route_exception()
    r = run('curl', '-s', '--max-time', '20', 'https://www.vpngate.net/api/iphone/')
    lines = [l for l in r.stdout.splitlines() if l and not l.startswith('*')]
    rows = list(csv.DictReader(io.StringIO('\n'.join(lines))))
    kr = [x for x in rows if x.get('CountryShort') == 'KR']
    kr.sort(key=lambda x: -int(x.get('Score') or 0))
    print('KR servers', len(kr), flush=True)
    OK = ['Seoul', 'Incheon', 'Suwon', 'Goyang', 'Seongnam', 'Yongin', 'Bucheon', 'Ansan', 'Anyang', 'Namyangju', 'Hwaseong', 'Pyeongtaek', 'Uijeongbu', 'Siheung', 'Paju', 'Gimpo', 'Gwangmyeong', 'Gwangju', 'Gunpo', 'Hanam', 'Osan', 'Icheon', 'Yangju', 'Guri', 'Anseong', 'Pocheon', 'Uiwang', 'Yangpyeong', 'Yeoju', 'Dongducheon', 'Gapyeong', 'Gwacheon', 'Yeoncheon', 'Cheongju', 'Cheonan', 'Jeonju', 'Daejeon', 'Sejong', 'Chuncheon', 'Gangneung', 'Wonju', 'Asan', 'Pohang', 'Gumi', 'Gyeongju', 'Miryang', 'Geoje', 'Tongyeong', 'Sacheon']
    for i, x in enumerate(kr[:12]):
        print('try', i, x.get('IP'), 'score', x.get('Score'), flush=True)
        connect(x['OpenVPN_ConfigData_Base64'])
        cc, city, ip = geo()
        u = udp_ok() if cc == 'KR' else False
        print('try', i, 'geo', cc, city, ip, 'udp', u, flush=True)
        if cc == 'KR' and u and (city.split('/')[0] in OK or i >= 0):
            print('VPN OK', cc, city, ip, flush=True)
            return
    print('VPN FAILED', geo(), flush=True)
if __name__ == '__main__':
    main()
