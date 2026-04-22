import { appConfig } from "../config/appConfig";
import type { SignalCatalog } from "../types/signalCatalog";
import { readErrorMessage } from "./responseErrors";

type SignalCatalogResponseDto = {
  workspace_id: string;
  selected_dbc: string;
  parser_mode: string;
  measurement: {
    file_name: string;
    file_type: string;
  };
  signal_count: number;
  signals: Array<{
    id: string;
    name: string;
    message_name: string;
    message_id: number;
    message_id_hex: string;
    source: string | null;
    channel: string | null;
    unit: string | null;
    description: string | null;
  }>;
  warnings: string[];
};

const mapSignalCatalogResponse = (
  response: SignalCatalogResponseDto
): SignalCatalog => ({
  workspaceId: response.workspace_id,
  selectedDbc: response.selected_dbc,
  parserMode: response.parser_mode,
  measurement: {
    fileName: response.measurement.file_name,
    fileType: response.measurement.file_type,
  },
  signalCount: response.signal_count,
  signals: response.signals.map((signal) => ({
    id: signal.id,
    name: signal.name,
    messageName: signal.message_name,
    messageId: signal.message_id,
    messageIdHex: signal.message_id_hex,
    source: signal.source,
    channel: signal.channel,
    unit: signal.unit,
    description: signal.description,
  })),
  warnings: response.warnings,
});

export const loadWorkspaceSignals = async (
  workspaceId: string,
  selectedDbc: string
): Promise<SignalCatalog> => {
  const query = new URLSearchParams({
    selected_dbc: selectedDbc,
  });

  const response = await fetch(
    `${appConfig.backendUrl}/workspaces/${workspaceId}/signals?${query.toString()}`,
    {
      method: "GET",
    }
  );

  if (!response.ok) {
    throw new Error(
      await readErrorMessage(
        response,
        "Die verfügbaren Signale konnten nicht geladen werden."
      )
    );
  }

  const responseData = (await response.json()) as SignalCatalogResponseDto;
  return mapSignalCatalogResponse(responseData);
};
