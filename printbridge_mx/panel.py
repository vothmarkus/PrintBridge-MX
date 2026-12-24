import wake
import discovery
import html, secrets, threading, time, subprocess as sp
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

class Panel(HTTPServer):
    def verify_request(self,request,address):
        request.settimeout(5)
        return address[0]=='172.30.32.2'

def command(*args):
    try:
        p=sp.run(args,timeout=10,capture_output=True,text=True,errors='replace')
        return p.returncode==0,(p.stdout or p.stderr).strip()
    except (OSError,sp.TimeoutExpired) as e:
        return False,str(e)

def queue_status(queue):
    try:
        import cups
        client = cups.Connection(host="/run/cups/cups.sock")
        attrs = client.getPrinterAttributes(name=queue, requested_attributes=[
            "printer-state", "printer-is-accepting-jobs", "printer-state-message"])
    except (ImportError, RuntimeError, OSError):
        return command("lpstat", "-p", queue)[1]
    except cups.IPPError:
        return "CUPS-Status nicht abrufbar"
    return format_status(attrs)


def format_status(attrs):
    state = {3: "Leerlauf", 4: "In Bearbeitung", 5: "Angehalten"}.get(
        attrs.get("printer-state"), "Status unbekannt")
    accepting = {True: "nimmt Aufträge an", False: "nimmt keine Aufträge an"}.get(
        attrs.get("printer-is-accepting-jobs"), "Auftragsannahme unbekannt")
    return " · ".join(filter(None, (state, accepting, attrs.get("printer-state-message"))))


