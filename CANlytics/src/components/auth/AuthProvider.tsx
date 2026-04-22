import type { PropsWithChildren } from "react";
import { ReactKeycloakProvider } from "@react-keycloak/web";
import { appConfig } from "../../config/appConfig";
import keycloak from "../../keycloak";

const initOptions = {
  onLoad: "login-required",
  checkLoginIframe: false,
  redirectUri: appConfig.keycloak.redirectUri,
} as const;

const AuthProvider = ({ children }: PropsWithChildren) => (
  <ReactKeycloakProvider authClient={keycloak} initOptions={initOptions}>
    {children}
  </ReactKeycloakProvider>
);

export default AuthProvider;
