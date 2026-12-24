# PrintBridge MX · Home Assistant

## Umstieg von der lokalen App

1. Offene Druckaufträge abschließen und Optionen sichern. Die Version aus dem Repository bekommt eine eigene App-ID. Das ist eine separate Installation.
2. Die lokale Instanz stoppen und deren Autostart und Watchdog ausschalten. Sie kann als Rückfall installiert bleiben. Beide gleichzeitig würden TCP 631 belegen.
3. Das Repository im Store hinzufügen, PrintBridge MX installieren und die gesicherten Optionen manuell übertragen. Die alten Clients können dieselbe IPP-URL weiterverwenden. Bei Problemen die neue App stoppen und die alte wieder starten.

## Optionen

| Einstellung | Schlüssel | Funktion |
| --- | --- | --- |
| IP-Adresse des ESP32 | `esp_ip` | auto sucht beim Start per mDNS nach genau einer PrintBridge MX. Alternativ eine feste IPv4-Adresse eintragen. |
| Zugelassenes Drucknetz | `lan` | auto nutzt das lokale IPv4-Netz der HA-Schnittstelle zum ESP32. Alternativ CIDR angeben, z. B. 192.168.1.0/24. Geräte in diesem Netz können ohne Anmeldung drucken. |
| Automatische Druckersuche (mDNS und AirPrint) | `airprint` | Macht die Warteschlange im lokalen Netz sichtbar. Bei ausgeschalteter Suche bleibt die direkte IPP-Adresse verfügbar. |
| Nur IPP ankündigen (Android-Kompatibilität) | `nur_ipp_ankuendigen` | Die Suche zeigt nur IPP an. Druckdaten können unverschlüsselt übertragen werden. Nur im vertrauenswürdigen LAN verwenden. Ausschalten, um auch IPPS anzukündigen. TLS bleibt am Server verfügbar. |
| Auftragssignal für den Fingerbot | `wake_signal` | Meldet laufende Aufträge über UDP 9101 und wartet bis zu 30 Sekunden auf den Druckport. Zum Tastendruck bei getrenntem USB ist die Fingerbot-Automation erforderlich. |
| Auftragsverlauf (Minuten) | `verlauf_minuten` | 1 bis 1440 Minuten, standardmäßig 1 Minute für die Statusabfrage nach dem Druck. Bis zu 30 Aufträge mit Namen und Dokumenttiteln. Druckdateien werden nach Abschluss gelöscht. |
| Hostname des internen Reverse Proxys | `proxy_host` | Optional für die CUPS-Webseite, z. B. cups.home. Ohne Protokoll, Port oder Pfad. Ändert die Druckersuche nicht. |
| IPP-Diagnose und Zugriffsprotokoll | `ipp_diagnose` | Prüft Druckereigenschaften und Netzwerkerkennung beim Start. Protokolliert lokale IP-Adressen. Nach der Fehlersuche ausschalten. |

Bei neuen Installationen sind die Druckersuche und **Nur IPP ankündigen** aktiv. Gespeicherte Werte beim Update prüfen. Ohne Druckersuche hat die zweite Option keine Wirkung. Für den Reverse Proxy den Host-Header an CUPS weiterreichen. Die App löscht Druckdateien nach Abschluss unabhängig von der Dauer des Verlaufs.

Nach Änderungen speichern und App neu starten. TCP 631 muss auf dem Host frei sein. Die App verwendet Host-Netzwerk für mDNS. Der Supervisor wählt den Port des Bedienfelds dynamisch. Nur das freigegebene LAN darf drucken. Der ESP muss die LAN-IP des HA-Hosts als Quelle zulassen.

## Automatische Einrichtung ab 1.0.2

Bei Neuinstallationen steht in beiden Adressfeldern `auto`. Die ermittelten Werte stehen im Startprotokoll. Feste Werte bleiben erhalten, beide Optionen lassen sich unabhängig setzen.

