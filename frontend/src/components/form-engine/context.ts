"use client";

/**
 * Lives in its own module so field components can read it without importing the
 * renderer that renders them (renderer -> field-renderer -> media-field -> ...).
 */

import * as React from "react";

import type { FormDefinition } from "@/types/form-schema";

export interface FormEngineContextValue {
  /** Uploads from a media field attach to this patient. */
  patientId: string;
  /** Undefined until the form has been saved once. */
  formInstanceId?: string;
  readOnly: boolean;
  definition?: FormDefinition;
  /**
   * Save the current answers as a draft, staying on the page. Rejects if the
   * save failed. Media fields call it so the server sees the signature before
   * an upload, and the attached-file list survives a reload.
   */
  saveDraft?: () => Promise<void>;
}

export const FormEngineContext = React.createContext<FormEngineContextValue>({
  patientId: "",
  readOnly: false,
});

export function useFormEngineContext(): FormEngineContextValue {
  return React.useContext(FormEngineContext);
}
