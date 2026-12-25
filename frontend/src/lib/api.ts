/**
 * Typed API client.
 *
 * Tokens live in localStorage and go out as a Bearer header - JWT is stateless,
 * so there is no session round-trip on the server. A 401 triggers exactly one
 * refresh attempt, and concurrent 401s share that single refresh.
 */

import type { FormData as FormAnswers, FormDefinition } from "@/types/form-schema";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8010/api/v1";

/**
 * The form the "New patient" button opens. On paper, registration and the first
 * case paper are the same sheet, so they are the same form here - the fields
 * marked `maps_to` in this schema become the patient record.
 */
export const INTAKE_FORM_KEY = "opd_case_paper";

const ACCESS_KEY = "seva.access_token";
const REFRESH_KEY = "seva.refresh_token";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly issues?: ValidationIssue[],
    readonly body?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export interface ValidationIssue {
  field: string;
  message: string;
  row?: number | null;
  column?: string | null;
}

/** `ValidationIssue.field` for a problem with the whole form (mirrors the backend). */
export const FORM_LEVEL_ISSUE = "__form__";

/** One line for the banner above a form after a 422. */
export function describeIssues(issues: ValidationIssue[], suffix = ""): string {
  const formLevel = issues.find((issue) => issue.field === FORM_LEVEL_ISSUE);
  if (formLevel) return formLevel.message;
  return `${issues.length} field(s) need attention${suffix}.`;
}

export const tokens = {
  access: () => (typeof window === "undefined" ? null : localStorage.getItem(ACCESS_KEY)),
  refresh: () => (typeof window === "undefined" ? null : localStorage.getItem(REFRESH_KEY)),
  set(access: string, refresh: string) {
    localStorage.setItem(ACCESS_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
  },
};

let refreshInFlight: Promise<boolean> | null = null;

async function refreshAccessToken(): Promise<boolean> {
  const refresh = tokens.refresh();
  if (!refresh) return false;

  refreshInFlight ??= (async () => {
    try {
      const response = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (!response.ok) return false;
      const data = (await response.json()) as { access_token: string; refresh_token: string };
      tokens.set(data.access_token, data.refresh_token);
      return true;
    } catch {
      return false;
    } finally {
      // Release the shared promise on the next tick so late callers still see it.
      setTimeout(() => {
        refreshInFlight = null;
      }, 0);
    }
  })();

  return refreshInFlight;
}

interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  retryOn401?: boolean;
}

export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, retryOn401 = true, headers, ...rest } = options;
  const access = tokens.access();

  const response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: {
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...(access ? { Authorization: `Bearer ${access}` } : {}),
      ...headers,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.status === 401 && retryOn401 && (await refreshAccessToken())) {
    return apiFetch<T>(path, { ...options, retryOn401: false });
  }

  if (response.status === 204) return undefined as T;

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401) {
      tokens.clear();
      if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    const detail = (payload as { detail?: unknown } | null)?.detail;
    if (detail && typeof detail === "object" && "issues" in detail) {
      const structured = detail as { detail?: string; issues: ValidationIssue[] };
      throw new ApiError(
        response.status,
        structured.detail ?? "Validation failed",
        structured.issues,
        payload,
      );
    }
    throw new ApiError(
      response.status,
      typeof detail === "string" ? detail : `Request failed (${response.status})`,
      undefined,
      payload,
    );
  }

  return payload as T;
}

// --- Domain types ---------------------------------------------------------

export type UserRole = "doctor" | "staff" | "admin";
export type FormStatus = "draft" | "submitted" | "amended";
export type MediaKind = "image" | "video" | "document" | "audio";
export type MediaStatus = "pending" | "uploaded" | "ready" | "failed";

export interface Page<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface PatientSummary {
  id: string;
  mrn: string;
  full_name: string;
  sex: "male" | "female" | "other" | null;
  age_years: number | null;
  phone: string | null;
  created_at: string;
}

export interface Patient extends PatientSummary {
  date_of_birth: string | null;
  aadhaar_number: string | null;
  aadhaar_last4: string | null;
  address: string | null;
  guardian_name: string | null;
  guardian_relation: string | null;
  guardian_phone: string | null;
  blood_group: string | null;
  extra: Record<string, unknown>;
  updated_at: string;
}

export interface FormSchemaSummary {
  id: string;
  key: string;
  version: number;
  title: string;
  title_mr: string | null;
  category: string;
  description: string | null;
  is_active: boolean;
  unlocks_media: boolean;
  /** Hidden from the form picker; reached only by choosing a branch. */
  opened_by_choice: boolean;
}

export interface FormInstanceSummary {
  id: string;
  ref: string;
  patient_id: string;
  form_key: string;
  form_version: number;
  status: FormStatus;
  created_at: string;
  updated_at: string;
  created_by_id: string;
}

/** One row of the Casepaper Ledger - built server-side from a single joined query. */
export interface CasepaperRow {
  id: string;
  ref: string;
  patient_id: string;
  patient_name: string;
  patient_mrn: string;
  visit_date: string;
  doctor_name: string;
  case_type: string;
  form_key: string;
  form_title: string;
  status: FormStatus;
  created_at: string;
  updated_at: string;
}

export interface CasepaperHistoryEntry {
  id: string;
  action: string;
  entity_type: string;
  actor_name: string | null;
  actor_email: string | null;
  detail: Record<string, unknown>;
  created_at: string;
}

export interface Clinician {
  id: string;
  full_name: string;
  role: UserRole;
}

