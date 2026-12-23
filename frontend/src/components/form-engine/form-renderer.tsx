"use client";

/**
 * THE generic form renderer.
 *
 * One component renders every form in the system by walking a JSON definition.
 * Adding one of the doctor's paper forms means inserting a `form_schemas` row -
 * nothing in this directory changes.
 *
 * A definition whose sections span more than one `page` renders as a wizard,
 * one printed sheet at a time, because that is how the paper pad works: fill
 * the front sheet today, the continuation sheet when the patient returns.
 *
 * Performance notes for the long obstetric/nursing forms:
 *  - inputs are uncontrolled (`register`), so typing re-renders nothing
 *  - `visibleWhen` subscribes with `useWatch` to one field, not the whole form
 *  - validation runs on blur, not on every keystroke
 */

import * as React from "react";
import { ArrowLeft, ArrowRight, Check, Clock } from "lucide-react";
import { FormProvider, useForm, useWatch, type UseFormReturn } from "react-hook-form";

import { FormEngineContext } from "@/components/form-engine/context";
import { FieldRenderer } from "@/components/form-engine/field-renderer";
import { LanguageSwitcher, useFormLanguage } from "@/components/form-engine/language";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FORM_LEVEL_ISSUE, type ValidationIssue } from "@/lib/api";
import { cn } from "@/lib/utils";
import { makeFormResolver } from "@/lib/zod-from-schema";
import {
  buildDefaultValues,
  fieldNamesForPage,
  isVisible,
  pagesOf,
  titleOf,
  sectionsForPage,
  type FormData,
  type FormDefinition,
  type FormSection,
  type VisibleWhen,
} from "@/types/form-schema";

export interface FormRendererProps {
  definition: FormDefinition;
  initialData?: FormData;
  /** Needed by media fields so uploads land on the right patient record. */
  patientId: string;
  formInstanceId?: string;
  readOnly?: boolean;
  submitLabel?: string;
  /** Label for the "come back to this later" action. */
  draftLabel?: string;
  /**
   * Save handlers. Each must REJECT when the save fails (after surfacing the
   * error itself): that is how the wizard knows not to advance and media
   * fields know not to upload. The renderer swallows the rejection.
   */
  onSubmit: (data: FormData) => Promise<void> | void;
  /** "Fill remaining later". May navigate away. */
  onSaveDraft?: (data: FormData) => Promise<void> | void;
  /**
   * Save without leaving the page - used by "Save & next" and by media fields.
   * Falls back to `onSaveDraft`, so pass this whenever `onSaveDraft` navigates.
   */
  onAdvance?: (data: FormData, fromPage: number, toPage: number) => Promise<unknown> | unknown;
  /** Issues returned by the server, mapped back onto the offending fields. */
  serverIssues?: ValidationIssue[];
}

/** Subscribes to exactly one field so a conditional block does not re-render the form. */
function VisibilityGate({
  condition,
  children,
}: {
  condition?: VisibleWhen | null;
  children: React.ReactNode;
}) {
  const watched = useWatch({ name: condition?.field ?? "__never__" });
  if (!condition) return <>{children}</>;
  return isVisible(condition, { [condition.field]: watched }) ? <>{children}</> : null;
}

function Section({ section }: { section: FormSection }) {
  const { lang } = useFormLanguage();
  const title = titleOf(section, lang);

  const body = (
    <Card>
      {(section.title || section.description) && (
        <CardHeader>
          {section.title && (
            <CardTitle>
              {title}
              {/* Keep the English beside a translation - the printed sheet is
                  bilingual and staff move between the two. */}
              {lang !== "en" && title !== section.title && (
                <span className="ml-2 font-normal text-muted-foreground">{section.title}</span>
              )}
            </CardTitle>
          )}
          {section.description && (
            <p className="text-sm text-muted-foreground">{section.description}</p>
          )}
        </CardHeader>
      )}
      <CardContent className={section.title || section.description ? undefined : "pt-4 sm:pt-5"}>
        <div className="grid grid-cols-1 gap-x-4 gap-y-4 sm:grid-cols-12">
          {section.fields.map((field) => (
            <FieldRenderer key={field.name} field={field} section={section} />
          ))}
        </div>
      </CardContent>
    </Card>
  );

  return <VisibilityGate condition={section.visibleWhen}>{body}</VisibilityGate>;
}

/** Push server-side validation issues onto the matching RHF fields. */
function applyServerIssues(form: UseFormReturn<FormData>, issues: ValidationIssue[] | undefined) {
  if (!issues?.length) return;
  for (const issue of issues) {
    // Whole-form problems have no input to attach to; the page banner shows them.
    if (issue.field === FORM_LEVEL_ISSUE) continue;
    const path =
      issue.row !== null && issue.row !== undefined && issue.column
        ? `${issue.field}.${issue.row}.${issue.column}`
        : issue.field;
    form.setError(path as never, { type: "server", message: issue.message });
  }
}

