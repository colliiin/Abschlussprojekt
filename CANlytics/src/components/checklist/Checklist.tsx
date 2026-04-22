import { createChecklistItems } from "../../config/checklist";
import type { ImportStatus } from "../../types/importFlow";
import "./Checklist.css";

type ChecklistProps = {
  importStatus: ImportStatus;
};

const Checklist = ({ importStatus }: ChecklistProps) => {
  const items = createChecklistItems(importStatus);

  return (
    <div className="parent-checklist">
      <div className="checklist">
        <h1>Checkliste</h1>

        <div className="checklist-status-list">
          {items.map((item) => (
            <label
              key={item.label}
              className={`checklist-item${item.completed ? " is-completed" : ""}`}
            >
              <input type="checkbox" checked={item.completed} readOnly />

              <span className="checklist-item__label">{item.label}</span>

              <span className="checklist-item__indicator" aria-hidden="true">
                {item.completed ? "Erledigt" : "Offen"}
              </span>
            </label>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Checklist;