export interface CasepaperFilters {
  q?: string;
  date_from?: string;
  date_to?: string;
  case_type?: string;
  status?: FormStatus;
  doctor_id?: string;
  patient_id?: string;
  limit?: number;
  offset?: number;
}

export interface FormInstance extends FormInstanceSummary {
  form_schema_id: string;
  data: FormAnswers;
  updated_by_id: string | null;
  schema_definition: FormDefinition;
  schema_title: string;
  unlocks_media: boolean;
}

export interface MediaAsset {
  id: string;
  patient_id: string;
  form_instance_id: string | null;
  field_name: string | null;
  kind: MediaKind;
  status: MediaStatus;
  original_filename: string;
  content_type: string;
  size_bytes: number | null;
  width: number | null;
  height: number | null;
  duration_seconds: number | null;
  caption: string | null;
  created_at: string;
  uploaded_by_id: string;
  thumbnail_url: string | null;
  view_url: string | null;
}

/** Mirrors `DosageForm` in backend/app/schemas/medicine.py. */
export const DOSAGE_FORMS = [
  "Tablet",
  "Capsule",
  "Syrup",
  "Suspension",
  "Injection",
  "IV fluid",
  "Ointment",
  "Cream",
  "Gel",
  "Drops",
  "Sachet",
  "Inhaler",
  "Suppository",
  "Other",
] as const;

export type DosageForm = (typeof DOSAGE_FORMS)[number];

/** One entry of the clinic's medicine list. `label` is what a pick inserts. */
export interface Medicine {
  id: string;
  name: string;
  generic_name: string | null;
  dosage_form: DosageForm;
  strength: string | null;
  label: string;
  created_at: string;
}

export interface MedicineInput {
  name: string;
  generic_name?: string | null;
  dosage_form: DosageForm;
  strength?: string | null;
}

export interface SignedUrl {
  url: string;
  expires_in: number;
  content_type: string;
  filename: string;
}

// --- Endpoints ------------------------------------------------------------

export const api = {
  login: (email: string, password: string) =>
    apiFetch<{ access_token: string; refresh_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: { email, password },
      retryOn401: false,
    }),

  me: () => apiFetch<User>("/auth/me"),

  listPatients: (params: { q?: string; limit?: number; offset?: number } = {}) =>
    apiFetch<Page<PatientSummary>>(`/patients?${query(params)}`),

  getPatient: (id: string) => apiFetch<Patient>(`/patients/${id}`),

  createPatient: (body: Partial<Patient> & { full_name: string }) =>
    apiFetch<Patient>("/patients", { method: "POST", body }),

  /** Register a patient straight from a filled case paper, in one transaction. */
  patientIntake: (body: { form_key: string; data: FormAnswers }) =>
    apiFetch<{ patient: Patient; form_instance_id: string; form_version: number }>(
      "/patients/intake",
      { method: "POST", body },
    ),

  updatePatient: (id: string, body: Partial<Patient>) =>
    apiFetch<Patient>(`/patients/${id}`, { method: "PATCH", body }),

  listCasepapers: (params: CasepaperFilters = {}) =>
    apiFetch<Page<CasepaperRow>>(`/casepapers?${query(params)}`),

  listCaseTypes: () => apiFetch<string[]>("/casepapers/case-types"),

  casepaperHistory: (id: string) =>
    apiFetch<CasepaperHistoryEntry[]>(`/casepapers/${id}/history`),

  listClinicians: () => apiFetch<Clinician[]>("/users/clinicians"),

  listFormSchemas: () => apiFetch<FormSchemaSummary[]>("/form-schemas"),

  getFormSchema: (key: string, version?: number) =>
    apiFetch<FormSchemaSummary & { definition: FormDefinition }>(
      `/form-schemas/${key}${version ? `?version=${version}` : ""}`,
    ),

  listFormInstances: (params: { patient_id?: string; form_key?: string; limit?: number } = {}) =>
    apiFetch<Page<FormInstanceSummary>>(`/form-instances?${query(params)}`),

  getFormInstance: (id: string) => apiFetch<FormInstance>(`/form-instances/${id}`),

  createFormInstance: (body: {
    patient_id: string;
    form_key: string;
    data?: FormAnswers;
    status?: FormStatus;
  }) => apiFetch<FormInstance>("/form-instances", { method: "POST", body }),

  updateFormInstance: (id: string, body: { data?: FormAnswers; status?: FormStatus }) =>
    apiFetch<FormInstance>(`/form-instances/${id}`, { method: "PATCH", body }),

  formInstancePdfUrl: (id: string, lang: "en" | "mr" | "hi" = "en") =>
    `${API_BASE}/form-instances/${id}/pdf?lang=${lang}`,

  listMedia: (params: { patient_id?: string; form_instance_id?: string; limit?: number } = {}) =>
    apiFetch<Page<MediaAsset>>(`/media?${query(params)}`),

  listMedicines: (params: { q?: string; limit?: number; offset?: number } = {}) =>
    apiFetch<Page<Medicine>>(`/medicines?${query(params)}`),

  addMedicine: (body: MedicineInput) =>
    apiFetch<Medicine>("/medicines", { method: "POST", body }),

  updateMedicine: (id: string, body: Partial<MedicineInput>) =>
    apiFetch<Medicine>(`/medicines/${id}`, { method: "PATCH", body }),

  removeMedicine: (id: string) => apiFetch<void>(`/medicines/${id}`, { method: "DELETE" }),

  mediaViewUrl: (id: string) => apiFetch<SignedUrl>(`/media/${id}/view`),
  mediaDownloadUrl: (id: string) => apiFetch<SignedUrl>(`/media/${id}/download`),
};

function query(params: object): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  return search.toString();
}
