import { useKeycloak } from "@react-keycloak/web";
import { appConfig } from "../../config/appConfig";
import { createSidebarItems } from "../../config/sidebar";
import type { ImportFlowStep } from "../../types/importFlow";
import "./Sidebar.css";

type SidebarProps = {
  currentStep: ImportFlowStep;
  isImportCompleted: boolean;
  isSelectionCompleted: boolean;
};

const Sidebar = ({
  currentStep,
  isImportCompleted,
  isSelectionCompleted,
}: SidebarProps) => {
  const { keycloak } = useKeycloak();
  const items = createSidebarItems(
    currentStep,
    isImportCompleted,
    isSelectionCompleted
  );

  const handleLogout = () => {
    void keycloak.logout({
      redirectUri: appConfig.keycloak.redirectUri,
    });
  };

  return (
    <div className="parent-sidebar">
      <div className="sidebar">
        <h1>EDAG CAN-Bus Analyse</h1>

        <div className="sidebar-status-list">
          {items.map((item) => (
            <label
              key={item.label}
              className={`checkbox-item${item.completed ? " is-completed" : ""}${
                item.isCurrent ? " is-current" : ""
              }`}
            >
              <input type="checkbox" checked={item.completed} readOnly />

              <span className="checkbox-item__label">{item.label}</span>

              <span className="checkbox-item__indicator" aria-hidden="true">
                {item.completed ? "Erledigt" : item.isCurrent ? "Aktiv" : "Offen"}
              </span>
            </label>
          ))}
        </div>

        <div className="sidebar-footer">
          <button
            type="button"
            className="sidebar-logout-button"
            onClick={handleLogout}
          >
            Logout
          </button>
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
