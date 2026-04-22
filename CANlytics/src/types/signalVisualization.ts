import type { MeasurementSource } from "./signalCatalog";

export type VisualizationDataSource = {
  kind: string;
  label: string;
  provider: string;
  isPreview: boolean;
  isRealData: boolean;
  containsPreviewData: boolean;
  containsRealData: boolean;
};

export type SignalSample = {
  timestampS: number;
  value: number;
};

export type SignalVisualizationSeries = {
  signalId: string;
  signalName: string;
  messageName: string;
  messageIdHex: string;
  unit: string | null;
  source: string | null;
  channel: string | null;
  description: string | null;
  sampleCount: number;
  minValue: number;
  maxValue: number;
  dataSource: VisualizationDataSource;
  resolvedDataKey: string | null;
  resolutionNote: string | null;
  points: SignalSample[];
};

export type SignalVisualization = {
  workspaceId: string;
  selectedDbc: string;
  measurement: MeasurementSource;
  sampleSource: string;
  dataSource: VisualizationDataSource;
  timeAxisLabel: string;
  seriesCount: number;
  resolvedSeriesCount: number;
  previewSeriesCount: number;
  series: SignalVisualizationSeries[];
  warnings: string[];
};

export type SignalVisualizationStatus =
  | "idle"
  | "loading"
  | "ready"
  | "empty"
  | "error";