class Page(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path.split('?')[0]!='/':
            return self.send_error(404)
        s=self.server
        ok,jobs=command('lpstat','-W','not-completed','-o',s.queue)
        ids=[line.split()[0] for line in jobs.splitlines() if line.strip()] if ok else []
        active=', '.join(ids) if ids else ('Keine offenen Aufträge' if ok else 'Abfrage fehlgeschlagen: '+jobs)
        state=queue_status(s.queue)
        history='Ausgeschaltet. In der App „Auftragsverlauf (Minuten)“ einstellen.'
        if s.minutes:
            valid,rows=command('lpstat','-W','completed','-o',s.queue)
            numbers=[row.split()[0][len(s.queue)+1:] for row in rows.splitlines() if row.startswith(s.queue+'-')]
            numbers=sorted([int(n) for n in numbers if n.isdecimal()],reverse=True)
            history=(f'{s.minutes} Min. · '+(', '.join('#'+str(n) for n in numbers) or 'Keine beendeten Aufträge')) if valid else 'Verlauf nicht abrufbar'
        diag = ''
        if discovery.snapshot:
            diag = ('<section><details><summary>IPP und Netzwerkerkennung beim Start</summary>'
                    '<pre>' + html.escape(discovery.snapshot) + '</pre>'
                    '<small>Lokale Sicht der App. Die Antwort am Handy kann abweichen.</small>'
                    '</details></section>')
        data=f"""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PrintBridge MX</title><style>
body{{font:16px/1.5 system-ui;margin:0;background:#eff4f7;color:#173040}}main{{max-width:620px;margin:6vh auto;padding:24px}}
h1{{font-size:26px;margin:0}}section{{padding:20px;background:white;border-radius:16px;margin:20px 0;overflow-wrap:anywhere}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}}summary{{cursor:pointer;font-weight:600}}p{{overflow-wrap:anywhere}}button,a{{font:inherit;font-weight:600;color:#006561}}button{{background:#006561;color:white;padding:13px 18px;border:0;border-radius:10px;cursor:pointer}}a{{display:inline-block;padding:12px}}small{{color:#465865}}

@media(prefers-color-scheme:dark){{body{{background:#11191e;color:#eef6fa}}section{{background:#203039}}a{{color:#80ede3}}}}
</style>
<main><h1>Samsung M262x / 282x</h1><small>PrintBridge MX · ESP32 {s.esp}:9100</small>
<section><strong>CUPS-Warteschlange</strong><p>{html.escape(active)}</p><small>{html.escape(state)}</small><p>Den USB- und Papierstatus findest du beim ESPHome-Gerät unter „Druckerstatus“.</p></section>
<section><strong>Auftragssignal an den ESP32</strong><p>{html.escape(wake.status)}</p><small>Nur bei getrennter USB-Verbindung fordert der ESP einen Tastendruck an.</small></section>
<section><strong>Beendete CUPS-Aufträge</strong><p>{html.escape(history)}</p><small>Auch abgebrochene Aufträge können hier erscheinen.</small></section>
<form method="post" action="./"><input type="hidden" name="token" value="{s.token}"><button>Testseite drucken</button> <a href="./">Aktualisieren</a></form>
<p role="status">{html.escape(s.message)}</p><small>Eine A4-Seite mit Graustufen · 600 dpi</small><section><strong>IPP-Adresse</strong><p>ipp://{s.ip}:631/printers/{s.queue}</p><strong>Eingestellte Druckersuche</strong><p>{html.escape(s.mode)}</p></section>{diag}</main></html>""".encode()
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_POST(self):
        s=self.server
        try: n=int(self.headers.get('Content-Length','0'))
        except ValueError: n=0
        if self.path!='/' or not 0<n<512 or parse_qs(self.rfile.read(n).decode(errors='replace')).get('token')!=[s.token]:
            return self.send_error(403)
        if time.monotonic()-s.last>=5:
            s.last=time.monotonic()
            ok,out=command('lp','-d',s.queue,'-t','PrintBridge MX Test','/opt/mx/test.pdf')
            s.message=('An CUPS übergeben. ' if ok else 'Übergabe prüfen. ')+out
            print(s.message,flush=True)
        self.send_response(303)
        self.send_header('Location','./')
        self.end_headers()

def start(queue, esp, ip, minutes, port, mode):
    s=Panel(('0.0.0.0',port),Page)
    s.queue,s.esp,s.ip=queue,esp,ip
    s.minutes=minutes
    s.mode=mode
    s.last=float('-inf')
    s.message=''
    s.token=secrets.token_urlsafe(32)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    print(f"PrintBridge MX Bedienfeld über HA Ingress gestartet, Port {port}.")
    return s

import http.client, os, socket, json

def get_port():
    path=os.getenv("SUPERVISOR_SOCKET","/run/supervisor/api/supervisor.sock")
    auth=os.getenv("SUPERVISOR_TOKEN")
    for local in (True,False):
        if local and not os.path.exists(path):
            continue
        if not local and not auth:
            break
        conn=http.client.HTTPConnection("supervisor",timeout=5)
        try:
            headers={}
            if local:
                conn.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
                conn.sock.settimeout(5)
                conn.sock.connect(path)
            else:
                headers["Authorization"]="Bearer "+auth
            conn.request("GET","/addons/self/info",headers=headers)
            response=conn.getresponse()
            if response.status!=200:
                raise RuntimeError(f"Supervisor HTTP {response.status}")
            port=int(json.loads(response.read())["data"]["ingress_port"])
            if not 62000<=port<=65500:
                raise RuntimeError("Kein dynamischer Ingress-Port zugewiesen")
            return port
        except (OSError,http.client.HTTPException,ValueError,TypeError,KeyError,RuntimeError):
            if not local or not auth:
                raise
        finally:
            conn.close()
    raise RuntimeError("Supervisor-Zugang fehlt")

def launch(queue, esp, ip, minutes, mode):
    def worker():
        delay=3
        while True:
            try:
                start(queue, esp, ip, minutes, get_port(), mode)
                return
            except Exception as e:
                reason=str(e) if isinstance(e,RuntimeError) else type(e).__name__
                print(f"Ingress wartet ({reason}), neuer Versuch in {delay} s. CUPS bleibt aktiv.",flush=True)
                time.sleep(delay)
                delay=min(60,delay*2)
    threading.Thread(target=worker,daemon=True).start()
