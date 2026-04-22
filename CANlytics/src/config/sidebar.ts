import type { ImportFlowStep } from "../types/importFlow";

export type SidebarItem = {
  label: string;
  completed: boolean;
  isCurrent: boolean;
};

export const createSidebarItems = (
  currentStep: ImportFlowStep,
  isImportCompleted: boolean,
  isSelectionCompleted: boolean
): SidebarItem[] => [
  {
    label: "Importieren",
    completed: isImportCompleted,
    isCurrent: currentStep === "import",
  },
  {
    label: "Auswählen",
    completed: isSelectionCompleted,
    isCurrent: currentStep === "select",
  },
  {
    label: "Anzeigen",
    completed: false,
    isCurrent: currentStep === "display",
  },
];
