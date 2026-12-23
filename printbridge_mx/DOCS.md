# PrintBridge MX · Home Assistant

## Umstieg von der lokalen App

1. Offene Druckaufträge abschließen und Optionen sichern. Die Version aus dem Repository bekommt eine eigene App-ID. Das ist eine separate Installation.
2. Die lokale Instanz stoppen und deren Autostart und Watchdog ausschalten. Sie kann als Rückfall installiert bleiben. Beide gleichzeitig würden TCP 631 belegen.
3. Das Repository im Store hinzufügen, PrintBridge MX installieren und die gesicherten Optionen manuell übertragen. Die alten Clients können dieselbe IPP-URL weiterverwenden. Bei Problemen die neue App stoppen und die alte wieder starten.

## Optionen

| Option | Bedeutung |
| --- | --- |
| proxy_host | Optionaler DNS-Name für die CUPS-Weboberfläche hinter einem internen Reverse Proxy. Nur den Hostnamen eintragen, etwa `cups.home`, ohne Protokoll, Port oder Pfad. Leer lassen, wenn kein Proxy genutzt wird. Der Proxy muss diesen Host-Header an CUPS weiterreichen. Nur im vertrauenswürdigen LAN freigeben. Die IPP-Ankündigung bleibt unverändert. |
| esp_ip | Reservierte IPv4-Adresse des ESP. Die Vorgabe ist ein Beispiel. |
| lan | Freigegebenes privates IPv4-Netz in CIDR-Schreibweise. Der Host wählt die Schnittstelle über die Route zum ESP. |
| airprint | Avahi und mDNS für die automatische Suche. Bei Konflikten deaktivieren und manuell per IPP hinzufügen. |
| ipp_diagnose | Beim Start Druckereigenschaften und lokale DNS-SD-Einträge prüfen. Zugriffe im Protokoll ausgeben. Standardmäßig aus. |
| nur_ipp_ankuendigen | Vergleichstest, nur mit `airprint`. Avahi kündigt nur `_ipp._tcp` für die vorhandene Queue an. Standardmäßig aus. Clients können dabei unverschlüsselt drucken. |
| verlauf_minuten | 0 deaktiviert die Historie. 1 bis 1440 Minuten speichern Metadaten wie Benutzernamen und Dokumenttitel zeitweise. Maximal 30 Aufträge. |
| wake_signal | Standardmäßig aus. Aktivieren, wenn die ESPHome-Brücke ab 0.3.0 und die Fingerbot-Automation eingerichtet sind. |

Nach Änderungen speichern und App neu starten. TCP 631 muss auf dem Host frei sein. Die App verwendet Host-Netzwerk für mDNS. Der Supervisor wählt den Port des Bedienfelds dynamisch. Nur das freigegebene LAN darf drucken. Der ESP muss die LAN-IP des HA-Hosts als Quelle zulassen.

## Drucken

Im Bedienfeld eine A4-Testseite senden. Der Knopf bestätigt die Übergabe an CUPS. Den Ausdruck am Gerät prüfen. „Aktualisieren“ liest die Aufträge neu ein. Die Warteschlange verwendet A4, 600 dpi, einseitig. Für Windows oder Android den automatisch gefundenen Drucker Samsung PrintBridge MX wählen oder die IPP-Adresse aus dem Bedienfeld verwenden. Für Windows bei manueller Einrichtung ggf. das Schema http verwenden. Die URL endet auf `/printers/Samsung_M262x_282x_Series`. Die App beschränkt Anfragen auf 100 MiB.

## Einschalten bei Bedarf

1. Bei laufendem ESP den Drucker ausschalten. **USB verbunden** muss auf getrennt wechseln, während der ESP online bleibt. Ein im Standby weiterhin erkanntes USB-Gerät löst keinen Impuls aus.
2. Die Datei `blueprints/fingerbot.yaml` aus dem Repository in HA importieren oder nach `/config/blueprints/automation/printbridge_mx/fingerbot.yaml` kopieren und Automationen neu laden.
3. Eine Automation aus der Vorlage erstellen. Die beiden ESPHome-Binärsensoren **Einschaltanforderung** und **USB verbunden** sowie den Fingerbot-Schalter wählen. Die Schalterstellung ist kein Druckerstatus. Jeder Wechsel löst mechanisch genau einen kurzen Druck aus. Keine zweite Automation für denselben Impuls aktiv lassen.
4. `wake_signal` aktivieren. Bei abgeschaltetem Drucker eine Seite an CUPS senden. CUPS hält die Verbindung zum Druckziel im Wiederholungsmodus. Während der Bearbeitung meldet die App alle zwei Sekunden einen aktiven Auftrag an UDP 9101. Es werden keine Dokumentdaten übertragen. TCP 9100 transportiert ausschließlich die Druckdaten.
5. Nach mindestens vier Sekunden fortlaufender Meldungen bei getrenntem USB wird die Anforderung aktiv. HA prüft nach zwei weiteren Sekunden erneut den Verbindungszustand und schaltet den Fingerbot einmal um. Zwei Minuten Sperrzeit begrenzen Wiederholungen. Ein dauerhaft aktives Signal erzeugt keine weiteren Impulse. Beim erneuten Verbinden kann CUPS einige Sekunden bis zum nächsten Versuch benötigen.

Bei nicht verfügbarem ESP oder Schalter, Papiermangel mit angeschlossenem USB, angehaltenen Jobs und leerer Queue wird kein neuer Tastendruck angefordert. Ein abgezogenes Kabel sieht wie ein ausgeschalteter Drucker aus. Bei ausbleibendem Start Kabel und Schalter prüfen, ggf. manuell einschalten. Ein App- oder WLAN-Neustart kann eine neue Anforderung auslösen. Keine automatische Abschaltung. Ein abgebrochener Auftrag kann noch kurz als aktiv gemeldet sein.

