# ESPHome 1.0.0 · USB-Brücke

Ausgelegt für ESPHome 2026.12.2 mit ESP-IDF, ESP32-S3-DevKitC-1 mit 16 MB Flash und 8 MB Octal PSRAM. Der Drucker muss am nativen USB-Host stecken, die USB-UART-Buchse dient zum Flashen und zur Versorgung. Die Firmware beansprucht Interface 0, Alternate 0, Bulk OUT 0x02 mit 64 Byte. Keine UART-Druckerverbindung.

## Einrichtung

1. Die Datei `printbridge-mx.yaml` und das Verzeichnis `components/printbridge_mx` neben die anderen Geräte im ESPHome-Konfigurationsordner kopieren. Für ein Update beide ersetzen, bisherige lokale Einstellungen vorher sichern.
2. In der YAML oben `cups_host` auf die IPv4-Adresse des CUPS-Hosts setzen. Das Limit von zwei Compiler-Prozessen ist voreingestellt. GPIO48 ist der angenommene Pin der adressierbaren WS2812-RGB-LED. Manche Board-Revisionen nutzen GPIO38. Vor dem Ändern den Schaltplan prüfen.
3. In der lokalen `secrets.yaml` müssen `wifi_ssid`, `wifi_password` und `printbridge_api_key` existieren. Für neue Geräte den Base64-Schlüssel mit `openssl rand -base64 32` erzeugen. Bei Updates denselben API- und OTA-Schlüssel behalten. Keine Schlüssel oder kompilierten Abbilder veröffentlichen.
4. YAML im Device Builder validieren und installieren. Bei der Ersteinrichtung USB-UART verwenden, später ist verschlüsseltes OTA möglich. Home Assistant über die ESPHome-Integration verbinden. Für den Blueprint wird keine Freigabe direkter HA-Aktionen an das Gerät benötigt.
5. Die erste Testseite über CUPS senden und die Zähler vergleichen. Ein erfolgreicher USB-Transfer bestätigt keinen Papierauswurf. Bei abgezogenem USB-Kabel nimmt TCP 9100 keine neuen Daten an. Nach einem Übertragungsfehler Warteschlange kontrollieren, Teilauftrag am Gerät abbrechen und USB neu verbinden oder ESP neu starten.

## Anzeigen

Im Gerätebereich **Konfiguration** regelt **Status-LED Helligkeit** die RGB-LED zwischen 0 und 100 %. Der Startwert beträgt 8 %. 0 schaltet sie aus. Die Einstellung wird nach der ESPHome-Speicherverzögerung dauerhaft gespeichert. Die fest verdrahtete Betriebsanzeige lässt sich so nicht dimmen.

| Farbe | Zustand |
| --- | --- |
| Grün | Bereit |
| Blau | USB-Datenübertragung |
| Rot | Papier leer, Druckerfehler, USB-Fehler oder Druckport nicht verfügbar |
| Violett | USB getrennt |
| Orange | Einschaltanforderung |
| Gedimmtes Gelb | Offline oder noch kein gültiger Status |

Der USB-Klassenstatus wird im Leerlauf alle fünf Sekunden abgefragt. Nach einer Übertragung folgt die Abfrage im nächsten freien Durchlauf. Bei getrennter Verbindung, Übertragungsfehler oder ungültiger Antwort wird **Papier leer** unbekannt. „USB getrennt“ kann auch ein loses Kabel bedeuten. „Bereit“ entspricht dem USB-Portstatus mit gesetzten Bits für ausgewählt und fehlerfrei, ohne Papiermangel.

**Druckerstatus** und LED werden alle 250 ms gemeinsam ausgewertet. Kurze Aufträge können zwischen zwei Anzeigen liegen. **Übertragung aktiv** zeigt den laufenden Datenstrom. Währenddessen gilt der letzte USB-Messwert. Papiermangel und Fehler haben Vorrang.

## Diagnose in Home Assistant

- **USB verbunden** und **Einschaltanforderung** bleiben für die Automation aktiviert. **WLAN Signal**, **USB Übertragungen**, **Übertragungsfehler** und **Letzte Übertragung** helfen bei der Fehlersuche. Die Zähler starten nach einem Neustart bei null.
- **IP Adresse**, **Laufzeit**, **Letzte Datenmenge**, **Letzte Dauer** und **Abgewiesene Verbindungen** sind bei neuen Geräten standardmäßig deaktiviert. Bei Bedarf unter Gerät → Entitäten einschalten. Bestehende Einstellungen der Entitätsregistrierung können abweichen.
- Die Datenmenge zählt empfangene TCP-Bytes einschließlich eines möglichen Teilauftrags. „USB übertragen“ setzt erfolgreiche USB-Rückmeldungen voraus. Nach einem Teilabbruch sperrt die Brücke weitere Aufträge bis zum Neuverbinden. Den Auftrag am Drucker kontrollieren.

 Ein UDP-Hinweis geht ausschließlich vom konfigurierten CUPS-Host ein. Der ESP verwirft Einzelmeldungen und setzt die Anforderung bei verbundenem USB, einer Endmeldung oder nach elf Sekunden ohne Folgemeldung zurück.
