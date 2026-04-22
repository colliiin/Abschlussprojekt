# Abgabe-Checkliste

## 1. Demo absichern

- [ ] Keycloak gestartet
- [ ] Backend gestartet
- [ ] Frontend gestartet
- [ ] Demo-Daten vorbereitet:
  - `Doku/Data/11-bit-obd2.MF4`
  - `Doku/Data/regular-version (asammdf)/OBD-v4.1.dbc`
- [ ] Import von Messdatei und DBC funktioniert
- [ ] Signal-Auswahl funktioniert
- [ ] Anzeige mit mindestens zwei Signalen funktioniert
- [ ] Suche und Filter in `Auswaehlen` funktionieren
- [ ] Suche und Filter in `Anzeigen` funktionieren
- [ ] Chart vergroessern / Overlay funktioniert
- [ ] Info-Popup funktioniert
- [ ] Signal per Minus-Button entfernen funktioniert

## 2. Technische Checks

- [ ] Frontend-Lint erfolgreich:
  - `npm run lint`
- [ ] Frontend-Build erfolgreich:
  - `npm run build`
- [ ] Backend-Tests erfolgreich:
  - `python -m unittest tests.test_mf4_frame_decoder -v`
  - `python -m unittest tests.test_visualization_service -v`
- [ ] Optional: pruefen, ob der aktuelle Visualisierungs-Endpoint wirklich aktiv ist
  - `http://127.0.0.1:8000/openapi.json`

## 3. Inhaltlich sauber kommunizieren

- [ ] In der Praesentation klar sagen, dass CANlytics inkrementell auf einem bestehenden Projekt erweitert wurde
- [ ] Betonen, dass Import, Auswahl und Anzeige als zusammenhaengender Workflow funktionieren
- [ ] Betonen, dass echte und fallback-basierte Visualisierung bereits unterschieden werden
- [ ] Offen benennen, dass die MF4-Rohframe-Dekodierung vorbereitet und teilweise real funktioniert, aber noch nicht fuer alle Faelle vollstaendig robust ist
- [ ] Offen benennen, dass lokale Laufzeitprobleme auch durch einen veralteten laufenden Backend-Prozess entstehen koennen

## 4. Gute Abschlussbotschaft

Die Anwendung ist als MVP fachlich nachvollziehbar, technisch sauber strukturiert und
gezielt auf spaetere Erweiterung vorbereitet. Nicht alles ist vollstaendig ausentwickelt,
aber der aktuelle Stand ist stabil, demonstrierbar und sinnvoll erweiterbar.
