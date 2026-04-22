import { appConfig } from "../config/appConfig";
import type { SignalVisualization } from "../types/signalVisualization";
import { readErrorMessage } from "./responseErrors";

type SignalVisualizationResponseDto = {
  workspace_id: string;
  selected_dbc: string;
  measurement: {
    file_name: string;
    file_type: string;
  };
  sample_source: string;
  data_source?: {
    kind: string;
    label: string;
    provider: string;
    is_preview: boolean;
    is_real_data: boolean;
    contains_preview_data?: boolean;
    contains_real_data?: boolean;
  };
  time_axis_label: string;
  series_count: number;
  resolved_series_count?: number;
  preview_series_count?: number;
  series: Array<{
    signal_id: string;
    signal_name: string;
    message_name: string;
    message_id_hex: string;
    unit: string | null;
    source: string | null;
    channel: string | null;
    description: string | null;
    sample_count: number;
    min_value: number;
    max_value: number;
    data_source?: {
      kind: string;
      label: string;
      provider: string;
      is_preview: boolean;
      is_real_data: boolean;
      contains_preview_data?: boolean;
      contains_real_data?: boolean;
    };
    resolved_data_key?: string | null;
    resolution_note?: string | null;
    points: Array<{
      timestamp_s: number;
      value: number;
    }>;
  }>;
  warnings: string[];
};

const mapSignalVisualizationResponse = (
  response: SignalVisualizationResponseDto
): SignalVisualization => {
  const resolvedDataSource = response.data_source ?? {
    kind: response.sample_source,
    label:
      response.sample_source === "fallback_preview"
        ? "Vorschau aus Fallback-Daten"
        : response.sample_source,
    provider: "legacy_visualization_response",
    is_preview: response.sample_source === "fallback_preview",
    is_real_data: response.sample_source === "real_measurement_data",
    contains_preview_data: response.sample_source !== "real_measurement_data",
    contains_real_data: response.sample_source !== "fallback_preview",
  };

  return {
    workspaceId: response.workspace_id,
    selectedDbc: response.selected_dbc,
    measurement: {
      fileName: response.measurement.file_name,
      fileType: response.measurement.file_type,
    },
    sampleSource: response.sample_source,
    dataSource: {
      kind: resolvedDataSource.kind,
      label: resolvedDataSource.label,
      provider: resolvedDataSource.provider,
      isPreview: resolvedDataSource.is_preview,
      isRealData: resolvedDataSource.is_real_data,
      containsPreviewData:
        resolvedDataSource.contains_preview_data ??
        resolvedDataSource.is_preview,
      containsRealData:
        resolvedDataSource.contains_real_data ??
        resolvedDataSource.is_real_data,
    },
    timeAxisLabel: response.time_axis_label,
    seriesCount: response.series_count,
    resolvedSeriesCount:
      response.resolved_series_count ??
      response.series.filter((series) => series.data_source?.is_real_data).length,
    previewSeriesCount:
      response.preview_series_count ??
      response.series.filter((series) => series.data_source?.is_preview).length,
    series: response.series.map((series) => {
      const seriesDataSource = series.data_source ?? resolvedDataSource;

      return {
        signalId: series.signal_id,
        signalName: series.signal_name,
        messageName: series.message_name,
        messageIdHex: series.message_id_hex,
        unit: series.unit,
        source: series.source,
        channel: series.channel,
        description: series.description,
        sampleCount: series.sample_count,
        minValue: series.min_value,
        maxValue: series.max_value,
        dataSource: {
          kind: seriesDataSource.kind,
          label: seriesDataSource.label,
          provider: seriesDataSource.provider,
          isPreview: seriesDataSource.is_preview,
          isRealData: seriesDataSource.is_real_data,
          containsPreviewData:
            seriesDataSource.contains_preview_data ??
            seriesDataSource.is_preview,
          containsRealData:
            seriesDataSource.contains_real_data ??
            seriesDataSource.is_real_data,
        },
        resolvedDataKey: series.resolved_data_key ?? null,
        resolutionNote: series.resolution_note ?? null,
        points: series.points.map((point) => ({
          timestampS: point.timestamp_s,
          value: point.value,
        })),
      };
    }),
    warnings: response.warnings,
  };
};

export const loadSignalVisualization = async (
  workspaceId: string,
  selectedDbc: string,
  signalIds: string[]
): Promise<SignalVisualization> => {
  const visualizationUrl = `${appConfig.backendUrl}/workspaces/${workspaceId}/visualization/signals`;
  const response = await fetch(
    visualizationUrl,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        selected_dbc: selectedDbc,
        signal_ids: signalIds,
      }),
    }
  );

  if (!response.ok) {
    if (response.status === 404) {
      throw new Error(
        "Der Visualisierungs-Endpoint wurde im laufenden Backend nicht gefunden. Sehr wahrscheinlich läuft noch ein alter Backend-Stand ohne '/visualization/signals'. Bitte das Backend neu starten."
      );
    }

    throw new Error(
      await readErrorMessage(
        response,
        "Die Visualisierungsdaten konnten nicht geladen werden."
      )
    );
  }

  const responseData =
    (await response.json()) as SignalVisualizationResponseDto;
  return mapSignalVisualizationResponse(responseData);
};
