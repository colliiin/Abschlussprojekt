export const readErrorMessage = async (
  response: Response,
  fallbackMessage: string
) => {
  try {
    const errorData = (await response.json()) as { detail?: string };

    if (typeof errorData.detail === "string" && errorData.detail.trim().length > 0) {
      return errorData.detail;
    }
  } catch (error) {
    if (import.meta.env.DEV) {
      console.warn("Fehlerantwort konnte nicht geparst werden.", error);
    }
  }

  return fallbackMessage;
};
