"""Inspect a single local CUPS queue and optionally announce only its IPP service."""
from pathlib import Path
import re
import subprocess
import threading
import time
from uuid import UUID
import xml.etree.ElementTree as ET

SERVICE = Path('/etc/avahi/services/printbridge-mx.service')
ATTRIBUTES = """printer-uuid printer-uri-supported uri-security-supported printer-icons
printer-make-and-model printer-info printer-state printer-state-reasons
printer-is-accepting-jobs ipp-versions-supported document-format-supported
urf-supported pwg-raster-document-type-supported pwg-raster-document-resolution-supported
media-default media-supported printer-resolution-default printer-resolution-supported
sides-supported print-color-mode-supported""".split()
PDL = ('application/pdf', 'application/postscript', 'image/jpeg', 'image/png',
       'image/pwg-raster', 'image/urf')

# The startup snapshot is shown only when diagnostics are enabled.
snapshot = ''


def values(attrs, key):
    value = attrs.get(key)
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def read_attributes(queue, ip, port=631):
    import cups
    # Ask the host's own LAN endpoint, not the USB device or the reverse proxy.
    client = cups.Connection(host=ip, port=port, encryption=cups.HTTP_ENCRYPT_NEVER)
    return client.getPrinterAttributes(uri=f'ipp://{ip}:{port}/printers/{queue}',
                                       requested_attributes=ATTRIBUTES)


def queue_id(attrs):
    raw = attrs['printer-uuid']
    if not isinstance(raw, str) or not raw.startswith('urn:uuid:'):
        raise ValueError('Keine Drucker-UUID')
    UUID(raw)
    return raw[9:]


def ipp_service(queue, attrs):
    """Match the real queue identity and formats. Do not invent capabilities."""
    identity = queue_id(attrs)
    formats = [f for f in PDL if f in values(attrs, 'document-format-supported')]
    if not formats:
        raise ValueError('Keine passenden Dokumentformate für DNS-SD')
    urf = values(attrs, 'urf-supported')
    duplex = any(v.startswith('two-sided-') for v in values(attrs, 'sides-supported'))
    model = attrs.get('printer-make-and-model') or 'Samsung M262x 282x Series'
    records = [
        'txtvers=1', 'qtotal=1', 'rp=printers/' + queue, 'ty=' + model,
        'product=(M262x 282x Series)', 'priority=0', 'UUID=' + identity,
        'pdl=' + ','.join(formats), 'Color=F', 'Duplex=' + ('T' if duplex else 'F'),
    ]
    subtypes = ['_cups', '_print']
    if 'image/urf' in formats and urf:
        subtypes.append('_universal')
        records.append('URF=' + ','.join(urf))
    group = ET.Element('service-group')
    ET.SubElement(group, 'name', {'replace-wildcards': 'yes'}).text = 'Samsung PrintBridge MX @ %h'
    svc = ET.SubElement(group, 'service', protocol='ipv4')
    ET.SubElement(svc, 'type').text = '_ipp._tcp'
    for kind in subtypes:
        ET.SubElement(svc, 'subtype').text = kind + '._sub._ipp._tcp'
    ET.SubElement(svc, 'port').text = '631'
    for record in records:
        if len(record.encode('utf-8')) > 255:
            raise ValueError('DNS-SD-Eintrag zu lang')
        ET.SubElement(svc, 'txt-record').text = record
    return ET.tostring(group, encoding='utf-8', xml_declaration=True)


def clear_service():
    # Run before Avahi starts. Never leave a second advertisement after changing modes.
    SERVICE.unlink(missing_ok=True)


def publish_ipp(queue, attrs):
    xml = ipp_service(queue, attrs)
    SERVICE.parent.mkdir(exist_ok=True)
    tmp = SERVICE.with_suffix('.tmp')
    tmp.write_bytes(xml)
    tmp.replace(SERVICE)
    subprocess.run(['avahi-daemon', '--reload'], check=True, timeout=5)
    print('[mDNS] Nur _ipp._tcp angekündigt. Druckdaten können unverschlüsselt übertragen werden.')


