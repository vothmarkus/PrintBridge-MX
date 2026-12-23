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


## Android meldet „Drucker momentan nicht verfügbar“

Bei leerer Warteschlange `ipp_diagnose` einschalten, speichern und die App neu starten. Den Druckdialog am Handy neu öffnen und die Uhrzeit notieren. Bei einer Störung die Druckerseite im Browser desselben Handys neu laden. Im App-Protokoll anhand der Client-IP vergleichen:

- GET ist der Kontrollaufruf im Browser. POST mit Get-Printer-Attributes ist die IPP-Abfrage. HTTP 200 allein genügt nicht, auch das IPP-Ergebnis prüfen.
- Fehlt der POST, können unter anderem Erkennung, Netzwerk oder TLS vor dem HTTP-Aufruf betroffen sein. Auf zeitgleiche CUPS-Fehler achten. Ein erfolgreicher POST beweist nicht, dass der Client die Antwort verarbeitet hat.
- Bei grauem Knopf ist kein Print-Job zu erwarten. Es ist kein Testausdruck nötig.

Anschließend Diagnose ausschalten und App neu starten. Das HA-Protokoll kann IP-Adressen, Zeiten, Vorgänge und CUPS-Fehlermeldungen enthalten. Vor Weitergabe anonymisieren. Die Diagnose zeichnet keine Druckinhalte auf.

### Gegenprobe unter Windows

Mit `Get-Printer | Format-Table Name,DriverName,PortName` die Anschlüsse prüfen. Bei mehreren Einträgen den automatisch erkannten Drucker und den direkt per CUPS-URL eingerichteten Drucker getrennt prüfen. Uhrzeiten und Treiber notieren. Ein WSD-Port allein belegt keine bestimmte Fehlerursache. Für den Vergleich die im Bedienfeld angegebene Warteschlange verwenden, nicht die RAW-Adresse des ESP.
