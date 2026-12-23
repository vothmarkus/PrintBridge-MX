import ipaddress, json, os, signal, socket, subprocess as sp, time, fcntl, struct
from pathlib import Path
Q = "Samsung_M262x_282x_Series"
def config(base, ip, lan, air, minutes=0, proxy_host=""):
    import re
    alias = ""
    if proxy_host:
        if len(proxy_host) > 253 or not all(
            re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
            for label in proxy_host.split(".")
        ):
            raise ValueError("proxy_host: nur DNS-Name ohne Protokoll, Port oder Pfad")
        alias = f"ServerAlias {proxy_host.lower()}\n"
    assert 'Listen localhost:631' in base and '<Location />' in base
    base = base.replace('Listen localhost:631', f'Listen 127.0.0.1:631\nListen {ip}:631')
    base = base.replace('Browsing Yes', 'Browsing Yes' if air else 'Browsing No')
    base = base.replace('<Location />\n  Order allow,deny', f'''<Location />
  Order allow,deny
  Allow from localhost
  Allow from {lan}''')
    assert f'Allow from {lan}' in base
    return base+f"""
ServerAlias printbridge-mx.local
ServerAlias printbridge-mx
{alias}PreserveJobFiles No
PreserveJobHistory {minutes*60 if minutes else "No"}
MaxJobs 30
MaxRequestSize 104857600
BrowseDNSSDSubTypes _cups,_print,_universal
"""
def route(esp):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.connect((str(esp),9100))
        ip=s.getsockname()[0]
        for line in Path("/proc/net/dev").read_text().splitlines()[2:]:
            name=line.split(":")[0].strip()
            try:
                data=fcntl.ioctl(s,0x8915,struct.pack('256s',name.encode()))
            except OSError:
                continue
            if socket.inet_ntoa(data[20:24])==ip:
                return ip,name
    raise RuntimeError('Kein LAN-Interface zum ESP gefunden')
def log_cups(stream):
    import re
    for raw in stream:
        line = raw.decode('utf-8', 'replace').rstrip()
        # Forward normal scheduler warnings, but strip users and URLs from access lines.
        if re.match(r'^[A-Za-z] \[', line):
            print(line)
            continue
        match = re.match(r'^(\S+) \S+ .*? \[([^]]+)\] "([A-Z]+) (\S+) HTTP/[\d.]+" (\d{3}) \S+(?: ([\w.-]+) ([\w.-]+))?', line)
        if not match:
            continue
        host, stamp, method, path, status, op, result = match.groups()
        if host in ('localhost', '127.0.0.1', '::1'):
            continue
        target = Q if path == '/printers/' + Q else 'anderer Pfad'
        print(f'[IPP] {stamp} {host} {method} {target} HTTP {status} {op or "-"} {result or "-"}')

def main():
    opts=json.loads(Path('/data/options.json').read_text())
    esp=ipaddress.IPv4Address(opts['esp_ip'])
    lan=ipaddress.IPv4Network(opts['lan'])
    if not esp.is_private or esp.is_loopback or esp.is_link_local or not lan.is_private or lan.prefixlen<8:
        raise ValueError('Private IPv4-Adresse und privates LAN in CIDR-Schreibweise angeben')
    ip,iface=route(esp)
    air=opts['airprint']
    minutes=int(opts.get('verlauf_minuten',0))
    if not 0<=minutes<=1440: raise ValueError('Ungültige Verlaufsdauer')
    print(f'CUPS-Verlauf: {minutes} min, Druckdateien nach Abschluss löschen')
    print(f'IPP ipp://{ip}:631/printers/{Q} | LAN {lan} | ESP {esp}:9100')
    for d in ['/run/cups','/run/dbus','/run/avahi-daemon']:
        Path(d).mkdir(exist_ok=True,parents=True)
    Path('/etc/cups/cupsd.conf').write_text(config(Path('/usr/share/cups/cupsd.conf.default').read_text(),ip,lan,air,minutes,opts.get('proxy_host') or ''))
    diag = opts.get('ipp_diagnose', False)
    if diag:
        with Path('/etc/cups/cupsd.conf').open('a') as out:
            out.write('AccessLogLevel all\n')
    files=Path('/etc/cups/cups-files.conf')
    settings = files.read_text().replace('ErrorLog /var/log/cups/error_log','ErrorLog stderr')
    settings = '\n'.join(line for line in settings.splitlines() if line.strip() != 'AccessLog stderr')
    files.write_text(settings + ('\nAccessLog stderr\n' if diag else '\n'))
    sp.run(['cupsd','-t'],check=True)
    if air:
        Path('/etc/avahi/avahi-daemon.conf').write_text(f"""[server]
host-name=printbridge-mx
allow-interfaces={iface}
use-ipv6=no
[wide-area]
enable-wide-area=no
[publish]
publish-workstation=no
""")
        sp.run(['dbus-uuidgen','--ensure'],check=True)
        for f in ['/run/dbus/pid','/run/dbus/system_bus_socket','/run/avahi-daemon/pid']:
            Path(f).unlink(missing_ok=True)
        sp.run(['dbus-daemon','--system','--fork'],check=True)
        sp.run(['avahi-daemon','--daemonize','--no-chroot','--no-rlimits'],check=True)
    os.environ['CUPS_SERVER']='/run/cups/cups.sock'
    p=sp.Popen(['cupsd','-f'], stderr=sp.PIPE if diag else None)
    if diag:
        import threading
        threading.Thread(target=log_cups, args=(p.stderr,), daemon=True).start()
        print('[IPP] Diagnose aktiv. Zum Vergleich die CUPS-Druckerseite vom Handy öffnen.')
    try:
        for i in range(60):
            if p.poll() is not None:
                raise RuntimeError('CUPS beendet. Ist Port 631 belegt?')
            if Path(os.environ['CUPS_SERVER']).exists() and sp.run(['lpstat','-r'],capture_output=True).returncode==0:
                break
            time.sleep(.25)
        else:
            raise RuntimeError('CUPS antwortet nicht')
        sp.run(['lpadmin','-p',Q,'-E','-D','Samsung PrintBridge MX','-v',f'socket://{esp}:9100',
                '-P','/opt/mx/m262x.ppd','-o','printer-is-shared=true','-o','PageSize=A4',
                '-o','Resolution=600dpi','-o','Duplex=None','-o','printer-error-policy=retry-job'],check=True)
        sp.run(['lpstat','-p',Q,'-v'],check=True)
        if opts.get("wake_signal", False):
            import wake
            wake.launch(Q, str(esp), ip)
        import panel
        try:
            panel.launch(Q,str(esp),ip,minutes)
        except OSError as exc:
            print("Bedienfeld nicht erreichbar, CUPS bleibt aktiv:",exc)
        print('Warteschlange eingerichtet. Ein erfolgreicher Druck muss am Gerät bestätigt werden.')
        raise SystemExit(p.wait())
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait()
if __name__=='__main__':
    main()
