# CANlytics

CANlytics ist eine bestehende interne Webanwendung zur Analyse von CANedge-Daten.
Die Anwendung fuehrt durch einen dreistufigen Ablauf:

1. Messdatei importieren
2. Verfuegbare CAN-Signale auswaehlen
3. Ausgewaehlte Signale visualisieren

Die bestehende Architektur wurde inkrementell erweitert. Import, Auswahl und Anzeige
bleiben erhalten, waehrend die Visualisierung bereits echte und fallback-basierte
Datenquellen unterscheiden kann.

## Tech Stack

- Frontend: React + TypeScript + Vite
- Backend: FastAPI
- Auth: Keycloak

## Projektstatus

Folgendes funktioniert bereits:

- Import von MF4- oder CSV-Messdateien
- Upload, Auswahl und Verwaltung mehrerer DBC-Dateien
- Dynamischer Signal-Katalog aus der ausgewaehlten DBC-Datei
- Mehrfachauswahl von Signalen im Workflow-State
- SVG-basierte technische Chart-Karten in der Anzeige
- Suche und Filter in Auswahl und Anzeige
- Mixed-Mode in der Visualisierung:
  - echte Messreihen, wenn dekodierbar
  - Vorschau-/Fallback-Reihen fuer nicht aufloesbare Signale
- MF4-Rohframe-Dekodierung ueber DBC als vorbereiteter und bereits genutzter Realdatenpfad

## Bekannte Grenzen

Der aktuelle Stand ist ein sauberes MVP, aber noch kein vollstaendig robustes
CANedge-Produkt fuer alle Datenfaelle.

Aktuelle Grenzen:

- Signal-Katalog basiert weiterhin primaer auf der ausgewaehlten DBC-Datei
- MF4-Rohframe-Dekodierung ist vorhanden, aber noch nicht fuer alle OBD-/WWH-OBD-Faelle vollstaendig robust
- Nicht jedes ausgewaehlte Signal kann bereits aus realen MF4-Daten aufgeloest werden
- In diesen Faellen bleibt die Visualisierung bewusst auf Vorschau-/Fallback-Daten stabil
- Erweiterte Chart-Interaktionen wie Zoom oder Hover-Tooltip sind noch nicht umgesetzt

## Empfohlener Demo-Flow

Die verlaesslichste Test- und Demo-Kombination ist aktuell:

- Messdatei: `Doku/Data/11-bit-obd2.MF4`
- DBC: `Doku/Data/regular-version (asammdf)/OBD-v4.1.dbc`

Sinnvoller Demo-Ablauf:

1. Keycloak, Backend und Frontend starten
2. `11-bit-obd2.MF4` hochladen
3. `OBD-v4.1.dbc` auswaehlen
4. Signale wie `S01PID0C_EngineRPM` und `S01PID0D_VehicleSpeed` waehlen
5. In `Anzeigen` reale und fallback-basierte Reihen pruefen
6. Suche, Filter, Info-Popup, Signal-Entfernen und Chart-Overlay demonstrieren

## Starten

### 1. Keycloak

```powershell
cd "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\Abschlussprojekt - CANedge Datenanalyse"
docker compose up -d
```

### 2. Backend

```powershell
cd "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\Abschlussprojekt - CANedge Datenanalyse\backend"
& "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\.venv\Scripts\python.exe" -m pip install -r ".\requirements.txt"
& "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\.venv\Scripts\python.exe" -m pip install -r ".\requirements-mf4.txt"
& "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Frontend

```powershell
cd "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\Abschlussprojekt - CANedge Datenanalyse\CANlytics"
npm install
npm run dev
```

Frontend:
- `http://localhost:5173`

Backend:
- `http://127.0.0.1:8000`

Keycloak:
- `http://localhost:8080`

## Wichtiger Laufzeithinweis

Wenn lokal ein unerwarteter `Not Found`-Fehler oder altes Verhalten auftritt, ist die
Ursache moeglicherweise kein Codefehler, sondern ein veralteter laufender Backend-Prozess.
In diesem Fall das Backend bitte komplett neu starten.

## Weitere Doku

- Backend-Setup: [backend/README.md](./backend/README.md)
- Frontend-Setup: [CANlytics/README.md](./CANlytics/README.md)
- Abgabe-Checkliste: [Doku/ABGABE_CHECKLISTE.md](./Doku/ABGABE_CHECKLISTE.md)
