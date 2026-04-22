import type { SignalVisualizationSeries } from "../../types/signalVisualization";
import "./SignalChartCard.css";

const CHART_WIDTH = 820;
const CHART_HEIGHT = 330;
const CHART_PADDING = {
  top: 30,
  right: 40,
  bottom: 64,
  left: 84,
} as const;

type SignalChartCardProps = {
  series: SignalVisualizationSeries;
  accentColor: string;
  timeAxisLabel: string;
  isModalView?: boolean;
  onOpen?: () => void;
  onRemove?: () => void;
};

const formatAxisValue = (value: number, unit: string | null) => {
  if (Math.abs(value) >= 100) {
    return `${Math.round(value)}${unit ? ` ${unit}` : ""}`;
  }

  return `${value.toFixed(1)}${unit ? ` ${unit}` : ""}`;
};

const getYAxisLabel = (unit: string | null) => (unit ? `Wert [${unit}]` : "Wert");

const getSeriesDataQualityLabel = (series: SignalVisualizationSeries) => {
  if (series.dataSource.isRealData) {
    return "Reale Messreihe";
  }

  if (series.dataSource.isPreview) {
    return "Vorschau";
  }

  return series.dataSource.label;
};

const formatTimeTick = (timestampS: number, spanS: number) => {
  if (spanS < 1) {
    return `${Math.round(timestampS * 1000)} ms`;
  }

  if (spanS < 10) {
    return `${timestampS.toFixed(2)} s`;
  }

  if (spanS < 120) {
    return `${timestampS.toFixed(1)} s`;
  }

  const totalSeconds = Math.max(0, Math.round(timestampS));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  if (hours > 0) {
    return `${hours}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  }

  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
};

const SignalChartCard = ({
  series,
  accentColor,
  timeAxisLabel,
  isModalView = false,
  onOpen,
  onRemove,
}: SignalChartCardProps) => {
  if (series.points.length === 0) {
    return null;
  }

  const chartInnerWidth =
    CHART_WIDTH - CHART_PADDING.left - CHART_PADDING.right;
  const chartInnerHeight =
    CHART_HEIGHT - CHART_PADDING.top - CHART_PADDING.bottom;
  const timestamps = series.points.map((point) => point.timestampS);
  const values = series.points.map((point) => point.value);
  const minX = Math.min(...timestamps);
  const maxX = Math.max(...timestamps);
  const rawMinY = Math.min(...values);
  const rawMaxY = Math.max(...values);
  const minY = rawMinY === rawMaxY ? rawMinY - 1 : rawMinY;
  const maxY = rawMinY === rawMaxY ? rawMaxY + 1 : rawMaxY;
  const timeSpanS = maxX - minX;

  const toChartX = (timestampS: number) => {
    if (maxX === minX) {
      return CHART_PADDING.left + chartInnerWidth / 2;
    }

    return (
      CHART_PADDING.left + ((timestampS - minX) / (maxX - minX)) * chartInnerWidth
    );
  };

  const toChartY = (value: number) =>
    CHART_PADDING.top +
    (1 - (value - minY) / (maxY - minY)) * chartInnerHeight;

  const pathData = series.points
    .map((point, index) => {
      const x = toChartX(point.timestampS).toFixed(2);
      const y = toChartY(point.value).toFixed(2);

      return `${index === 0 ? "M" : "L"} ${x} ${y}`;
    })
    .join(" ");

  const yAxisTicks = [maxY, (maxY + minY) / 2, minY];
  const xAxisTicks = [minX, (minX + maxX) / 2, maxX];
  const isInteractive = !isModalView && typeof onOpen === "function";

  return (
    <article
      className={`signal-chart-card${isModalView ? " is-modal-view" : ""}${
        isInteractive ? " is-interactive" : ""
      }`}
      role={isInteractive ? "button" : undefined}
      tabIndex={isInteractive ? 0 : undefined}
      aria-label={
        isInteractive ? `${series.signalName} Diagramm vergrößern` : undefined
      }
      onClick={isInteractive ? onOpen : undefined}
      onKeyDown={
        isInteractive
          ? (event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onOpen();
              }
            }
          : undefined
      }
    >
      <div className="signal-chart-card__header">
        <div className="signal-chart-card__header-copy">
          <h2>{series.signalName}</h2>
          <p>
            {series.messageName} ({series.messageIdHex})
          </p>
        </div>
        <div className="signal-chart-card__header-badges">
          {onRemove && (
            <button
              type="button"
              className="signal-chart-card__remove-button"
              aria-label={`${series.signalName} aus der Anzeige entfernen`}
              onClick={(event) => {
                event.stopPropagation();
                onRemove();
              }}
            >
              -
            </button>
          )}
          <div className="signal-chart-card__tag-row">
            <span
              className={`signal-chart-card__source-badge${
                series.dataSource.isRealData
                  ? " is-real"
                  : series.dataSource.isPreview
                    ? " is-preview"
                    : ""
              }`}
            >
              {getSeriesDataQualityLabel(series)}
            </span>
            {series.unit && <span className="signal-chart-card__unit">{series.unit}</span>}
          </div>
        </div>
      </div>

      <div className="signal-chart-card__meta">
        <span>Samples: {series.sampleCount}</span>
        <span>{formatAxisValue(series.minValue, series.unit)} min</span>
        <span>{formatAxisValue(series.maxValue, series.unit)} max</span>
        {series.source && <span>Quelle: {series.source}</span>}
        {series.resolvedDataKey && <span>Datenkanal: {series.resolvedDataKey}</span>}
      </div>

      <div className="signal-chart-card__chart-shell">
        <svg
          className="signal-chart-card__chart"
          viewBox={`0 0 ${CHART_WIDTH} ${CHART_HEIGHT}`}
          role="img"
          aria-label={`Zeitreihe für ${series.signalName}`}
        >
          <rect
            x={CHART_PADDING.left}
            y={CHART_PADDING.top}
            width={chartInnerWidth}
            height={chartInnerHeight}
            rx="12"
            className="signal-chart-card__plot-bg"
          />

          {yAxisTicks.map((tick) => {
            const y = toChartY(tick);

            return (
              <g key={tick}>
                <line
                  x1={CHART_PADDING.left}
                  y1={y}
                  x2={CHART_PADDING.left + chartInnerWidth}
                  y2={y}
                  className="signal-chart-card__grid-line"
                />
                <text
                  x={CHART_PADDING.left - 10}
                  y={y + 4}
                  textAnchor="end"
                  className="signal-chart-card__axis-label"
                >
                  {formatAxisValue(tick, series.unit)}
                </text>
              </g>
            );
          })}

          {xAxisTicks.map((tick) => {
            const x = toChartX(tick);

            return (
              <g key={tick}>
                <line
                  x1={x}
                  y1={CHART_PADDING.top}
                  x2={x}
                  y2={CHART_PADDING.top + chartInnerHeight}
                  className="signal-chart-card__grid-line signal-chart-card__grid-line--vertical"
                />
                <text
                  x={x}
                  y={CHART_HEIGHT - 14}
                  textAnchor="middle"
                  className="signal-chart-card__axis-label"
                >
                  {formatTimeTick(tick, timeSpanS)}
                </text>
              </g>
            );
          })}

          <path
            d={pathData}
            fill="none"
            stroke={accentColor}
            strokeWidth="3.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          <text
            x={CHART_PADDING.left}
            y={CHART_HEIGHT - 4}
            className="signal-chart-card__axis-caption"
          >
            {timeAxisLabel}
          </text>

          <text
            x="14"
            y={CHART_PADDING.top + chartInnerHeight / 2}
            transform={`rotate(-90 14 ${CHART_PADDING.top + chartInnerHeight / 2})`}
            className="signal-chart-card__axis-caption signal-chart-card__axis-caption--y"
          >
            {getYAxisLabel(series.unit)}
          </text>
        </svg>
      </div>

      <p className="signal-chart-card__description">
        {series.description ?? "Keine Beschreibung verfügbar."}
      </p>
      {series.resolutionNote && (
        <p className="signal-chart-card__resolution-note">{series.resolutionNote}</p>
      )}
    </article>
  );
};

export default SignalChartCard;
