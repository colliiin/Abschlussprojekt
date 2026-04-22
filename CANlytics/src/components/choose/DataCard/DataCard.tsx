import "./DataCard.css";

type DataCardProps = {
  title: string;
  subtitle?: string;
  description?: string;
  backendKey?: string;
  metadata?: string[];
  isSelected?: boolean;
  onSelect?: () => void;
};

const DataCard = ({
  title,
  subtitle,
  description,
  backendKey,
  metadata = [],
  isSelected = false,
  onSelect,
}: DataCardProps) => {
  return (
    <button
      type="button"
      className={`data-card${isSelected ? " is-selected" : ""}`}
      onClick={onSelect}
    >
      <div className="data-card__header">
        <h2>{title}</h2>
        {backendKey && <span className="data-card__key">{backendKey}</span>}
      </div>

      {subtitle && <p className="data-card__subtitle">{subtitle}</p>}

      {metadata.length > 0 && (
        <div className="data-card__metadata">
          {metadata.map((item) => (
            <span key={item} className="data-card__tag">
              {item}
            </span>
          ))}
        </div>
      )}

      {description && <p className="data-card__description">{description}</p>}

      {isSelected && (
        <span className="data-card__selection-state">
          Für die Analyse ausgewählt
        </span>
      )}
    </button>
  );
};

export default DataCard;
