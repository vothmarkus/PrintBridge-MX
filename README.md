![PrintBridge MX](printbridge_mx/logo.png)

# PrintBridge MX 1.0.2

Ein USB-Laserdrucker als Netzwerkdrucker für Windows, Android und iOS. Getestetes Gerät ist ein Samsung M262x/282x (USB 04e8:331e) mit einem ESP32-S3. Der Rechner oder das Handy übergibt den Auftrag per IPP an CUPS. Auf dem Home-Assistant-Host erzeugt SpliX die Druckdaten. Der ESP überträgt sie über USB und meldet den Druckerstatus.

| Teil | Aufgabe |
| --- | --- |
| [Home-Assistant-App](printbridge_mx/DOCS.md) | CUPS, SpliX, IPP, optionale Erkennung über mDNS, Testseite und Warteschlange |
| [ESPHome](esphome/README.md) | USB-Host, TCP 9100, Papierstatus, Übertragungszähler und dimmbare RGB-LED |
| [Fingerbot-Blueprint](blueprints/fingerbot.yaml) | Optionaler Tastendruck bei einem wartenden Auftrag und getrennter USB-Verbindung |

## Installation

1. ESP32-S3 mit USB-Host vorbereiten. Feste DHCP-Zuordnungen für ESP und HA einrichten. Die IP des HA-Hosts in der ESPHome-Konfiguration eintragen.
2. [Repository in Home Assistant hinzufügen](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fvothmarkus%2FPrintBridge-MX). Alternativ im App-Store unter Repositories `https://github.com/vothmarkus/PrintBridge-MX` eintragen.
3. **PrintBridge MX** installieren. Bei einer einzelnen PrintBridge im vertrauenswürdigen LAN beide Adressfelder auf `auto` lassen. ESP zuerst starten und das erkannte Drucknetz im App-Protokoll prüfen. Testseite aus dem Bedienfeld drucken.
4. Zum Drucken ausschließlich die IPP-Adresse aus dem Bedienfeld benutzen. Der ESP selbst bietet kein IPP an.
5. Optional [Blueprint importieren](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fvothmarkus%2FPrintBridge-MX%2Fblob%2Fmain%2Fblueprints%2Ffingerbot.yaml) und wie in der [App-Anleitung](printbridge_mx/DOCS.md) konfigurieren.

## Update von 1.0.0 oder 1.0.1

Falls der Verlauf auf 0 steht, vorab auf 1 Minute setzen. Nur die Home-Assistant-App bei leerer Warteschlange aktualisieren. Feste IP- und Netzangaben bleiben erhalten. ESPHome 1.0.0 und der Blueprint bleiben kompatibel. Mit aktivem Fingerbot-Signal wartet die App beim Einschalten bis zu 30 Sekunden auf den Druckport.

## Update von der Beta

1. Warteschlange leeren lassen und App-Optionen sichern. Im HA-Store aktualisieren. Die technischen Schlüssel und der Blueprint bleiben gleich.
2. Unter **Konfiguration** die Druckersuche und **Nur IPP ankündigen** prüfen. Beide sind bei Neuinstallationen aktiv. Das reduziert Probleme bei der Android-Erkennung, erlaubt aber unverschlüsselten Druck. Bei vertraulichen Dokumenten den Transport gesondert absichern.
3. ESPHome separat aktualisieren. [YAML und Komponente](esphome/) zusammen übernehmen und lokale Werte für `cups_host`, LED-Pin und Schlüssel beibehalten. Das App-Update flasht den ESP32 nicht.
4. Eine Testseite senden. Im Bedienfeld die CUPS-Warteschlange und in Home Assistant am ESPHome-Gerät **Druckerstatus** und **Letzte Übertragung** kontrollieren.

## Grenzen

Nur für ein vertrauenswürdiges lokales Netz. Alle zugelassenen Clients können ohne Anmeldung drucken und damit bei aktivierter Automation den Drucker einschalten. RAW und die optionalen UDP-Meldungen sind unverschlüsselt. Eine Quell-IP-Prüfung ist keine Authentifizierung. Keine Ports ins Internet weiterleiten. Das Projekt richtet sich an dieses USB-Modell und ersetzt keinen universellen Druckertreiber.

Die Warteschlange gehört CUPS. Nach dem Absenden kann der Client den Status in CUPS prüfen. Bei einem Abbruch nach Beginn der USB-Übertragung sind unvollständige oder doppelte Seiten möglich. Offene Aufträge können bei einem Update verloren gehen. Seit Beta 9 speichert die App die Druckerkonfiguration samt UUID und CUPS-Schlüsseln im privaten App-Verzeichnis, sofern es für die CUPS-Filter durchsuchbar ist. Backups vertraulich behandeln. Siehe [Diagnose und Vergleich der Druckererkennung](printbridge_mx/DOCS.md#druckererkennung-prüfen).

## Entwicklung

`sh tests/run.sh` unter Linux mit Python 3 und g++ ausführen. Die Tests verwenden lokale Sockets und einen simulierten USB-Host. TCP 9100 und UDP 9101 müssen auf dem Testrechner frei sein. Die Tests bitte in einem isolierten Netz starten. Der App-Build prüft die SpliX-Quellen, die generierte PPD und eine Raster-Testseite. Änderungen stehen im [Changelog](printbridge_mx/CHANGELOG.md). SpliX und die davon abgeleitete Samsung-PPD unterliegen den mitgelieferten [Lizenzbedingungen](printbridge_mx/COPYING).
