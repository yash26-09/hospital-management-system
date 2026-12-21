"use client";

/**
 * Searchable medicine box for Rx columns (`"suggest": "medicines"`).
 *
 * Typing searches the clinic's medicine list; picking one fills the box with
 * its label ("Tab. Paracetamol 500 mg"). The answer is still plain text, so a
 * medicine that is not on the list can simply be typed, and a prescription
 * keeps exactly what was written even if the list entry changes later.
 *
 * The suggestion list renders in a portal at fixed coordinates: the Rx table
 * scrolls horizontally (`overflow-x-auto`), which would clip an absolutely
 * positioned dropdown inside it.
 */

import * as React from "react";
import { createPortal } from "react-dom";
import { useController, useFormContext } from "react-hook-form";

import { Input } from "@/components/ui/input";
import { api, type Medicine } from "@/lib/api";
import { cn } from "@/lib/utils";

const SEARCH_DELAY_MS = 180;
const MAX_SUGGESTIONS = 12;

interface Position {
  top: number;
  left: number;
  width: number;
}

export function MedicinePicker({
  name,
  invalid,
  placeholder = "Search or type a medicine",
  className,
}: {
  /** RHF path, e.g. `prescription.0.medicine`. */
  name: string;
  invalid?: boolean;
  placeholder?: string;
  className?: string;
}) {
  const { control } = useFormContext();
  const { field } = useController({ name, control });
  const value = typeof field.value === "string" ? field.value : "";

  const inputRef = React.useRef<HTMLInputElement | null>(null);
  const listId = React.useId();
  /** The text being searched; null while the list is closed. */
  const [query, setQuery] = React.useState<string | null>(null);
  const [results, setResults] = React.useState<Medicine[]>([]);
  const [loading, setLoading] = React.useState(false);
  const [active, setActive] = React.useState(-1);
  const [position, setPosition] = React.useState<Position | null>(null);
  const open = query !== null;

  // Debounced search; a newer keystroke cancels the older request's result.
  React.useEffect(() => {
    if (query === null) return;
    let cancelled = false;
    setLoading(true);
    const timer = window.setTimeout(() => {
      api
        .listMedicines({ q: query.trim() || undefined, limit: MAX_SUGGESTIONS })
        .then((page) => {
          if (cancelled) return;
          setResults(page.items);
          setActive(page.items.length ? 0 : -1);
        })
        .catch(() => !cancelled && setResults([]))
        .finally(() => !cancelled && setLoading(false));
    }, SEARCH_DELAY_MS);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query]);

  // Keep the portal glued to the input while the page or the table scrolls.
  React.useLayoutEffect(() => {
    if (!open) return;
    const place = () => {
      const rect = inputRef.current?.getBoundingClientRect();
      if (rect) setPosition({ top: rect.bottom + 2, left: rect.left, width: rect.width });
    };
    place();
    window.addEventListener("scroll", place, true);
    window.addEventListener("resize", place);
    return () => {
      window.removeEventListener("scroll", place, true);
      window.removeEventListener("resize", place);
    };
  }, [open]);

  const close = () => {
    setQuery(null);
    setActive(-1);
  };

  const choose = (medicine: Medicine) => {
    field.onChange(medicine.label);
    close();
  };

  const onKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!open) {
        setQuery(value);
        return;
      }
      if (!results.length) return;
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((current) => (current + step + results.length) % results.length);
    } else if (event.key === "Enter" && open && active >= 0 && results[active]) {
      // Pick the highlighted medicine instead of submitting the form.
      event.preventDefault();
      choose(results[active]);
    } else if (event.key === "Escape" && open) {
      event.preventDefault();
      close();
    }
  };

  const activeId = active >= 0 ? `${listId}-${active}` : undefined;

  return (
    <>
      <Input
        ref={(element) => {
          inputRef.current = element;
          field.ref(element);
        }}
        name={field.name}
        value={value}
        onChange={(event) => {
          field.onChange(event.target.value);
          setQuery(event.target.value);
        }}
        onFocus={() => setQuery(value)}
        onBlur={() => {
          field.onBlur();
          close();
        }}
        onKeyDown={onKeyDown}
        placeholder={placeholder}
        autoComplete="off"
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={activeId}
        aria-invalid={invalid}
        className={className}
      />

      {open &&
        position &&
        createPortal(
          <ul
            id={listId}
            role="listbox"
            style={{
              position: "fixed",
              top: position.top,
              left: position.left,
              width: Math.max(position.width, 300),
            }}
            className="z-50 max-h-72 overflow-y-auto rounded-md border bg-popover py-1 text-sm shadow-lg"
            // Keep focus in the input so a click registers before blur closes the list.
            onMouseDown={(event) => event.preventDefault()}
          >
            {results.map((medicine, index) => (
              <li
                key={medicine.id}
                id={`${listId}-${index}`}
                role="option"
                aria-selected={index === active}
                onMouseEnter={() => setActive(index)}
                onClick={() => choose(medicine)}
                className={cn(
                  "cursor-pointer px-3 py-1.5",
                  index === active ? "bg-accent text-accent-foreground" : "hover:bg-accent/50",
                )}
              >
                <span className="font-medium">{medicine.label}</span>
                {medicine.generic_name && medicine.generic_name !== medicine.name && (
                  <span className="block text-xs text-muted-foreground">
                    {medicine.generic_name}
                  </span>
                )}
              </li>
            ))}
            {!results.length && (
              <li className="px-3 py-2 text-xs text-muted-foreground">
                {loading
                  ? "Searching..."
                  : query?.trim()
                    ? "Not in the medicine list - what you typed will be used as written."
                    : "The medicine list is empty. Add medicines from the Medicines screen."}
              </li>
            )}
          </ul>,
          document.body,
        )}
    </>
  );
}
