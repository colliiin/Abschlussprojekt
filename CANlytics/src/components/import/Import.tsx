import { useId, type ChangeEvent } from "react";
import type { ImportStatus } from "../../types/importFlow";
import {
  addDbcFiles,
  clearMeasurementImport,
  removeDbcFile,
  selectDbcFile,
  updateMeasurementImport,
} from "../../utils/importStatus";
import DbcDropdown from "./DbcDropdown/DbcDropdown";
import ImportUploadCard from "./ImportUploadCard/ImportUploadCard";
import { measurementCardConfigs, type MeasurementType } from "./importConfig";
import "./Import.css";

type ImportProps = {
  importStatus: ImportStatus;
  onChange: (nextStatus: ImportStatus) => void;
  canSubmit: boolean;
  isSubmitting: boolean;
  onSubmit: () => void;
};

const Import = ({
  importStatus,
  onChange,
  canSubmit,
  isSubmitting,
  onSubmit,
}: ImportProps) => {
  const mf4InputId = useId();
  const csvInputId = useId();

  const inputIds: Record<MeasurementType, string> = {
    mf4: mf4InputId,
    csv: csvInputId,
  };

  const handleMeasurementImport =
    (type: MeasurementType) => (event: ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0];

      if (!file) {
        return;
      }

      onChange(updateMeasurementImport(importStatus, type, file));
      event.target.value = "";
    };

  const handleDbcImport = (event: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.target.files ?? []);

    if (files.length === 0) {
      return;
    }

    onChange(addDbcFiles(importStatus, files));
    event.target.value = "";
  };

  return (
    <section className="import-card">
      <div className="import-card__header">
        <h1>Importieren</h1>
        <p className="import-card__hint">
          Dateien können erst abgeschickt werden, wenn alle Punkte der
          Checkliste erfüllt sind.
        </p>
      </div>

      <div className="import-card__content">
        <div className="import-card__actions">
          {measurementCardConfigs.map((config) => {
            const fileName =
              config.type === "mf4"
                ? importStatus.mf4File?.name ?? null
                : importStatus.csvFile?.name ?? null;
            const isDisabled =
              (config.type === "mf4" && Boolean(importStatus.csvFile)) ||
              (config.type === "csv" && Boolean(importStatus.mf4File));

            return (
              <ImportUploadCard
                key={config.type}
                config={config}
                inputId={inputIds[config.type]}
                fileName={fileName}
                isDisabled={isDisabled}
                onImport={handleMeasurementImport}
                onDelete={(type) =>
                  onChange(clearMeasurementImport(importStatus, type))
                }
              />
            );
          })}
        </div>

        <DbcDropdown
          dbcFiles={importStatus.dbcFiles}
          selectedDbcName={importStatus.selectedDbcName}
          onAddFiles={handleDbcImport}
          onSelect={(dbcFile) => onChange(selectDbcFile(importStatus, dbcFile))}
          onDelete={(dbcFile) => onChange(removeDbcFile(importStatus, dbcFile))}
        />
      </div>

      <div className="import-card__footer">
        <button
          type="button"
          className="import-submit-button"
          onClick={onSubmit}
          disabled={!canSubmit || isSubmitting}
        >
          {isSubmitting ? "Dateien werden hochgeladen..." : "Dateien abschicken"}
        </button>
      </div>
    </section>
  );
};

export default Import;