- Die App sucht beim Start sechs Sekunden nach dem ESPHome-Dienst `_esphomelib._tcp.local.` mit `project_name=printbridge.mx` (Firmware 1.0.0). Der ESP muss online sein, der Samsung darf aus sein. Die Suche läuft unabhängig von AirPrint. Bei keinem oder mehreren Zielen die ESP-IP eintragen oder die App nach dem ESP starten.
- Für das Drucknetz verwendet die App die Netzmaske der lokalen Schnittstelle zum ESP. Bei getrennten VLANs die ESP-IP und das gewünschte Drucknetz ausdrücklich angeben. Bei einem großen LAN ggf. ein kleineres Netz freigeben.
- Nur im vertrauenswürdigen LAN nutzen. mDNS authentifiziert das Ziel nicht. Bei Netzänderungen die App neu starten. DHCP-Reservierungen bleiben sinnvoll. In ESPHome weiterhin `cups_host` auf die feste LAN-IP von Home Assistant setzen.
- Vor dem Update einen alten Verlauf von 0 auf 1 setzen, falls der Supervisor die Optionen sonst ablehnt. Eine Minute ermöglicht die abschließende IPP-Abfrage.

## Drucken

Im Bedienfeld eine A4-Testseite senden. Der Knopf bestätigt die Übergabe an CUPS. Den Ausdruck am Gerät prüfen. „Aktualisieren“ liest die Aufträge und den CUPS-Status neu ein. Bearbeitung und Auftragsannahme sind unabhängig. Auch eine angehaltene Warteschlange kann neue Aufträge annehmen. „Eingestellte Druckersuche“ zeigt den gewählten Modus. Ob die Ankündigung lokal sichtbar ist, prüft die IPP-Diagnose. Die Warteschlange verwendet A4, 600 dpi, einseitig. Für Windows oder Android den automatisch gefundenen Drucker Samsung PrintBridge MX wählen oder die IPP-Adresse aus dem Bedienfeld verwenden. Für Windows bei manueller Einrichtung ggf. das Schema http verwenden. Die URL endet auf `/printers/Samsung_M262x_282x_Series`. Die App beschränkt Anfragen auf 100 MiB.

### Wo hängt der Auftrag?

| Beobachtung | Nächster Schritt |
| --- | --- |
| Android zeigt „Auf Senden wird gewartet“, im Protokoll stehen nur Attributabfragen | Im Android-Druckdienst die aktuelle Warteschlange auswählen. Den gleichen Auftrag einmal über Teilen → Standarddruckdienst testen. Ein Symbol mit HTTP 200 bestätigt nur den Bildabruf. |
| CUPS hat den Auftrag angenommen und wartet auf TCP 9100 | ESP-Adresse, `cups_host`, USB-Verbindung und ggf. Fingerbot prüfen. Die Warteschlange kann auch bei ausgeschaltetem Samsung Aufträge annehmen. |
| ESPHome meldet „USB übertragen“, Papier bleibt aus | Papierfach und Anzeigen am Drucker kontrollieren. Vor erneutem Senden prüfen, ob der Samsung den Auftrag noch verarbeitet. |

## Einschalten bei Bedarf

1. Bei laufendem ESP den Drucker ausschalten. **USB verbunden** muss auf getrennt wechseln, während der ESP online bleibt. Ein im Standby weiterhin erkanntes USB-Gerät löst keinen Impuls aus.
2. Die Datei `blueprints/fingerbot.yaml` aus dem Repository in HA importieren oder nach `/config/blueprints/automation/printbridge_mx/fingerbot.yaml` kopieren und Automationen neu laden.
3. Eine Automation aus der Vorlage erstellen. Die beiden ESPHome-Binärsensoren **Einschaltanforderung** und **USB verbunden** sowie den Fingerbot-Schalter wählen. Die Schalterstellung ist kein Druckerstatus. Jeder Wechsel löst mechanisch genau einen kurzen Druck aus. Keine zweite Automation für denselben Impuls aktiv lassen.
4. `wake_signal` aktivieren. Bei abgeschaltetem Drucker eine Seite an CUPS senden. Während der Bearbeitung meldet die App alle zwei Sekunden einen aktiven Auftrag an UDP 9101. Es werden keine Dokumentdaten übertragen. Die Druckdaten gehen über TCP 9100.
5. Nach mindestens vier Sekunden fortlaufender Meldungen bei getrenntem USB wird die Anforderung aktiv. HA prüft nach zwei weiteren Sekunden erneut den Verbindungszustand und schaltet den Fingerbot einmal um. Zwei Minuten Sperrzeit begrenzen Wiederholungen. Ein dauerhaft aktives Signal erzeugt keine weiteren Impulse. Ab dem Start des CUPS-Backends wartet die App höchstens 30 Sekunden auf den USB-Druckport. Sobald er erreichbar ist, beginnt die Übergabe.

