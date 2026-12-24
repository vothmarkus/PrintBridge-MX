# Änderungen

## 1.0.2

- Auftragsverlauf mindestens eine Minute, bei Neuinstallationen eine Minute. So können Clients nach Abschluss den Status abrufen. Druckdateien werden weiterhin nach Abschluss gelöscht.
- Neue Installationen finden eine einzelne PrintBridge MX per mDNS und ermitteln das zugelassene Drucknetz aus der lokalen Schnittstelle zum ESP. Die Automatik kann pro Feld durch feste Werte ersetzt werden.
- Vor dem Update ggf. den alten Wert 0 auf 1 ändern. Bestehende feste Adressen und die ESP-Firmware bleiben unverändert.

## 1.0.1

- Bei aktivem Fingerbot-Signal wartet das CUPS-Backend bis zu 30 Sekunden auf den Druckport. Ist der Drucker bereits verbunden, beginnt die Übergabe sofort.
- Während der Einschaltphase meldet CUPS den Auftrag als in Bearbeitung. Nach Ablauf der Frist gelten die normalen Verbindungsversuche.
- Nur die App aktualisieren. ESPHome 1.0.0, Blueprint, IPP-Adresse und Einstellungen bleiben unverändert.

## 1.0.0

- Deutsche und englische Optionsnamen mit Hilfetexten. Bestehende Schlüssel bleiben erhalten.
- Neue Installationen kündigen standardmäßig nur IPP an. Druckdaten können unverschlüsselt übertragen werden. Die Option betrifft die Netzwerkerkennung. TLS bleibt verfügbar.
- Das Bedienfeld zeigt CUPS-Zustand, Auftragsannahme, Auftragssignal und gewählte Druckersuche getrennt an. Der USB-Status steht am ESPHome-Gerät.
- ESPHome 1.0.0 bündelt Diagnosewerte, synchronisiert LED und Text und verwirft veraltete Papiermeldungen. Bei belegter USB-Schnittstelle bleibt die Einschaltanforderung aus.
- ESPHome separat aktualisieren. YAML und Komponentenordner gemeinsam übernehmen. Einstellungen und Schlüssel sichern.

## 1.0.0-beta.9

- CUPS behält seine Warteschlangenkonfiguration und eigenen TLS-Schlüssel bei Containerwechseln im privaten App-Verzeichnis. Beim Wechsel von Beta 8 kann sich die Druckerkennung einmal ändern. Druckdateien bleiben außerhalb dieses Verzeichnisses.
- Für die von CUPS gemeldete Symbol-URL wird das PrintBridge-Symbol mitgeliefert.
- `ipp_diagnose` zeigt einen Startbericht in der App, vergleicht DNS-SD mit der IPP-Kennung und macht bekannte HTTP-Pfade ohne Abfrageparameter sichtbar.
- `nur_ipp_ankuendigen` ist ein optionaler Vergleichstest im vertrauenswürdigen LAN. Standardmäßig bleibt die automatische CUPS-Ankündigung aktiv. ESPHome, Treiber und Fingerbot bleiben unverändert.

## 1.0.0-beta.8

- Optionaler `proxy_host` als zusätzlicher CUPS-ServerAlias für interne Reverse Proxys. Bei HTTP 400 den DNS-Namen des Proxys eintragen und neu starten. Standardmäßig leer.

## 1.0.0-beta.7

- Optionale IPP-Diagnose im App-Protokoll für sporadisch nicht verfügbare Drucker. Standardmäßig aus. Keine Änderung an ESPHome, Druckeradresse oder Druckverarbeitung.

## 1.0.0-beta.6 · ESPHome 0.3.0

- Installation über das HA-App-Repository, getrennte ESPHome-Quellen und Blueprint.
- Optionale Einschaltanforderung für aktiv verarbeitete CUPS-Aufträge und getrenntes USB.
- Statusanzeige für das Signal im Bedienfeld, dunkles Farbschema.
- Helligkeitsregler für die RGB-LED, 0 % schaltet sie aus. Zwei Compiler-Prozesse.
- Beim Umstieg die bisherigen Netzwerkwerte übernehmen. Die Vorgaben sind Beispiele.

## 1.0.0-beta.5 · ESPHome 0.2.0

- Dynamischer Ingress-Port. USB-Übertragung, Papierstatus und Fehlerzähler.

## 1.0.0-beta.4

- Zeitlich begrenzter Auftragsverlauf.
