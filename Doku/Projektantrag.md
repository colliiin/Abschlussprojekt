# Projektantrag – Abschlussprojekt  
**Fachinformatiker für Anwendungsentwicklung**

---

## Angaben zum Auszubildenden

- **Name:** Collin Brandon Howe  
- **Ausbildungsberuf:** Fachinformatiker für Anwendungsentwicklung  
- **Ausbildungsbetrieb:** EDAG Engineering GmbH  
- **Ausbildungsort:** Warmenau / Heinenkamp  

---

## Projektbetreuer im Unternehmen

- **Name:** Cagkan Arda Sengenc  
- **Position:** Senior Systems Engineer  
- **Abteilung:** Systementwicklung  

---

## Projektbezeichnung  
**Konzeption und Entwicklung eines webbasierten Auswertungstools zur Analyse und Visualisierung von CANedge-Messdaten**

---

## Projektumfeld
Das Projekt wird bei der **EDAG Engineering GmbH** am Standort **Warmenau / Heinenkamp** durchgeführt.  
EDAG ist ein international tätiger Entwicklungsdienstleister in der Automobilindustrie.

Im Rahmen von Entwicklungs- und Testprojekten fallen regelmäßig umfangreiche CAN-Messdaten aus Fahrzeugen und Testsystemen an. Diese Daten enthalten zentrale Informationen über Fahrzeugzustände und -verhalten, müssen jedoch effizient ausgewertet und verständlich aufbereitet werden, um im Entwicklungsprozess nutzbar zu sein.

---

## Ist-Zustand
Die Auswertung von CANedge-Messdaten erfolgt derzeit über mehrere, teilweise manuelle Arbeitsschritte. Die Logger-Dateien müssen zunächst ausgelesen und anschließend mit unterschiedlichen Werkzeugen weiterverarbeitet werden.

Die Interpretation der Rohdaten erfolgt häufig manuell unter Verwendung von DBC-Dateien. Dadurch ist ein hohes Maß an Fachwissen erforderlich. Der gesamte Prozess ist zeitaufwendig, wenig standardisiert und fehleranfällig. Eine zentrale, einheitliche Oberfläche zur Verarbeitung, Analyse und Visualisierung der Messdaten existiert aktuell nicht.

Dies führt zu erhöhtem Zeitaufwand bei der Datenauswertung und erschwert die Vergleichbarkeit von Messergebnissen zwischen verschiedenen Projekten.

---

## Soll-Zustand
Ziel ist die Entwicklung eines **internen webbasierten Tools**, das die Auswertung von CANedge-Messdaten vereinheitlicht und deutlich vereinfacht.

Die Anwendung soll es ermöglichen, Messdaten über eine zentrale Oberfläche zu importieren, automatisiert zu verarbeiten und übersichtlich darzustellen. Durch die Nutzung von DBC-Dateien werden die Rohdaten automatisch in interpretierbare Fahrzeugwerte umgerechnet.

Die Wahl einer Web-Anwendung ermöglicht einen plattformunabhängigen Zugriff innerhalb des Unternehmens, ohne lokale Installation zusätzlicher Software. Der Auswerteprozess wird dadurch schneller, transparenter und weniger fehleranfällig.

---

## Projektziel
Ziel des Projekts ist die Umsetzung einer Web-Anwendung mit folgenden Funktionen:

- Import von CANedge-Messdateien (z. B. CSV)
- Automatische Prüfung und Validierung der Messdaten (verwendbar / nicht verwendbar)
- Verarbeitung der Rohdaten mithilfe von DBC-Dateien
- Umrechnung und Vereinheitlichung der Messwerte
- Berechnung relevanter Kennzahlen (Minimum, Maximum, Durchschnitt)
- Strukturierte Speicherung der verarbeiteten Daten
- Bereitstellung der Daten über eine REST-API
- Visualisierung der Messdaten in Diagrammen und Tabellen
- Anzeige der CAN-Signale in einer übersichtlichen hierarchischen Trace-Ansicht
- Start- und Stop-Funktion zum gezielten Aktivieren und Beenden eines Traces

---

## Projektabgrenzung
Nicht Bestandteil des Projekts sind:

- Echtzeit-CAN-Aufzeichnungen direkt am Fahrzeug
- Entwicklung einer nativen Desktop- oder Mobile-Anwendung
- Anbindung an externe Cloud- oder Fremdsysteme

---

## Technische Umsetzung

### Architektur
Die Anwendung wird nach dem **MVC-Prinzip** umgesetzt.  
Diese Architektur ermöglicht eine klare Trennung von Benutzeroberfläche, Geschäftslogik und Datenhaltung und verbessert dadurch Wartbarkeit, Erweiterbarkeit und Testbarkeit der Anwendung.