Bei aktivem Auftragssignal zeigt CUPS intern `mxwake://<ESP-IP>:9100`. Die IPP-Adresse für Clients bleibt gleich. Die App prüft den Port mit einer leeren TCP-Verbindung. Diese zählt am ESP als kein Druckauftrag. Während der Wartezeit bleibt der Auftrag in Bearbeitung und kann abgebrochen werden. Nach 30 Sekunden übernimmt das normale CUPS-Socket-Backend mit seinen Wiederholungsversuchen und Warnmeldungen. Ohne Auftragssignal verwendet CUPS sofort `socket://`.

Falls Android trotz Ausdruck einen Fehler meldet, vor dem erneuten Senden den Ausdruck prüfen. Zum Vergleich den Auftragsverlauf auf 10 Minuten setzen und die IPP-Diagnose einschalten. Damit bleiben abgeschlossene Aufträge für Statusabfragen sichtbar. Die App löscht die Druckdateien weiterhin nach Abschluss.

Bei nicht verfügbarem ESP oder Schalter, Papiermangel mit angeschlossenem USB, angehaltenen Jobs und leerer Queue wird kein neuer Tastendruck angefordert. Ein abgezogenes Kabel sieht wie ein ausgeschalteter Drucker aus. Bei ausbleibendem Start Kabel und Schalter prüfen, ggf. manuell einschalten. Ein App- oder WLAN-Neustart kann eine neue Anforderung auslösen. Keine automatische Abschaltung. Ein abgebrochener Auftrag kann noch kurz als aktiv gemeldet sein.

## Herkunft