def describe(attrs):
    def show(key):
        def fmt(v):
            if isinstance(v, tuple) and len(v) == 3:
                return f'{v[0]}×{v[1]} ' + ('dpi' if v[2] == 3 else 'dpcm')
            return str(v)
        return ', '.join(map(fmt, values(attrs, key))) or '–'

    formats = values(attrs, 'document-format-supported')
    wanted = ('application/pdf', 'image/pwg-raster', 'image/urf', 'image/jpeg')
    supported = ', '.join(f for f in wanted if f in formats) or 'keines der vier'
    state = {3: 'Leerlauf', 4: 'in Arbeit', 5: 'angehalten'}.get(attrs.get('printer-state'), 'unbekannt')
    accepting = {True: 'ja', False: 'nein'}.get(attrs.get('printer-is-accepting-jobs'), 'unbekannt')
    return [
        f'CUPS {state} · Auftragsannahme {accepting} · {show("printer-state-reasons")}',
        'UUID ' + queue_id(attrs),
        'IPP ' + show('ipp-versions-supported') + ' · ' + show('printer-uri-supported'),
        'Lokale Abfrage über IPP · uri-security-supported: ' + show('uri-security-supported'),
        'Mobilformate: ' + supported,
        'PWG: ' + show('pwg-raster-document-type-supported') + ' · ' +
        show('pwg-raster-document-resolution-supported'),
        'URF: ' + show('urf-supported'),
        'Papier: ' + show('media-default') + ' · A4 in media-supported: ' +
        ('ja' if 'iso_a4_210x297mm' in values(attrs, 'media-supported') else 'nicht gemeldet'),
        'Auflösung: ' + show('printer-resolution-supported') + ' · Standard ' + show('printer-resolution-default'),
        'Druck: ' + show('print-color-mode-supported') + ' · ' + show('sides-supported'),
        'Symbol: ' + show('printer-icons'),
    ]


def compare_records(lines, service, ip, queue, uuid):
    """Check only records for our host and queue. Never print raw peer TXT records."""
    found = []
    for line in lines.splitlines():
        fields = line.split(';', 9)
        if len(fields) != 10 or fields[0] != '=' or fields[4] != service or fields[7] != ip:
            continue
        txt = {k.lower(): v for k, v in re.findall(r'"([\w-]+)=([^"]*)"', fields[9])}
        if txt.get('rp') != 'printers/' + queue:
            continue
        if fields[8] != '631':
            found.append('Port abweichend')
        elif txt.get('uuid') == uuid:
            found.append('Port, Pfad und UUID stimmen überein')
        else:
            found.append('UUID fehlt oder weicht ab')
    return ', '.join(found) if found else 'kein passender lokaler Eintrag gesehen'


def check_avahi(ip, queue, uuid, only_ipp):
    global snapshot
    time.sleep(4)  # allow service probing to finish, never delay cupsd
    for service in ('_ipp._tcp', '_ipps._tcp'):
        try:
            result = subprocess.run(['avahi-browse', '-prkt', service], timeout=7,
                                    capture_output=True, check=True, text=True, errors='replace')
            status = compare_records(result.stdout, service, ip, queue, uuid)
        except (OSError, subprocess.SubprocessError):
            status = 'lokaler Vergleich nicht verfügbar'
        expected = 'aus' if only_ipp and service == '_ipps._tcp' else 'an'
        line = f'{service} (Soll {expected}): {status}'
        print('[mDNS]', line)
        snapshot += '\n' + line


def start(queue, ip, air, only_ipp, diag):
    global snapshot
    if not (diag or only_ipp):
        return
    if diag:
        snapshot = 'Abfrage läuft …'

    def worker():
        global snapshot
        for attempt in range(3):
            try:
                attrs = read_attributes(queue, ip)
                queue_id(attrs)
                break
            except Exception as exc:
                if attempt == 2:
                    message = 'Lokale IPP-Abfrage fehlgeschlagen (' + type(exc).__name__ + ')'
                    if only_ipp:
                        message += ' · keine DNS-SD-Ankündigung im Testmodus'
                    print('[IPP]', message, '· CUPS bleibt aktiv.')
                    if diag:
                        snapshot = message
                    return
                time.sleep(2)

        warning = ''
        if only_ipp:
            try:
                publish_ipp(queue, attrs)
            except Exception as exc:
                warning = ('Ankündigung im Testmodus prüfen (' + type(exc).__name__ +
                           '). Ggf. nur_ipp_ankuendigen wieder deaktivieren.')
                print('[mDNS]', warning)

        if diag:
            lines = describe(attrs)
            if warning:
                lines.append(warning)
            snapshot = '\n'.join(lines)
            for line in lines:
                print('[IPP lokal]', line)
            if air:
                check_avahi(ip, queue, queue_id(attrs), only_ipp)

    threading.Thread(target=worker, daemon=True).start()