## Herkunft

[OpenPrinting SpliX](https://github.com/OpenPrinting/splix), Snapshot master mit ChangeLog 2.0.2, GPL siehe COPYING. Die SHA-256-Prüfsumme steht im Dockerfile. Beim Build wird in module.mk für Debian -ljbig85 durch -ljbig ersetzt. Die Samsung-Definition wird direkt kompiliert und mit der beiliegenden PPD verglichen. Historische interne Versionsfelder 2.0.0 im PPD und Filter stammen aus dem Quellprojekt.


## Druckererkennung prüfen

1. Vor dem Update alle Druckaufträge abschließen. Beim Umstieg von Beta 8 kann sich die Kennung einmal ändern. Nur wenn noch ein alter Eintrag auftaucht, den aktuell gefundenen Drucker in der vollständigen Druckerliste auswählen.
2. Für den ersten Test `airprint: true`, `ipp_diagnose: true` und `nur_ipp_ankuendigen: false` setzen. Die übrigen Optionen beibehalten. Speichern und die App neu starten. `proxy_host` ist nur ein erlaubter HTTP-Hostname. Die automatische Suche führt weiterhin direkt zu CUPS auf Port 631.
3. Im Bedienfeld nach etwa 20 Sekunden **Aktualisieren** und **IPP und Netzwerkerkennung beim Start** öffnen. Der Bericht zeigt eine lokale IPP-Abfrage an die LAN-Adresse. Er erfasst weder die konkrete Antwort an Android noch die Sicht des Handys auf das WLAN. Die Zeile zur URI-Sicherheit beschreibt den lokalen Abruf über IPP. Sie sagt nichts über die Verschlüsselung des Handys aus.
4. Dasselbe PDF über den gleichen Weg auf demselben Handy im gleichen WLAN öffnen. Zwischen den Versuchen den Druckdialog schließen. Die Zeit bis zur freigegebenen Drucktaste und die Uhrzeit für drei Durchläufe notieren. Für die Verfügbarkeitsprüfung muss nichts gedruckt werden. Tailscale, App, Dienst und Druckerzustand beim Vergleich unverändert lassen.
5. Nur bei weiterhin auftretendem Fehler und im vertrauten LAN probeweise **nur** `nur_ipp_ankuendigen` aktivieren. Bei leerer Warteschlange speichern, neu starten und den Test wiederholen. Danach auf `false` zurückstellen und erneut prüfen. Zwischengespeicherte Einträge können den ersten Durchlauf beeinflussen.
6. Diagnose nach dem Test abschalten. Vor dem Teilen IP-Adressen und UUID anonymisieren. Das App-Protokoll kann weiterhin CUPS-Warnungen und Fehlermeldungen enthalten.

### Auswertung

- `[IPP lokal]` zeigt u. a. die Queue-UUID, Annahmebereitschaft, Formate, A4 und Auflösung. `[mDNS]` vergleicht die lokalen Avahi-Daten für Host-IP, Port, Pfad und UUID. Ein fehlender Eintrag bei der einmaligen Abfrage kann auch eine verzögerte Anmeldung bedeuten.
- `[IPP]` zeigt bekannte CUPS-Pfade. Query-Parameter, Jobnummern, fremde Dateinamen und unbekannte Pfade werden in der Zugriffsübersicht ausgeblendet. Ein GET mit 404 betrifft eine Ressource, z. B. ein Bild. IPP-Operationen verwenden POST. Zum Verbindungsvergleich die CUPS-Druckerseite in einem Browser neu laden.
- `Get-Printer-Attributes successful-ok` bestätigt eine erfolgreiche CUPS-Antwort. Die Verarbeitung am Handy ist damit noch offen. `Print-Job successful-ok` bestätigt die Annahme des Druckauftrags. Den Ausdruck am Gerät prüfen.
- Der Testmodus ersetzt die CUPS-Ankündigung durch einen Avahi-Eintrag mit den von CUPS gelesenen Formaten und der Queue-UUID. Der AirPrint-Untertyp wird nur mit gemeldeter URF-Unterstützung gesetzt. TLS am Server und der Reverse Proxy bleiben aktiv. Eine Verbesserung grenzt die Ursache auf die Erkennung oder die Protokollwahl ein. Sie beweist keinen Zertifikatsfehler. Falls die Ankündigung ausfällt, den Testmodus ausschalten.

### Speicherung ab Beta 9

CUPS verwaltet seine Warteschlange, PPD und eigenen TLS-Schlüssel in `/data/printbridge-cups`. Diese Dateien können in App-Backups enthalten sein. Backups vertraulich behandeln und nicht zwei Kopien derselben Identität im selben Netz betreiben. Ist `/data` für die Filter nicht durchsuchbar, bleibt die Konfiguration im Container und die App meldet das beim Start. Die App ändert keine Berechtigungen von `/data`. Spool und Auftragsverlauf werden nicht in dieses Verzeichnis verlegt. Offene Druckaufträge vor Updates abschließen.

### Gegenprobe unter Windows

Mit `Get-Printer | Format-Table Name,DriverName,PortName` die Anschlüsse prüfen. Bei mehreren Einträgen den automatisch erkannten Drucker und den direkt per CUPS-URL eingerichteten Drucker getrennt prüfen. Uhrzeiten und Treiber notieren. Ein WSD-Port allein belegt keine bestimmte Fehlerursache. Für den Vergleich die im Bedienfeld angegebene Warteschlange verwenden, nicht die RAW-Adresse des ESP.
