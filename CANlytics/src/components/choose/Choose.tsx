import { useDeferredValue, useState } from "react";
import DataCard from "./DataCard/DataCard";
import type {
  SignalCatalog,
  SignalCatalogStatus,
} from "../../types/signalCatalog";
import type { UploadedWorkspace } from "../../types/upload";
import "./Choose.css";

type ChooseProps = {
  onBack: () => void;
  onNext: () => void;
  uploadedWorkspace: UploadedWorkspace | null;
  signalCatalog: SignalCatalog | null;
  signalCatalogStatus: SignalCatalogStatus;
  signalCatalogError: string | null;
  selectedSignalIds: string[];
  canProceed: boolean;
  onToggleSignal: (signalId: string) => void;
  onRetrySignalLoad: () => void;
};

type ChooseFilterMode = "all" | "selected" | "unselected";

const Choose = ({
  onBack,
  onNext,
  uploadedWorkspace,
  signalCatalog,
  signalCatalogStatus,
  signalCatalogError,
  selectedSignalIds,
  canProceed,
  onToggleSignal,
  onRetrySignalLoad,
}: ChooseProps) => {
  const [searchQuery, setSearchQuery] = useState("");
  const [filterMode, setFilterMode] = useState<ChooseFilterMode>("all");
  const deferredSearchQuery = useDeferredValue(searchQuery);
  const normalizedSearchQuery = deferredSearchQuery.trim().toLowerCase();

  const renderSignalContent = () => {
    if (!uploadedWorkspace) {
      return (
        <div className="choose-card__state">
          <h2>Kein Upload-Workspace vorhanden</h2>
          <p>
            Für diesen Schritt wird ein erfolgreicher Import benötigt. Bitte
            gehe zurück und lade zuerst eine Messdatei mit passender DBC-Datei
            hoch.
          </p>
        </div>
      );
    }

    if (signalCatalogStatus === "loading" || signalCatalogStatus === "idle") {
      return (
        <div className="choose-card__placeholder-grid" aria-live="polite">
          {Array.from({ length: 6 }).map((_, index) => (
            <div key={index} className="choose-card__placeholder" />
          ))}
        </div>
      );
    }

    if (signalCatalogStatus === "error") {
      return (
        <div className="choose-card__state choose-card__state--error" role="alert">
          <h2>Signale konnten nicht geladen werden</h2>
          <p>{signalCatalogError ?? "Beim Laden ist ein unbekannter Fehler aufgetreten."}</p>
          <button
            type="button"
            className="choose-card__action-button"
            onClick={onRetrySignalLoad}
          >
            Erneut versuchen
          </button>
        </div>
      );
    }

    if (!signalCatalog || signalCatalogStatus === "empty") {
      return (
        <div className="choose-card__state">
          <h2>Keine Signale gefunden</h2>
          <p>
            Die hochgeladene DBC-Datei enthält aktuell keine auswertbaren
            Signale für diesen Workspace oder der Fallback-Katalog konnte keine
            Signale ableiten.
          </p>
        </div>
      );
    }

    const filteredSignals = signalCatalog.signals.filter((signal) => {
      const isSelected = selectedSignalIds.includes(signal.id);
      const matchesFilter =
        filterMode === "all"
          ? true
          : filterMode === "selected"
            ? isSelected
            : !isSelected;

      if (!matchesFilter) {
        return false;
      }

      if (normalizedSearchQuery.length === 0) {
        return true;
      }

      const searchHaystack = [
        signal.name,
        signal.messageName,
        signal.messageIdHex,
        signal.unit ?? "",
        signal.source ?? "",
        signal.channel ?? "",
        signal.description ?? "",
      ]
        .join(" ")
        .toLowerCase();

      return searchHaystack.includes(normalizedSearchQuery);
    });

    return (
      <>
        {signalCatalog.warnings.length > 0 && (
          <div className="choose-card__warnings">
            {signalCatalog.warnings.map((warning) => (
              <p key={warning}>{warning}</p>
            ))}
          </div>
        )}

        <div className="choose-card__toolbar">
          <div className="choose-card__search">
            <input
              type="search"
              value={searchQuery}
              placeholder="Nach Signal, Message, ID oder Einheit suchen"
              aria-label="Signale durchsuchen"
              onChange={(event) => {
                setSearchQuery(event.target.value);
              }}
            />
          </div>

          <div className="choose-card__filter-group" role="group" aria-label="Signalfilter">
            <button
              type="button"
              className={`choose-card__filter-button${
                filterMode === "all" ? " is-active" : ""
              }`}
              onClick={() => {
                setFilterMode("all");
              }}
            >
              Alle
            </button>
            <button
              type="button"
              className={`choose-card__filter-button${
                filterMode === "selected" ? " is-active is-selected" : ""
              }`}
              onClick={() => {
                setFilterMode("selected");
              }}
            >
              Ausgewählt
            </button>
            <button
              type="button"
              className={`choose-card__filter-button${
                filterMode === "unselected" ? " is-active is-unselected" : ""
              }`}
              onClick={() => {
                setFilterMode("unselected");
              }}
            >
              Nicht ausgewählt
            </button>
          </div>
        </div>

        <div className="choose-card__toolbar-summary">
          <span>Gefundene Signale: {filteredSignals.length}</span>
          <span>Gesamt: {signalCatalog.signalCount}</span>
        </div>

        {filteredSignals.length === 0 ? (
          <div className="choose-card__state">
            <h2>Keine Signale für den aktuellen Filter</h2>
            <p>
              Die aktuelle Suche oder der gewählte Filter liefert keine
              Treffer. Passe die Suche an oder wechsle den Filter.
            </p>
          </div>
        ) : (

        <div className="choose-card__grid">
          {filteredSignals.map((signal) => {
            const metadata = [
              `Message ${signal.messageName}`,
              `ID ${signal.messageIdHex}`,
              signal.unit ? `Einheit ${signal.unit}` : null,
              signal.source ? `Quelle ${signal.source}` : null,
              signal.channel ? `Kanal ${signal.channel}` : null,
            ].filter((item): item is string => item !== null);

            return (
              <DataCard
                key={signal.id}
                title={signal.name}
                subtitle={signal.messageName}
                description={signal.description ?? "Keine Beschreibung verfügbar."}
                backendKey={signal.messageIdHex}
                metadata={metadata}
                isSelected={selectedSignalIds.includes(signal.id)}
                onSelect={() => onToggleSignal(signal.id)}
              />
            );
          })}
        </div>
        )}
      </>
    );
  };

  return (
    <section className="choose-card">
      <div className="choose-card__header">
        <h1>Auswählen</h1>
        <button
          type="button"
          className="choose-card__back-button"
          onClick={onBack}
        >
          Zurück zu Importieren
        </button>
      </div>

      <div className="choose-card__summary">
        <p>
          Nach dem Import werden hier die verfügbaren Signale aus dem aktuellen
          Workspace geladen. Wähle die Signale aus, die im nächsten Schritt
          analysiert oder visualisiert werden sollen.
        </p>

        <div className="choose-card__summary-meta">
          <span>
            Messdatei:{" "}
            {signalCatalog?.measurement.fileName ??
              uploadedWorkspace?.measurementFile ??
              "Nicht verfügbar"}
          </span>
          <span>DBC: {uploadedWorkspace?.selectedDbc ?? "Nicht verfügbar"}</span>
          <span>Signale: {signalCatalog?.signalCount ?? 0}</span>
          <span>Ausgewählt: {selectedSignalIds.length}</span>
        </div>
      </div>

      {renderSignalContent()}

      <div className="choose-card__footer">
        <button
          type="button"
          className="choose-card__next-button"
          disabled={!canProceed || signalCatalogStatus !== "ready"}
          onClick={onNext}
        >
          Weiter zu Anzeigen
        </button>
      </div>
    </section>
  );
};

export default Choose;
