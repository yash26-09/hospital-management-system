"use client";

/**
 * Form language: English by default, with Marathi and Hindi.
 *
 * The choice is remembered per device, because a given front desk fills forms
 * in one language all day. It changes the FORM only - navigation, buttons and
 * the ledger stay English, so the switcher sits on the form itself rather than
 * in the top bar where it would promise a fully translated UI.
 */

import * as React from "react";
import { Languages } from "lucide-react";

import { cn } from "@/lib/utils";
import {
  DEFAULT_FORM_LANGUAGE,
  FORM_LANGUAGES,
  type FormLanguage,
} from "@/types/form-schema";

const STORAGE_KEY = "seva.form_language";

const LanguageContext = React.createContext<{
  lang: FormLanguage;
  setLang: (lang: FormLanguage) => void;
}>({ lang: DEFAULT_FORM_LANGUAGE, setLang: () => undefined });

export function useFormLanguage() {
  return React.useContext(LanguageContext);
}

function isLanguage(value: string | null): value is FormLanguage {
  return FORM_LANGUAGES.some((entry) => entry.value === value);
}

export function FormLanguageProvider({ children }: { children: React.ReactNode }) {
  // Always start on the default so the server and first client render agree;
  // the stored choice is applied in an effect straight after.
  const [lang, setLangState] = React.useState<FormLanguage>(DEFAULT_FORM_LANGUAGE);

  React.useEffect(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (isLanguage(stored)) setLangState(stored);
    } catch {
      // Private browsing or blocked storage - the default is fine.
    }
  }, []);

  const setLang = React.useCallback((next: FormLanguage) => {
    setLangState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Not worth failing a form over.
    }
  }, []);

  const value = React.useMemo(() => ({ lang, setLang }), [lang, setLang]);
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function LanguageSwitcher({ className }: { className?: string }) {
  const { lang, setLang } = useFormLanguage();

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <Languages className="size-4 text-muted-foreground" aria-hidden />
      <div
        role="radiogroup"
        aria-label="Form language"
        className="flex rounded-lg border bg-card p-0.5"
      >
        {FORM_LANGUAGES.map((entry) => {
          const active = entry.value === lang;
          return (
            <button
              key={entry.value}
              type="button"
              role="radio"
              aria-checked={active}
              onClick={() => setLang(entry.value)}
              className={cn(
                "rounded-md px-2.5 py-1 text-sm transition-colors",
                active
                  ? "bg-primary font-medium text-primary-foreground"
                  : "text-muted-foreground hover:bg-accent",
              )}
            >
              {entry.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
