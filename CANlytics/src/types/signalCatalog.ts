export type MeasurementSource = {
  fileName: string;
  fileType: string;
};

export type SignalDefinition = {
  id: string;
  name: string;
  messageName: string;
  messageId: number;
  messageIdHex: string;
  source: string | null;
  channel: string | null;
  unit: string | null;
  description: string | null;
};

export type SignalCatalog = {
  workspaceId: string;
  selectedDbc: string;
  parserMode: string;
  measurement: MeasurementSource;
  signalCount: number;
  signals: SignalDefinition[];
  warnings: string[];
};

export type SignalCatalogStatus =
  | "idle"
  | "loading"
  | "ready"
  | "empty"
  | "error";
