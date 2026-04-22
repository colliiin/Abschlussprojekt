import type { ImportStatus } from "../types/importFlow";
import type { UploadedWorkspace } from "../types/upload";
import { appConfig } from "../config/appConfig";
import { readErrorMessage } from "./responseErrors";

const IMPORT_UPLOAD_URL = `${appConfig.backendUrl}/upload`;

type UploadResponseDto = {
  message: string;
  selected_dbc: string;
  measurement_file: string | null;
  dbc_files: string[];
  dbc_file_count: number;
  is_valid_selection: boolean;
  workspace_id: string;
};

const mapUploadResponse = (response: UploadResponseDto): UploadedWorkspace => ({
  message: response.message,
  selectedDbc: response.selected_dbc,
  measurementFile: response.measurement_file,
  dbcFiles: response.dbc_files,
  dbcFileCount: response.dbc_file_count,
  isValidSelection: response.is_valid_selection,
  workspaceId: response.workspace_id,
});

export const uploadImportFiles = async (
  importStatus: ImportStatus
): Promise<UploadedWorkspace> => {
  const formData = new FormData();

  if (importStatus.mf4File) {
    formData.append("measurement_file", importStatus.mf4File);
  }

  if (importStatus.csvFile) {
    formData.append("measurement_file", importStatus.csvFile);
  }

  importStatus.dbcFiles.forEach((file) => {
    formData.append("dbc_files", file);
  });

  if (importStatus.selectedDbcName) {
    formData.append("selected_dbc", importStatus.selectedDbcName);
  }

  const response = await fetch(IMPORT_UPLOAD_URL, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(
      await readErrorMessage(
        response,
        "Die Dateien konnten nicht hochgeladen werden."
      )
    );
  }

  const responseData = (await response.json()) as UploadResponseDto;
  return mapUploadResponse(responseData);
};