function PageTabs({
  pages,
  current,
  onSelect,
}: {
  pages: number[];
  current: number;
  onSelect: (page: number) => void;
}) {
  return (
    <ol className="no-print flex flex-wrap items-center gap-2 text-sm">
      {pages.map((page, index) => (
        <li key={page} className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => onSelect(page)}
            aria-current={page === current ? "step" : undefined}
            className={cn(
              "flex items-center gap-2 rounded-full border px-3 py-1 transition-colors",
              page === current
                ? "border-primary bg-primary/10 font-medium text-primary"
                : "text-muted-foreground hover:bg-accent/50",
            )}
          >
            <span
              className={cn(
                "flex size-5 items-center justify-center rounded-full text-xs",
                page === current ? "bg-primary text-primary-foreground" : "bg-muted",
              )}
            >
              {index + 1}
            </span>
            Page {index + 1}
          </button>
          {index < pages.length - 1 && <span className="text-muted-foreground">/</span>}
        </li>
      ))}
    </ol>
  );
}

export function FormRenderer({
  definition,
  initialData,
  patientId,
  formInstanceId,
  readOnly = false,
  submitLabel = "Submit form",
  draftLabel = "Fill remaining later",
  onSubmit,
  onSaveDraft,
  onAdvance,
  serverIssues,
}: FormRendererProps) {
  const defaultValues = React.useMemo(
    () => buildDefaultValues(definition, initialData ?? {}),
    [definition, initialData],
  );

  const form = useForm<FormData>({
    defaultValues,
    resolver: makeFormResolver(definition, false),
    mode: "onBlur",
    reValidateMode: "onBlur",
    shouldUnregister: false,
  });

  const pages = React.useMemo(() => pagesOf(definition), [definition]);
  const [page, setPage] = React.useState(pages[0]);
  const [saving, setSaving] = React.useState<"draft" | "submit" | "advance" | null>(null);

  const pageIndex = pages.indexOf(page);
  const isLastPage = pageIndex === pages.length - 1;
  const visibleSections = React.useMemo(
    () => sectionsForPage(definition, page),
    [definition, page],
  );

  React.useEffect(() => {
    applyServerIssues(form, serverIssues);
  }, [form, serverIssues]);

  const goTo = (next: number) => {
    setPage(next);
    if (typeof window !== "undefined") window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleSubmit = form.handleSubmit(async (values) => {
    setSaving("submit");
    try {
      await onSubmit(values);
    } catch {
      // The caller surfaces the error; nothing typed is lost.
    } finally {
      setSaving(null);
    }
  });

  /** "Save & next": only this page has to be valid before moving on. */
  const handleAdvance = async () => {
    const pageFields = fieldNamesForPage(definition, page);
    const valid = await form.trigger(pageFields as never[]);
    if (!valid) return;

    const next = pages[pageIndex + 1];
    setSaving("advance");
    try {
      const values = form.getValues();
      if (onAdvance) await onAdvance(values, page, next);
      else if (onSaveDraft) await onSaveDraft(values);
      goTo(next);
    } catch {
      // The caller surfaces the error; stay put so nothing typed is lost.
    } finally {
      setSaving(null);
    }
  };

  /** Drafts skip validation entirely - half-filled work must always be saveable. */
  const handleDraft = async () => {
    if (!onSaveDraft) return;
    setSaving("draft");
    try {
      await onSaveDraft(form.getValues());
    } catch {
      // The caller surfaces the error; nothing typed is lost.
    } finally {
      setSaving(null);
    }
  };

  /** Save in place for field components. Rejects on failure so callers can stop. */
  const saveDraft = React.useMemo(() => {
    if (onAdvance) return async () => void (await onAdvance(form.getValues(), page, page));
    if (onSaveDraft) return async () => void (await onSaveDraft(form.getValues()));
    return undefined;
  }, [onAdvance, onSaveDraft, form, page]);

  const engineContext = React.useMemo(
    () => ({ patientId, formInstanceId, readOnly, definition, saveDraft }),
    [patientId, formInstanceId, readOnly, definition, saveDraft],
  );

  const errorCount = Object.keys(form.formState.errors).length;
  const busy = saving !== null;

  return (
    <FormEngineContext.Provider value={engineContext}>
      <FormProvider {...form}>
        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <div className="no-print flex flex-wrap items-center gap-3">
            {pages.length > 1 && <PageTabs pages={pages} current={page} onSelect={goTo} />}
            <div className="flex-1" />
            <LanguageSwitcher />
          </div>

          <fieldset disabled={readOnly} className="space-y-4">
            {visibleSections.map((section) => (
              <Section key={section.id} section={section} />
            ))}
          </fieldset>

          {!readOnly && (
            <div className="no-print sticky bottom-0 flex flex-wrap items-center gap-3 border-t bg-background/95 py-3 backdrop-blur">
              {pageIndex > 0 && (
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => goTo(pages[pageIndex - 1])}
                  disabled={busy}
                >
                  <ArrowLeft />
                  Back
                </Button>
              )}

              {isLastPage ? (
                <Button type="submit" disabled={busy}>
                  <Check />
                  {saving === "submit" ? "Saving..." : submitLabel}
                </Button>
              ) : (
                <Button type="button" onClick={handleAdvance} disabled={busy}>
                  {saving === "advance" ? "Saving..." : "Save & next"}
                  <ArrowRight />
                </Button>
              )}

              {onSaveDraft && (
                <Button type="button" variant="outline" onClick={handleDraft} disabled={busy}>
                  <Clock />
                  {saving === "draft" ? "Saving..." : draftLabel}
                </Button>
              )}

              {errorCount > 0 && (
                <span className="text-sm text-destructive">
                  {errorCount} field{errorCount === 1 ? "" : "s"} need attention
                </span>
              )}
            </div>
          )}
        </form>
      </FormProvider>
    </FormEngineContext.Provider>
  );
}
