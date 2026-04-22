import type { ImportStatus } from "../types/importFlow";

export type ChecklistItem = {
  label: string;
  completed: boolean;
};

export const createChecklistItems = (
  importStatus: ImportStatus
): ChecklistItem[] => [
  {
    label: "Importieren der Rohdaten",
    completed: Boolean(importStatus.mf4File || importStatus.csvFile),
  },
  {
    label: "Importieren / Auswählen der DBC-Datei",
    completed: Boolean(importStatus.selectedDbcName),
  },
];