---

### Frontend
Das Frontend wird als Web-App mit **React (Vite)** umgesetzt.  
React ermöglicht eine modulare und komponentenbasierte Entwicklung, wodurch eine übersichtliche und wartbare Benutzeroberfläche entsteht. Vite sorgt zusätzlich für kurze Build- und Ladezeiten während der Entwicklung.

Die Messdaten werden dargestellt als:
- Liniendiagramme (z. B. Geschwindigkeit über Zeit)
- Tabellen mit Sortier-, Filter- und Suchfunktionen

Zusätzlich stehen Filtermöglichkeiten zur Verfügung, mit denen:
- Zeiträume eingegrenzt
- bestimmte Signale ausgewählt
- einzelne Geräte gefiltert werden können

Ein Trace-Fenster stellt die CAN-Signale hierarchisch dar:
- CAN-Bus  
  → Botschaft  
  → Signal  

Über Start- und Stop-Buttons kann ein Trace gezielt aktiviert oder beendet werden.

---

### Backend
Das Backend wird mit **Python und FastAPI** umgesetzt und stellt eine **REST-API** bereit.

FastAPI ermöglicht eine performante und klar strukturierte API-Entwicklung sowie eine automatische API-Dokumentation. Python eignet sich besonders für die Verarbeitung und Analyse von Messdaten.

Aufgaben des Backends:
- Import und Parsing der CANedge-Dateien
- Verarbeitung der Messdaten mithilfe von DBC-Dateien
- Umrechnung und Vereinheitlichung der Daten
- Berechnung von Kennzahlen (Minimum, Maximum, Durchschnitt)
- Validierung der Messdaten
- Bereitstellung der verarbeiteten Daten über API-Endpunkte

---

### Datenhaltung
Die verarbeiteten Messdaten werden strukturiert gespeichert, beispielsweise in Array-basierten Datenstrukturen.  
Die Daten werden logisch getrennt nach:
- Gerät
- Zeitstempel
- CAN-Bus
- Botschaft
- Signal

Diese Struktur ermöglicht eine effiziente Weiterverarbeitung und Visualisierung der Daten.

---

## Zeitplanung (Gesamt: ca. 80 Stunden)

- **Analysephase / Vorbereitung (ca. 10-14 Std.)**  
  Analyse des Ist-Zustands, Definition der Anforderungen, Erstellung eines Soll-Konzepts und Wirtschaftlichkeitsbetrachtung  

- **Planung / Entwurf (ca. 20-25 Std.)**  
  Datenmodellierung, Erstellung von UML-Diagrammen sowie Entwurf der Benutzeroberfläche  

- **Durchführung / Implementierung (ca. 20-25 Std.)**  
  Umsetzung der Anwendung im Frontend und Backend  

- **Testphase (ca. 8 Std.)**  
  Durchführung von Modul- und Abnahmetests sowie Fehlerkorrekturen  

- **Dokumentation (ca. 10–12 Std.)**  
  Erstellung der vollständigen Projektdokumentation  

---

## Erfolgskriterien
Das Projekt gilt als erfolgreich abgeschlossen, wenn ein Anwender:

- CANedge-Dateien selbstständig über die Web-Oberfläche importieren kann  
- die Messdaten automatisch korrekt mithilfe von DBC-Dateien ausgewertet werden  
- relevante Messwerte übersichtlich filtern und visualisieren kann  
- die dargestellten Ergebnisse fachlich korrekt und nachvollziehbar sind  

---

## Wirtschaftlicher und organisatorischer Nutzen
Durch die Automatisierung der Datenverarbeitung reduziert das Tool den manuellen Auswerteaufwand deutlich.  
Zeitintensive und fehleranfällige Zwischenschritte entfallen, wodurch sich die Auswertungszeit pro Messung erheblich verkürzt.

Zusätzlich wird der Auswerteprozess standardisiert, was die Vergleichbarkeit von Messergebnissen verbessert und die Fehlerquote senkt.  
Dies führt langfristig zu effizienteren Entwicklungs- und Testabläufen sowie zu einer besseren Nutzung vorhandener Messdaten.

---

## Projektergebnis
Als Projektergebnis entsteht ein funktionsfähiges internes Web-Tool, mit dem CANedge-Messdaten zentral importiert, verarbeitet, analysiert und visualisiert werden können.  
Die Anwendung ersetzt manuelle Auswerteschritte und unterstützt eine strukturierte, effiziente und nachvollziehbare Analyse von Fahrzeugmessdaten.
