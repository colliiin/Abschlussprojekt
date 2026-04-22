import { useCallback, useEffect, useState } from "react";
import { uploadImportFiles } from "../api/importUpload";
import { loadWorkspaceSignals } from "../api/signalCatalog";
import type { ImportFlowStep } from "../types/importFlow";
import type {
  SignalCatalog,
  SignalCatalogStatus,
} from "../types/signalCatalog";
import type { UploadedWorkspace } from "../types/upload";
import {
  createInitialImportStatus,
  isChecklistComplete,
} from "../utils/importStatus";

export const useImportFlow = () => {
  const [importStatus, setImportStatus] = useState(createInitialImportStatus);
  const [currentStep, setCurrentStep] = useState<ImportFlowStep>("import");
  const [isImportSubmitted, setIsImportSubmitted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [uploadedWorkspace, setUploadedWorkspace] =
    useState<UploadedWorkspace | null>(null);
  const [signalCatalog, setSignalCatalog] = useState<SignalCatalog | null>(null);
  const [signalCatalogStatus, setSignalCatalogStatus] =
    useState<SignalCatalogStatus>("idle");
  const [signalCatalogError, setSignalCatalogError] = useState<string | null>(null);
  const [loadedSignalCatalogKey, setLoadedSignalCatalogKey] = useState<string | null>(
    null
  );
  const [selectedSignalIds, setSelectedSignalIds] = useState<string[]>([]);

  const checklistCompleted = isChecklistComplete(importStatus);
  const signalCatalogKey = uploadedWorkspace
    ? `${uploadedWorkspace.workspaceId}:${uploadedWorkspace.selectedDbc}`
    : null;
  const selectedSignals =
    signalCatalog?.signals.filter((signal) => selectedSignalIds.includes(signal.id)) ??
    [];
  const canProceedToDisplay = selectedSignals.length > 0;

  const loadSignalsForWorkspace = useCallback(async () => {
    if (!uploadedWorkspace) {
      setSignalCatalog(null);
      setSignalCatalogStatus("error");
      setSignalCatalogError(
        "Es ist kein gültiger Upload-Workspace vorhanden. Bitte Dateien erneut importieren."
      );
      return;
    }

    const nextCatalogKey = `${uploadedWorkspace.workspaceId}:${uploadedWorkspace.selectedDbc}`;

    setSignalCatalogStatus("loading");
    setSignalCatalogError(null);

    try {
      const nextSignalCatalog = await loadWorkspaceSignals(
        uploadedWorkspace.workspaceId,
        uploadedWorkspace.selectedDbc
      );

      setSignalCatalog(nextSignalCatalog);
      setSelectedSignalIds((currentIds) =>
        currentIds.filter((id) =>
          nextSignalCatalog.signals.some((signal) => signal.id === id)
        )
      );
      setSignalCatalogStatus(
        nextSignalCatalog.signals.length > 0 ? "ready" : "empty"
      );
      setLoadedSignalCatalogKey(nextCatalogKey);
    } catch (error) {
      setSignalCatalog(null);
      setSignalCatalogStatus("error");
      setSignalCatalogError(
        error instanceof Error
          ? error.message
          : "Die verfügbaren Signale konnten nicht geladen werden."
      );
      setLoadedSignalCatalogKey(nextCatalogKey);
    }
  }, [uploadedWorkspace]);

  useEffect(() => {
    if (currentStep !== "select" || !signalCatalogKey) {
      return;
    }

    if (loadedSignalCatalogKey === signalCatalogKey) {
      return;
    }

    void loadSignalsForWorkspace();
  }, [
    currentStep,
    loadedSignalCatalogKey,
    loadSignalsForWorkspace,
    signalCatalogKey,
  ]);

  const submitImport = async () => {
    if (!checklistCompleted || isSubmitting) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const nextUploadedWorkspace = await uploadImportFiles(importStatus);

      setUploadedWorkspace(nextUploadedWorkspace);
      setSignalCatalog(null);
      setSignalCatalogStatus("idle");
      setSignalCatalogError(null);
      setLoadedSignalCatalogKey(null);
      setSelectedSignalIds([]);
      setIsImportSubmitted(true);
      setCurrentStep("select");
    } catch (error) {
      setSubmitError(
        error instanceof Error ? error.message : "Upload fehlgeschlagen."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const goBackToImport = () => {
    setIsImportSubmitted(false);
    setUploadedWorkspace(null);
    setSignalCatalog(null);
    setSignalCatalogStatus("idle");
    setSignalCatalogError(null);
    setLoadedSignalCatalogKey(null);
    setSelectedSignalIds([]);
    setCurrentStep("import");
  };

  const toggleSignalSelection = (signalId: string) => {
    setSelectedSignalIds((currentIds) =>
      currentIds.includes(signalId)
        ? currentIds.filter((id) => id !== signalId)
        : [...currentIds, signalId]
    );
  };

  const removeSelectedSignal = (signalId: string) => {
    setSelectedSignalIds((currentIds) => currentIds.filter((id) => id !== signalId));
  };

  const goToDisplay = () => {
    if (selectedSignals.length === 0) {
      return;
    }

    setCurrentStep("display");
  };

  const goBackToSelect = () => {
    setCurrentStep("select");
  };

  return {
    importStatus,
    setImportStatus,
    currentStep,
    isImportSubmitted,
    checklistCompleted,
    isSubmitting,
    submitError,
    uploadedWorkspace,
    signalCatalog,
    signalCatalogStatus,
    signalCatalogError,
    selectedSignalIds,
    selectedSignals,
    canProceedToDisplay,
    submitImport,
    goBackToImport,
    toggleSignalSelection,
    removeSelectedSignal,
    goToDisplay,
    goBackToSelect,
    retrySignalLoad: loadSignalsForWorkspace,
    clearSubmitError: () => setSubmitError(null),
  };
};
