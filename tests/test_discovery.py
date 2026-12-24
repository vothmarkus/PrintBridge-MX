"""Offline regression checks for the CUPS app. No LAN or HA instance required."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import discovery
import panel
import run


UUID = '8cee0de8-d78a-4076-ab0f-016040be8d33'
ATTRS = {
    'printer-uuid': 'urn:uuid:' + UUID,
    'printer-make-and-model': 'Test & Printer',
    'document-format-supported': ['application/pdf', 'image/urf', 'image/pwg-raster',
                                  'application/vnd.cups-raw'],
    'urf-supported': ['V1.4', 'W8', 'RS600'],
    'sides-supported': ['one-sided', 'two-sided-long-edge'],
    'printer-resolution-supported': [(600, 600, 3), (1200, 1200, 3)],
    'media-supported': 'iso_a4_210x297mm',
    'printer-is-accepting-jobs': True,
}
BASE = 'Listen localhost:631\nBrowsing Yes\n<Location />\n  Order allow,deny\n</Location>\n'


class TestDiscovery(unittest.TestCase):
    def test_history_minimum(self):
        for minutes in (0, 1, 10, 1440):
            cfg = run.config(BASE, '192.168.1.5', '192.168.1.0/24', False, minutes)
            self.assertIn(f'PreserveJobHistory {max(1, minutes)*60}\n', cfg)
            self.assertIn('PreserveJobFiles No', cfg)

    def test_mdns_selection(self):
        records = {'other': (b'other', ['192.168.3.8'])}
        with self.assertRaises(RuntimeError):
            run.select_bridge(records)
        records['bridge'] = (b'printbridge.mx', ['192.168.3.9'])
        self.assertEqual(str(run.select_bridge(records)), '192.168.3.9')
        records['second'] = (b'printbridge.mx', ['192.168.3.10'])
        with self.assertRaises(RuntimeError):
            run.select_bridge(records)

    def test_network_defaults(self):
        with patch.object(run, 'route', return_value=('192.168.3.5','eth0','255.255.254.0')), \
             patch.object(run, 'find_bridge', return_value=run.ipaddress.IPv4Address('192.168.3.9')) as find:
            fixed = dict(esp_ip='192.168.3.10', lan='192.168.3.0/24')
            self.assertEqual(str(run.network_options(fixed)[1]), fixed['lan'])
            find.assert_not_called()
            self.assertEqual(str(run.network_options(dict(esp_ip='auto',lan='auto'))[1]), '192.168.2.0/23')
            find.return_value = run.ipaddress.IPv4Address('192.168.9.9')
            with self.assertRaises(ValueError):
                run.network_options(dict(esp_ip='auto',lan='auto'))
            with self.assertRaises(ValueError):
                run.network_options(dict(esp_ip=fixed['esp_ip'],lan='0.0.0.0/0'))

    def test_queue_status(self):
        self.assertEqual(panel.format_status(ATTRS), "Status unbekannt · nimmt Aufträge an")
        for code, text in [(3, "Leerlauf"), (4, "In Bearbeitung"), (5, "Angehalten")]:
            report = panel.format_status({"printer-state": code, "printer-is-accepting-jobs": False,
                                          "printer-state-message": "Test"})
            self.assertEqual(report, text + " · nimmt keine Aufträge an · Test")
        self.assertIn("Auftragsannahme unbekannt", panel.format_status({}))

    def test_public_paths(self):
        for path in ['/icons/' + run.Q + '.png', '/printers/' + run.Q, '/ipp/print',
                     '/eSCL/ScannerCapabilities', '/favicon.ico']:
            self.assertEqual(run.access_path(path + '?token=private'), path)
        for path in ['/jobs/private', '/printers/private', '/icons/private.png',
                     '/private?token=private', 'http://user:private@host/ipp/print']:
            self.assertNotIn('private', run.access_path(path))

    def test_access(self):
        data = (f'192.0.2.7 - user [now] "GET /icons/{run.Q}.png?token=x HTTP/1.1" 404 0 - -\n'
                f'192.0.2.7 - user [now] "POST /printers/{run.Q} HTTP/1.1" 200 11 Get-Printer-Attributes successful-ok\n'
                'localhost - user [now] "POST / HTTP/1.1" 200 11 Get-Jobs successful-ok\n')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            run.log_cups(io.BytesIO(data.encode()))
        log = out.getvalue()
        self.assertIn(f'GET /icons/{run.Q}.png HTTP 404', log)
        self.assertIn('HTTP 200 Get-Printer-Attributes successful-ok', log)
        self.assertNotRegex(log, 'token|localhost|user')

    def test_real_identity(self):
        xml = ET.fromstring(discovery.ipp_service(run.Q, ATTRS))
        self.assertEqual([x.text for x in xml.findall('service/type')], ['_ipp._tcp'])
        self.assertEqual(xml.findtext('service/port'), '631')
        self.assertIn('_universal._sub._ipp._tcp', [x.text for x in xml.findall('service/subtype')])
        txt = dict(x.text.split('=', 1) for x in xml.findall('service/txt-record'))
        self.assertEqual(txt['UUID'], UUID)
        self.assertEqual(txt['ty'], 'Test & Printer')
        self.assertEqual(txt['rp'], 'printers/' + run.Q)
        self.assertEqual(set(txt['pdl'].split(',')), {'application/pdf', 'image/pwg-raster', 'image/urf'})
        self.assertNotIn('TLS', txt)
        self.assertEqual(txt['Duplex'], 'T')
        self.assertEqual(txt['URF'], 'V1.4,W8,RS600')
        self.assertIn('600×600 dpi', ' '.join(discovery.describe(ATTRS)))

    def test_no_fake_formats(self):
        xml = discovery.ipp_service(run.Q, dict(ATTRS, **{'document-format-supported': 'application/pdf'}))
        self.assertNotIn(b'_universal', xml)
        self.assertNotIn(b'URF=', xml)
        for bad in [{'printer-uuid': 'bad'}, {'document-format-supported': 'application/vnd.cups-raw'}]:
            with self.assertRaises(ValueError):
                discovery.ipp_service(run.Q, {**ATTRS, **bad})

    def test_resolved(self):
        line = f'=;eth0;IPv4;MX;_ipp._tcp;local;mx.local;192.0.2.9;631;"rp=printers/{run.Q}" "UUID={UUID}"'
        def compare(record):
            return discovery.compare_records(record, '_ipp._tcp', '192.0.2.9', run.Q, UUID)
        self.assertIn('stimmen überein', compare(line))
        self.assertIn('weicht ab', compare(line.replace(UUID, 'other')))
        self.assertIn('abweichend', compare(line.replace(';631;', ';443;')))
        self.assertIn('kein passender', compare(line.replace('192.0.2.9', '192.0.2.8')))
        self.assertIn('kein passender', compare(line.replace('_ipp.', '_ipps.')))

    def test_return_to_native(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(discovery, 'SERVICE', Path(folder) / 'mx.service'), \
             patch.object(discovery.subprocess, 'run') as reload_avahi:
            discovery.publish_ipp(run.Q, ATTRS)
            self.assertTrue(discovery.SERVICE.is_file())
            reload_avahi.assert_called_once_with(['avahi-daemon', '--reload'], check=True, timeout=5)
            discovery.clear_service()
            self.assertFalse(discovery.SERVICE.exists())
            discovery.clear_service()

    def test_cups_closure(self):
        for native in (True, False):
            cfg = run.config(BASE, '192.0.2.9', '192.0.2.0/24', native, 10, 'cups.home')
            self.assertIn('Browsing ' + ('Yes' if native else 'No'), cfg)
            self.assertIn('ServerAlias cups.home', cfg)
            self.assertNotIn('ServerAlias *', cfg)
            self.assertIn('PreserveJobFiles No', cfg)
            self.assertIn('PreserveJobHistory 600', cfg)
        settings = 'AccessLog /dev/null\nErrorLog file\nSystemGroup root\n'
        for diag in (True, True, False, True):
            settings = run.files_config(settings, '/data/printbridge-cups', diag)
            for key in ('ServerRoot', 'ServerKeychain', 'ErrorLog', 'AccessLog'):
                self.assertEqual(settings.count(key), 1)
            self.assertEqual('AccessLog stderr' in settings, diag)
            self.assertIn('SystemGroup root', settings)
            self.assertNotIn('RequestRoot', settings)


if __name__ == '__main__':
    unittest.main()