[OpenPrinting SpliX](https://github.com/OpenPrinting/splix), Snapshot master mit ChangeLog 2.0.2, GPL siehe COPYING. Die SHA-256-Prüfsumme steht im Dockerfile. Beim Build wird in module.mk für Debian -ljbig85 durch -ljbig ersetzt. Die Samsung-Definition wird direkt kompiliert und mit der beiliegenden PPD verglichen. Historische interne Versionsfelder 2.0.0 im PPD und Filter stammen aus dem Quellprojekt.


## Druckererkennung prüfen

1. Vor dem Update alle Druckaufträge abschließen. Beim Umstieg von Beta 8 kann sich die Kennung einmal ändern. Nur wenn noch ein alter Eintrag auftaucht, den aktuell gefundenen Drucker in der vollständigen Druckerliste auswählen.
2. Im vertrauenswürdigen LAN für den ersten Test `airprint: true`, `ipp_diagnose: true` und `nur_ipp_ankuendigen: true` setzen. Die übrigen Optionen beibehalten. Speichern und die App neu starten. `proxy_host` ist nur ein erlaubter HTTP-Hostname. Die automatische Suche führt weiterhin direkt zu CUPS auf Port 631.
3. Im Bedienfeld nach etwa 20 Sekunden **Aktualisieren** und **IPP und Netzwerkerkennung beim Start** öffnen. Der Bericht zeigt eine lokale IPP-Abfrage an die LAN-Adresse. Er erfasst weder die konkrete Antwort an Android noch die Sicht des Handys auf das WLAN. Die Zeile zur URI-Sicherheit beschreibt den lokalen Abruf über IPP. Sie sagt nichts über die Verschlüsselung des Handys aus.
4. Dasselbe PDF über den gleichen Weg auf demselben Handy im gleichen WLAN öffnen. Zwischen den Versuchen den Druckdialog schließen. Die Zeit bis zur freigegebenen Drucktaste und die Uhrzeit für drei Durchläufe notieren. Für die Verfügbarkeitsprüfung muss nichts gedruckt werden. Tailscale, App, Dienst und Druckerzustand beim Vergleich unverändert lassen.
5. Für die Gegenprobe ausschließlich `nur_ipp_ankuendigen` auf `false` stellen. Bei leerer Warteschlange speichern, neu starten und den Test wiederholen. Danach die zuverlässigere Einstellung wählen. Zwischengespeicherte Einträge können den ersten Durchlauf beeinflussen.
6. Diagnose nach dem Test abschalten. Vor dem Teilen IP-Adressen und UUID anonymisieren. Das App-Protokoll kann weiterhin CUPS-Warnungen und Fehlermeldungen enthalten.

### Auswertung

- `[IPP lokal]` zeigt u. a. die Queue-UUID, Annahmebereitschaft, Formate, A4 und Auflösung. `[mDNS]` vergleicht die lokalen Avahi-Daten für Host-IP, Port, Pfad und UUID. Ein fehlender Eintrag bei der einmaligen Abfrage kann auch eine verzögerte Anmeldung bedeuten.
- `[IPP]` zeigt bekannte CUPS-Pfade. Query-Parameter, Jobnummern, fremde Dateinamen und unbekannte Pfade werden in der Zugriffsübersicht ausgeblendet. Ein GET mit 404 betrifft eine Ressource, z. B. ein Bild. IPP-Operationen verwenden POST. Zum Verbindungsvergleich die CUPS-Druckerseite in einem Browser neu laden.
- `Get-Printer-Attributes successful-ok` bestätigt eine erfolgreiche CUPS-Antwort. Die Verarbeitung am Handy ist damit noch offen. `Print-Job successful-ok` bestätigt die Annahme des Druckauftrags. Den Ausdruck am Gerät prüfen.
- Die Option **Nur IPP ankündigen** ersetzt die CUPS-Ankündigung durch einen Avahi-Eintrag mit den von CUPS gelesenen Formaten und der Queue-UUID. Der AirPrint-Untertyp wird nur mit gemeldeter URF-Unterstützung gesetzt. TLS am Server und der Reverse Proxy bleiben aktiv. Eine Verbesserung grenzt die Ursache auf die Erkennung oder die Protokollwahl ein. Sie beweist keinen Zertifikatsfehler. Falls die Ankündigung ausfällt, die Option ausschalten.

### Speicherung und Backups

CUPS verwaltet seine Warteschlange, PPD und eigenen TLS-Schlüssel in `/data/printbridge-cups`. Diese Dateien können in App-Backups enthalten sein. Backups vertraulich behandeln und nicht zwei Kopien derselben Identität im selben Netz betreiben. Ist `/data` für die Filter nicht durchsuchbar, bleibt die Konfiguration im Container und die App meldet das beim Start. Die App ändert keine Berechtigungen von `/data`. Spool und Auftragsverlauf werden nicht in dieses Verzeichnis verlegt. Offene Druckaufträge vor Updates abschließen.

### Gegenprobe unter Windows

Mit `Get-Printer | Format-Table Name,DriverName,PortName` die Anschlüsse prüfen. Bei mehreren Einträgen den automatisch erkannten Drucker und den direkt per CUPS-URL eingerichteten Drucker getrennt prüfen. Uhrzeiten und Treiber notieren. Ein WSD-Port allein belegt keine bestimmte Fehlerursache. Für den Vergleich die im Bedienfeld angegebene Warteschlange verwenden, nicht die RAW-Adresse des ESP.
