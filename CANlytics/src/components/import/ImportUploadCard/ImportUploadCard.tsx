import type { MeasurementCardConfig, MeasurementType } from "../importConfig";
import "./ImportUploadCard.css";

type ImportUploadCardProps = {
  config: MeasurementCardConfig;
  inputId: string;
  fileName: string | null;
  isDisabled: boolean;
  onImport: (
    type: MeasurementType
  ) => (event: React.ChangeEvent<HTMLInputElement>) => void;
  onDelete: (type: MeasurementType) => void;
};

const ImportUploadCard = ({
  config,
  inputId,
  fileName,
  isDisabled,
  onImport,
  onDelete,
}: ImportUploadCardProps) => {
  const isComplete = Boolean(fileName);

  return (
    <div className={`import-upload${isDisabled ? " is-disabled" : ""}`}>
      <input
        id={inputId}
        className="import-upload__input"
        type="file"
        accept={config.accept}
        disabled={isDisabled}
        onChange={onImport(config.type)}
      />

      <label
        htmlFor={isDisabled ? undefined : inputId}
        className="import-upload__button"
      >
        {config.buttonLabel}
      </label>

      <div className="import-upload__meta">
        <div className={`import-upload__status${isComplete ? " is-complete" : ""}`}>
          <span aria-hidden="true" className="import-upload__icon">
            {isComplete ? "[x]" : "[ ]"}
          </span>
          <span className="import-upload__status-content">
            <span className="import-upload__status-text">
              {isComplete ? config.successText : config.idleText}
              {fileName ? ` (${fileName})` : ""}
            </span>

            {isComplete && (
              <button
                type="button"
                className="import-upload__delete-button"
                onClick={() => onDelete(config.type)}
              >
                {config.deleteText}
              </button>
            )}
          </span>
        </div>
      </div>
    </div>
  );
};

export default ImportUploadCard;
