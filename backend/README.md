# CANlytics Backend

## Setup

Core backend dependencies:

```powershell
pip install -r requirements.txt
```

Optional dependencies for real MF4-backed visualization and DBC decoding:

```powershell
pip install -r requirements-mf4.txt
```

The backend degrades gracefully when the optional MF4/DBC packages are not available.
In that case the visualization endpoint keeps returning fallback preview series.

## Starten

```powershell
& "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Relevante Tests

```powershell
& "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\.venv\Scripts\python.exe" -m unittest tests.test_mf4_frame_decoder -v
& "C:\Users\ch91875\OneDrive - EDAG Engineering GmbH\cAll\Projects\.venv\Scripts\python.exe" -m unittest tests.test_visualization_service -v
```

## Hinweis zur lokalen Fehlersuche

Wenn lokal alte API-Antworten oder `Not Found`-Fehler auftreten, ist moeglicherweise
nicht der Code veraltet, sondern ein alter laufender Backend-Prozess. In dem Fall das
Backend bitte komplett neu starten.
