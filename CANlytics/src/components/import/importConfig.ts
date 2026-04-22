export type MeasurementType = "mf4" | "csv";

export type MeasurementCardConfig = {
  type: MeasurementType;
  buttonLabel: string;
  accept: string;
  idleText: string;
  successText: string;
  deleteText: string;
};

export const measurementCardConfigs: MeasurementCardConfig[] = [
  {
    type: "mf4",
    buttonLabel: "Importieren MF4",
    accept: ".mf4",
    idleText: "Keine MF4-Datei ausgewählt",
    successText: "MF4-Datei importiert",
    deleteText: "MF4-Datei löschen",
  },
  {
    type: "csv",
    buttonLabel: "Importieren CSV",
    accept: ".csv",
    idleText: "Keine CSV-Datei ausgewählt",
    successText: "CSV-Datei importiert",
    deleteText: "CSV-Datei löschen",
  },
];
