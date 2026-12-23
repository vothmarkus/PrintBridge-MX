# Änderungen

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
