export type UploadedWorkspace = {
  message: string;
  selectedDbc: string;
  measurementFile: string | null;
  dbcFiles: string[];
  dbcFileCount: number;
  isValidSelection: boolean;
  workspaceId: string;
};
