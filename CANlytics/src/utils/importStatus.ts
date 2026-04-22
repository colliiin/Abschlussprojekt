import type { ImportStatus } from "../types/importFlow";

export const createInitialImportStatus = (): ImportStatus => ({
  mf4File: null,
  csvFile: null,
  dbcFiles: [],
  selectedDbcName: null,
});

export const isChecklistComplete = (importStatus: ImportStatus): boolean =>
  Boolean(
    (importStatus.mf4File || importStatus.csvFile) && importStatus.selectedDbcName
  );

export const updateMeasurementImport = (
  importStatus: ImportStatus,
  type: "mf4" | "csv",
  file: File
): ImportStatus => ({
  ...importStatus,
  mf4File: type === "mf4" ? file : importStatus.mf4File,
  csvFile: type === "csv" ? file : importStatus.csvFile,
});

export const clearMeasurementImport = (
  importStatus: ImportStatus,
  type: "mf4" | "csv"
): ImportStatus => ({
  ...importStatus,
  mf4File: type === "mf4" ? null : importStatus.mf4File,
  csvFile: type === "csv" ? null : importStatus.csvFile,
});

export const addDbcFiles = (
  importStatus: ImportStatus,
  files: File[]
): ImportStatus => {
  const nextDbcFiles = [
    ...importStatus.dbcFiles,
    ...files.filter(
      (file) =>
        !importStatus.dbcFiles.some(
          (existingFile) => existingFile.name === file.name
        )
    ),
  ];

  return {
    ...importStatus,
    dbcFiles: nextDbcFiles,
    selectedDbcName: importStatus.selectedDbcName ?? nextDbcFiles[0]?.name ?? null,
  };
};

export const selectDbcFile = (
  importStatus: ImportStatus,
  selectedDbcName: string
): ImportStatus => ({
  ...importStatus,
  selectedDbcName,
});

export const removeDbcFile = (
  importStatus: ImportStatus,
  dbcFileName: string
): ImportStatus => {
  const nextDbcFiles = importStatus.dbcFiles.filter(
    (file) => file.name !== dbcFileName
  );

  return {
    ...importStatus,
    dbcFiles: nextDbcFiles,
    selectedDbcName:
      importStatus.selectedDbcName === dbcFileName
        ? nextDbcFiles[0]?.name ?? null
        : importStatus.selectedDbcName,
  };
};
