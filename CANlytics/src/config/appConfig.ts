const defaultFrontendUrl = window.location.origin;

export const appConfig = {
  backendUrl: import.meta.env.VITE_BACKEND_URL ?? "http://localhost:8000",
  keycloak: {
    url: import.meta.env.VITE_KEYCLOAK_URL ?? "http://localhost:8080",
    realm: import.meta.env.VITE_KEYCLOAK_REALM ?? "CANlytics",
    clientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID ?? "myclient",
    redirectUri: import.meta.env.VITE_KEYCLOAK_REDIRECT_URI ?? defaultFrontendUrl,
  },
} as const;
