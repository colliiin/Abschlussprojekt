import { useEffect, useRef, useState, type ChangeEvent } from "react";
import "./DbcDropdown.css";

type DbcDropdownProps = {
  dbcFiles: File[];
  selectedDbcName: string | null;
  onAddFiles: (event: ChangeEvent<HTMLInputElement>) => void;
  onSelect: (dbcFile: string) => void;
  onDelete: (dbcFile: string) => void;
};

const DbcDropdown = ({
  dbcFiles,
  selectedDbcName,
  onAddFiles,
  onSelect,
  onDelete,
}: DbcDropdownProps) => {
  const [isOpen, setIsOpen] = useState(false);
  const dbcInputRef = useRef<HTMLInputElement | null>(null);
  const dbcContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!isOpen) {
      return;
    }

    const handlePointerDown = (event: MouseEvent) => {
      if (!dbcContainerRef.current?.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handlePointerDown);

    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
    };
  }, [isOpen]);

  return (
    <div className="import-dbc" ref={dbcContainerRef}>
      <button
        type="button"
        className={`import-dbc__trigger${isOpen ? " is-open" : ""}`}
        onClick={() => setIsOpen((open) => !open)}
      >
        <span className="import-dbc__trigger-label">
          {selectedDbcName ?? "DBC - Datei"}
        </span>
        <span className="import-dbc__chevron" aria-hidden="true">
          <span className="import-dbc__chevron-line" />
        </span>
      </button>

      {isOpen && (
        <div className="import-dbc__menu">
          {dbcFiles.length > 0 ? (
            dbcFiles.map((dbcFile) => (
              <div
                key={dbcFile.name}
                className={`import-dbc__option-row${
                  selectedDbcName === dbcFile.name ? " is-selected" : ""
                }`}
              >
                <button
                  type="button"
                  className={`import-dbc__option${
                    selectedDbcName === dbcFile.name ? " is-selected" : ""
                  }`}
                  onClick={() => onSelect(dbcFile.name)}
                >
                  <span aria-hidden="true">
                    {selectedDbcName === dbcFile.name ? "[x]" : ""}
                  </span>
                  <span className="import-dbc__option-label">{dbcFile.name}</span>
                </button>

                <button
                  type="button"
                  className="import-dbc__delete-button"
                  onClick={() => onDelete(dbcFile.name)}
                >
                  Löschen
                </button>
              </div>
            ))
          ) : (
            <p className="import-dbc__empty">Noch keine DBC-Datei hinzugefügt</p>
          )}

          <button
            type="button"
            className="import-dbc__add"
            onClick={() => dbcInputRef.current?.click()}
          >
            + Neue Datei hinzufügen
          </button>
        </div>
      )}

      <input
        ref={dbcInputRef}
        className="import-upload__input"
        type="file"
        accept=".dbc"
        multiple
        onChange={onAddFiles}
      />
    </div>
  );
};

export default DbcDropdown;
