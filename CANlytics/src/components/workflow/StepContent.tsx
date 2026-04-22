import Checklist from "../checklist/Checklist";
import Choose from "../choose/Choose";
import Display from "../display/Display";
import Import from "../import/Import";
import type { ImportFlowStep, ImportStatus } from "../../types/importFlow";
import type {
  SignalCatalog,
  SignalCatalogStatus,
  SignalDefinition,
} from "../../types/signalCatalog";
import type { UploadedWorkspace } from "../../types/upload";

type StepContentProps = {
  currentStep: ImportFlowStep;
  importStatus: ImportStatus;
  onImportStatusChange: (nextStatus: ImportStatus) => void;
  canSubmit: boolean;
  isSubmitting: boolean;
  onSubmit: () => void;
  onBack: () => void;
  uploadedWorkspace: UploadedWorkspace | null;
  signalCatalog: SignalCatalog | null;
  signalCatalogStatus: SignalCatalogStatus;
  signalCatalogError: string | null;
  selectedSignalIds: string[];
  canProceedToDisplay: boolean;
  selectedSignals: SignalDefinition[];
  onToggleSignal: (signalId: string) => void;
  onRemoveSelectedSignal: (signalId: string) => void;
  onNextToDisplay: () => void;
  onBackToSelect: () => void;
  onRetrySignalLoad: () => void;
};

const StepContent = ({
  currentStep,
  importStatus,
  onImportStatusChange,
  canSubmit,
  isSubmitting,
  onSubmit,
  onBack,
  uploadedWorkspace,
  signalCatalog,
  signalCatalogStatus,
  signalCatalogError,
  selectedSignalIds,
  canProceedToDisplay,
  selectedSignals,
  onToggleSignal,
  onRemoveSelectedSignal,
  onNextToDisplay,
  onBackToSelect,
  onRetrySignalLoad,
}: StepContentProps) => {
  switch (currentStep) {
    case "import":
      return (
        <>
          <div className="div2">
            <Checklist importStatus={importStatus} />
          </div>

          <div className="div3">
            <Import
              importStatus={importStatus}
              onChange={onImportStatusChange}
              canSubmit={canSubmit}
              isSubmitting={isSubmitting}
              onSubmit={onSubmit}
            />
          </div>
        </>
      );
    case "select":
      return (
        <div className="div3 div3--full">
          <Choose
            onBack={onBack}
            onNext={onNextToDisplay}
            uploadedWorkspace={uploadedWorkspace}
            signalCatalog={signalCatalog}
            signalCatalogStatus={signalCatalogStatus}
            signalCatalogError={signalCatalogError}
            selectedSignalIds={selectedSignalIds}
            canProceed={canProceedToDisplay}
            onToggleSignal={onToggleSignal}
            onRetrySignalLoad={onRetrySignalLoad}
          />
        </div>
      );
    case "display":
      return (
        <div className="div3 div3--full">
          <Display
            onBack={onBackToSelect}
            selectedSignals={selectedSignals}
            uploadedWorkspace={uploadedWorkspace}
            onRemoveSignal={onRemoveSelectedSignal}
          />
        </div>
      );
  }
};

export default StepContent;
