import {
  useCallback,
  useDeferredValue,
  useEffect,
  useEffectEvent,
  useState,
} from "react";
import { loadSignalVisualization } from "../../api/signalVisualization";
import type { SignalDefinition } from "../../types/signalCatalog";
import type {
  SignalVisualization,
  SignalVisualizationStatus,
} from "../../types/signalVisualization";
import type { UploadedWorkspace } from "../../types/upload";
import DisplayStateCard from "./DisplayStateCard";
import SignalChartCard from "./SignalChartCard";
import "./Display.css";

type DisplayProps = {
  onBack: () => void;
  selectedSignals: SignalDefinition[];
  uploadedWorkspace: UploadedWorkspace | null;
  onRemoveSignal: (signalId: string) => void;
};

type DisplayFilterMode = "all" | "real" | "preview";

const Display = ({
  onBack,
  selectedSignals,
  uploadedWorkspace,
  onRemoveSignal,
}: DisplayProps) => {
  const [visualization, setVisualization] = useState<SignalVisualization | null>(
    null
  );
  const [visualizationStatus, setVisualizationStatus] =
    useState<SignalVisualizationStatus>("idle");
  const [visualizationError, setVisualizationError] = useState<string | null>(null);
  const [expandedSignalId, setExpandedSignalId] = useState<string | null>(null);
  const [isDetailsOpen, setIsDetailsOpen] = useState(false);
  const [signalIdPendingRemoval, setSignalIdPendingRemoval] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [filterMode, setFilterMode] = useState<DisplayFilterMode>("all");

  const selectedSignalKey = selectedSignals.map((signal) => signal.id).join("|");
  const deferredSearchQuery = useDeferredValue(searchQuery);
  const chartColors = ["#d71946", "#455561", "#949ca3", "#b8aca5", "#d8cfc9"];

  const getOverallDataQualityLabel = (visualizationData: SignalVisualization) => {
    if (
      visualizationData.dataSource.containsRealData &&
      visualizationData.dataSource.containsPreviewData
    ) {
      return "Teilweise reale Daten";
    }

    if (visualizationData.dataSource.isPreview) {
      return "Vorschau-Daten";
    }

    if (visualizationData.dataSource.isRealData) {
      return "Reale Messdaten";
    }

    return visualizationData.sampleSource;
  };

  const requestVisualization = useCallback(async () => {
    if (!uploadedWorkspace) {
      setVisualization(null);
      setVisualizationStatus("error");
      setVisualizationError(
        "Es ist kein gültiger Upload-Workspace vorhanden. Bitte gehe zum Import zurück."
      );
      return;
    }

    if (selectedSignalKey.length === 0) {
      setVisualization(null);
      setVisualizationStatus("empty");
      setVisualizationError(null);
      return;
    }

    setVisualizationStatus("loading");
    setVisualizationError(null);

    try {
      const nextVisualization = await loadSignalVisualization(
        uploadedWorkspace.workspaceId,
        uploadedWorkspace.selectedDbc,
        selectedSignalKey.split("|").filter((signalId) => signalId.length > 0)
      );

      setVisualization(nextVisualization);
      setExpandedSignalId(null);
      setIsDetailsOpen(false);
      setVisualizationStatus(
        nextVisualization.series.length > 0 ? "ready" : "empty"
      );
    } catch (error) {
      setVisualization(null);
      setVisualizationStatus("error");
      setVisualizationError(
        error instanceof Error
          ? error.message
          : "Die Visualisierungsdaten konnten nicht geladen werden."
      );
    }
  }, [selectedSignalKey, uploadedWorkspace]);

  const loadVisualizationFromEffect = useEffectEvent(() => {
    void requestVisualization();
  });

  useEffect(() => {
    if (!uploadedWorkspace || selectedSignalKey.length === 0) {
      return;
    }

    loadVisualizationFromEffect();
  }, [selectedSignalKey, uploadedWorkspace]);

  useEffect(() => {
    if (!expandedSignalId && !isDetailsOpen && !signalIdPendingRemoval) {
      return;
    }

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setExpandedSignalId(null);
        setIsDetailsOpen(false);
        setSignalIdPendingRemoval(null);
      }
    };

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [expandedSignalId, isDetailsOpen, signalIdPendingRemoval]);

  const signalPendingRemoval = selectedSignals.find(
    (signal) => signal.id === signalIdPendingRemoval
  );

  const confirmSignalRemoval = () => {
    if (!signalIdPendingRemoval) {
      return;
    }

    if (expandedSignalId === signalIdPendingRemoval) {
      setExpandedSignalId(null);
    }

    onRemoveSignal(signalIdPendingRemoval);
    setSignalIdPendingRemoval(null);
  };

  const normalizedSearchQuery = deferredSearchQuery.trim().toLowerCase();

  const renderVisualizationContent = () => {
    if (!uploadedWorkspace) {
      return (
        <DisplayStateCard
          title="Kein Workspace verfügbar"
          message="Für die Visualisierung wird ein gültiger Upload-Workspace benötigt. Bitte starte erneut im Import-Schritt."
          tone="info"
        />
      );
    }

    if (selectedSignals.length === 0) {
      return (
        <DisplayStateCard
          title="Keine Signale ausgewählt"
          message="Im aktuellen Workflow wurden noch keine Signale für die Analyse markiert. Wechsle zurück in den Auswahl-Schritt und wähle mindestens ein Signal aus."
          tone="info"
        />
      );
    }

    if (visualizationStatus === "loading" || visualizationStatus === "idle") {
      return (
        <DisplayStateCard
          title="Visualisierung wird vorbereitet"
          message="Die Zeitreihen für die ausgewählten Signale werden geladen und für die erste Diagrammansicht aufbereitet."
          tone="info"
          showAnimatedLoader
        />
      );
    }

    if (visualizationStatus === "error") {
      return (
        <DisplayStateCard
          title="Visualisierung konnte nicht geladen werden"
          message={
            visualizationError ??
            "Beim Laden der Visualisierungsdaten ist ein Fehler aufgetreten."
          }
          tone="error"
          actionLabel="Erneut versuchen"
          onAction={() => {
            void requestVisualization();
          }}
        />
      );
    }

    if (!visualization || visualization.series.length === 0) {
      return (
        <DisplayStateCard
          title="Keine plottbaren Daten verfügbar"
          message="Es wurden zwar Signale ausgewählt, aber für diese Auswahl stehen aktuell noch keine plottbaren Zeitreihen bereit. Die API-Struktur ist bereits vorbereitet und kann später mit echten MF4-Daten gefüllt werden."
          tone="default"
        />
      );
    }

    const filteredSeries = visualization.series.filter((series) => {
      const matchesFilter =
        filterMode === "all"
          ? true
          : filterMode === "real"
            ? series.dataSource.isRealData
            : series.dataSource.isPreview;

      if (!matchesFilter) {
        return false;
      }

      if (normalizedSearchQuery.length === 0) {
        return true;
      }

      const searchHaystack = [
        series.signalName,
        series.messageName,
        series.messageIdHex,
        series.unit ?? "",
        series.description ?? "",
        series.resolvedDataKey ?? "",
        series.resolutionNote ?? "",
      ]
        .join(" ")
        .toLowerCase();

      return searchHaystack.includes(normalizedSearchQuery);
    });

    return (
      <>
        <div className="display-card__data-quality">
          <div className="display-card__data-quality-main">
            <span
              className={`display-card__quality-badge${
                visualization.dataSource.containsRealData &&
                visualization.dataSource.containsPreviewData
                  ? " is-mixed"
                  : visualization.dataSource.isPreview
                  ? " is-preview"
                  : visualization.dataSource.isRealData
                    ? " is-real"
                    : ""
              }`}
            >
              {getOverallDataQualityLabel(visualization)}
            </span>
            <p>
              {visualization.dataSource.containsRealData &&
              visualization.dataSource.containsPreviewData
                ? "Ein Teil der ausgewählten Signale wird bereits aus realen Messwerten gelesen. Noch nicht auflösbare Signale bleiben vorerst auf Vorschau-Zeitreihen."
                : visualization.dataSource.isPreview
                ? "Die Diagramme zeigen derzeit deterministische Vorschau-Zeitreihen. Die gleiche API kann später echte MF4-dekodierte Signalwerte liefern."
                : "Die Diagramme basieren auf direkt aus der Messdatei extrahierten Signalreihen, soweit diese im aktuellen Backend bereits lesbar sind."}
            </p>
          </div>

          <button
            type="button"
            className="display-card__details-button"
            onClick={() => {
              setIsDetailsOpen(true);
            }}
          >
            Infos anzeigen
          </button>
        </div>

        <div className="display-card__toolbar">
          <div className="display-card__search">
            <input
              type="search"
              value={searchQuery}
              placeholder="Nach Signal, Message, ID oder Kanal suchen"
              aria-label="Diagramme durchsuchen"
              onChange={(event) => {
                setSearchQuery(event.target.value);
              }}
            />
          </div>

          <div className="display-card__filter-group" role="group" aria-label="Diagrammfilter">
            <button
              type="button"
              className={`display-card__filter-button${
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
              className={`display-card__filter-button${
                filterMode === "real" ? " is-active is-real" : ""
              }`}
              onClick={() => {
                setFilterMode("real");
              }}
            >
              Reale Messdaten
            </button>
            <button
              type="button"
              className={`display-card__filter-button${
                filterMode === "preview" ? " is-active is-preview" : ""
              }`}
              onClick={() => {
                setFilterMode("preview");
              }}
            >
              Vorschau
            </button>
          </div>
        </div>

        <div className="display-card__toolbar-summary">
          <span>Gefundene Diagramme: {filteredSeries.length}</span>
          <span>Gesamt: {visualization.seriesCount}</span>
        </div>

        {filteredSeries.length === 0 ? (
          <DisplayStateCard
            title="Keine Diagramme für den aktuellen Filter"
            message="Die aktuelle Suche oder der gewählte Datenquellen-Filter liefert keine Treffer. Passe die Suche an oder wechsle den Filter."
            tone="default"
          />
        ) : (
        <div className="display-card__chart-grid">
          {filteredSeries.map((series) => (
            <SignalChartCard
              key={series.signalId}
              series={series}
              timeAxisLabel={visualization.timeAxisLabel}
              accentColor={
                chartColors[
                  visualization.series.findIndex(
                    (candidateSeries) => candidateSeries.signalId === series.signalId
                  ) % chartColors.length
                ]
              }
              onOpen={() => {
                setExpandedSignalId(series.signalId);
              }}
              onRemove={() => {
                setSignalIdPendingRemoval(series.signalId);
              }}
            />
          ))}
          </div>
        )}
      </>
    );
  };

  const expandedSeries =
    visualization?.series.find((series) => series.signalId === expandedSignalId) ?? null;
  const expandedSeriesColor =
    expandedSeries && visualization
      ? chartColors[
          visualization.series.findIndex(
            (series) => series.signalId === expandedSeries.signalId
          ) % chartColors.length
        ]
      : chartColors[0];

  return (
    <>
      <section className="display-card">
        <div className="display-card__header">
          <h1>Anzeigen</h1>
          <button
            type="button"
            className="display-card__back-button"
            onClick={onBack}
          >
            Zurück zu Auswählen
          </button>
        </div>

        <p className="display-card__intro">
          Dieser Schritt baut direkt auf der vorherigen Signalauswahl auf und
          zeigt die erste technische Visualisierung der ausgewählten CAN-Signale.
          Die aktuelle MVP-Ansicht ist bereits für spätere echte MF4-Zeitreihen
          vorbereitet.
        </p>

        <div className="display-card__context">
          <span>
            Workspace: {uploadedWorkspace?.workspaceId ?? "Nicht verfügbar"}
          </span>
          <span>Ausgewählte Signale: {selectedSignals.length}</span>
        </div>

        {renderVisualizationContent()}
      </section>

      {expandedSeries && visualization && (
        <div
          className="display-modal"
          role="presentation"
          onClick={() => {
            setExpandedSignalId(null);
          }}
        >
          <div
            className="display-modal__dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="expanded-chart-title"
            onClick={(event) => {
              event.stopPropagation();
            }}
          >
            <div className="display-modal__header">
              <div>
                <h2 id="expanded-chart-title">{expandedSeries.signalName}</h2>
                <p>
                  {expandedSeries.messageName} ({expandedSeries.messageIdHex})
                </p>
              </div>
              <button
                type="button"
                className="display-modal__close-button"
                aria-label="Diagramm schließen"
                onClick={() => {
                  setExpandedSignalId(null);
                }}
              >
                x
              </button>
            </div>

            <SignalChartCard
              series={expandedSeries}
              timeAxisLabel={visualization.timeAxisLabel}
              accentColor={expandedSeriesColor}
              isModalView
              onRemove={() => {
                setSignalIdPendingRemoval(expandedSeries.signalId);
              }}
            />
          </div>
        </div>
      )}

      {isDetailsOpen && visualization && (
        <div
          className="display-modal"
          role="presentation"
          onClick={() => {
            setIsDetailsOpen(false);
          }}
        >
          <div
            className="display-modal__dialog display-modal__dialog--info"
            role="dialog"
            aria-modal="true"
            aria-labelledby="display-details-title"
            onClick={(event) => {
              event.stopPropagation();
            }}
          >
            <div className="display-modal__header">
              <div>
                <h2 id="display-details-title">Visualisierungsdetails</h2>
                <p>Technische Informationen zur aktuellen Anzeige</p>
              </div>
              <button
                type="button"
                className="display-modal__close-button"
                aria-label="Infos schließen"
                onClick={() => {
                  setIsDetailsOpen(false);
                }}
              >
                x
              </button>
            </div>

            <div className="display-card__summary">
              <span>Workspace: {visualization.workspaceId}</span>
              <span>Messdatei: {visualization.measurement.fileName}</span>
              <span>DBC: {visualization.selectedDbc}</span>
              <span>Serien: {visualization.seriesCount}</span>
              <span>Echte Serien: {visualization.resolvedSeriesCount}</span>
              <span>Fallback-Serien: {visualization.previewSeriesCount}</span>
              <span>Datenquelle: {visualization.dataSource.label}</span>
              <span>Provider: {visualization.dataSource.provider}</span>
            </div>

            {visualization.warnings.length > 0 && (
              <div className="display-card__warnings">
                {visualization.warnings.map((warning) => (
                  <p key={warning}>{warning}</p>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {signalPendingRemoval && (
        <div
          className="display-modal"
          role="presentation"
          onClick={() => {
            setSignalIdPendingRemoval(null);
          }}
        >
          <div
            className="display-modal__dialog display-modal__dialog--confirm"
            role="dialog"
            aria-modal="true"
            aria-labelledby="remove-signal-title"
            aria-describedby="remove-signal-message"
            onClick={(event) => {
              event.stopPropagation();
            }}
          >
            <div className="display-modal__header">
              <div>
                <h2 id="remove-signal-title">Diagramm entfernen?</h2>
                <p id="remove-signal-message">
                  {signalPendingRemoval.name} wird aus der aktuellen Anzeige und aus
                  der ausgewählten Signalliste entfernt.
                </p>
              </div>
              <button
                type="button"
                className="display-modal__close-button"
                aria-label="Entfernen abbrechen"
                onClick={() => {
                  setSignalIdPendingRemoval(null);
                }}
              >
                x
              </button>
            </div>

            <div className="display-modal__confirm-actions">
              <button
                type="button"
                className="display-modal__secondary-button"
                onClick={() => {
                  setSignalIdPendingRemoval(null);
                }}
              >
                Abbrechen
              </button>
              <button
                type="button"
                className="display-modal__danger-button"
                onClick={confirmSignalRemoval}
              >
                Diagramm entfernen
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export default Display;
