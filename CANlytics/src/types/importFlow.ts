export type ImportStatus = {
  mf4File: File | null;
  csvFile: File | null;
  dbcFiles: File[];
  selectedDbcName: string | null;
};

export type ImportFlowStep = "import" | "select" | "display";
