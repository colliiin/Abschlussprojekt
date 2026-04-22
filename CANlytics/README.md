# CANlytics Frontend

Frontend fuer die CANedge-Datenanalyse auf Basis von React, TypeScript und Vite.
Die Anwendung fuehrt aktuell durch einen dreistufigen Ablauf:

1. Messdatei und DBC-Dateien importieren
2. Datenkarten fuer die spaetere Ansicht auswaehlen
3. Anzeigeansicht aufbauen

## Projektstruktur

```text
src/
  api/          Kommunikation mit dem Backend
  components/   UI-Komponenten fuer Sidebar, Import, Auswahl und Anzeige
  config/       Zentrale UI- und Laufzeitkonfiguration
  hooks/        Ablauf- und State-Logik
  types/        Gemeinsame TypeScript-Typen
  utils/        Hilfsfunktionen fuer Importstatus und Validierung
```

## Voraussetzungen

- Node.js 20 oder neuer
- laufendes Backend auf `http://localhost:8000`
- laufendes Keycloak auf `http://localhost:8080`

## Entwicklung

```bash
npm install
npm run dev
```

Die App startet standardmaessig ueber Vite und ist lokal unter
`http://localhost:5173` erreichbar.

## Verfuegbare Skripte

- `npm run dev` startet die Entwicklungsumgebung
- `npm run build` erstellt den Produktions-Build
- `npm run lint` prueft den Code mit ESLint
- `npm run preview` startet eine Vorschau des Builds

## Umgebungsvariablen

Folgende Variablen koennen optional ueber eine `.env`-Datei gesetzt werden:

```env
VITE_BACKEND_URL=http://localhost:8000
VITE_KEYCLOAK_URL=http://localhost:8080
VITE_KEYCLOAK_REALM=CANlytics
VITE_KEYCLOAK_CLIENT_ID=myclient
VITE_KEYCLOAK_REDIRECT_URI=http://localhost:5173
```

## Hinweis fuer die Abgabe

Der empfohlene Demo-Flow ist im Projekt-Root beschrieben:

- `../README.md`
- `../Doku/ABGABE_CHECKLISTE.md`
