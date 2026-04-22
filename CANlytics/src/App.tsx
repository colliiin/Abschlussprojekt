import Sidebar from "./components/sidebar/Sidebar";
import StepContent from "./components/workflow/StepContent";
import { useImportFlow } from "./hooks/useImportFlow";
import "./App.css";

function App() {
  const {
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
    retrySignalLoad,
    clearSubmitError,
  } = useImportFlow();

  return (
    <div className="parent">
      <div className="div1">
        <Sidebar
          currentStep={currentStep}
          isImportCompleted={isImportSubmitted}
          isSelectionCompleted={currentStep === "display"}
        />
      </div>

      <StepContent
        currentStep={currentStep}
        importStatus={importStatus}
        onImportStatusChange={setImportStatus}
        canSubmit={checklistCompleted}
        isSubmitting={isSubmitting}
        onSubmit={submitImport}
        onBack={goBackToImport}
        uploadedWorkspace={uploadedWorkspace}
        signalCatalog={signalCatalog}
        signalCatalogStatus={signalCatalogStatus}
        signalCatalogError={signalCatalogError}
        selectedSignalIds={selectedSignalIds}
        canProceedToDisplay={canProceedToDisplay}
        selectedSignals={selectedSignals}
        onToggleSignal={toggleSignalSelection}
        onRemoveSelectedSignal={removeSelectedSignal}
        onNextToDisplay={goToDisplay}
        onBackToSelect={goBackToSelect}
        onRetrySignalLoad={retrySignalLoad}
      />

      {submitError && (
        <div className="error-popup__overlay" role="presentation">
          <div
            className="error-popup"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="upload-error-title"
            aria-describedby="upload-error-message"
          >
            <h1 id="upload-error-title">Upload fehlgeschlagen</h1>
            <p id="upload-error-message" className="error-popup__message">
              {submitError}
            </p>
            <button
              type="button"
              className="error-popup__button"
              onClick={clearSubmitError}
            >
              Schließen
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
