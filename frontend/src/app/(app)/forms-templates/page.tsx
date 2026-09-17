"use client";

/**
 * Forms & Templates - every schema the system can render.
 *
 * This list is the whole point of the schema-driven engine: a new paper form
 * appears here after an INSERT, with no frontend change.
 */

import * as React from "react";
import { Camera, FileText, Layers } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { api, type FormSchemaSummary } from "@/lib/api";

export default function FormsTemplatesPage() {
  const [schemas, setSchemas] = React.useState<FormSchemaSummary[]>([]);
  const [error, setError] = React.useState<string | null>(null);

  React.useEffect(() => {
    api
      .listFormSchemas()
      .then(setSchemas)
      .catch(() => setError("Could not load form templates"));
  }, []);

  const byCategory = React.useMemo(() => {
    const groups = new Map<string, FormSchemaSummary[]>();
    for (const schema of schemas) {
      groups.set(schema.category, [...(groups.get(schema.category) ?? []), schema]);
    }
    return [...groups.entries()].sort(([a], [b]) => a.localeCompare(b));
  }, [schemas]);

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3">
        <span className="flex size-11 items-center justify-center rounded-xl bg-primary-soft text-primary">
          <Layers className="size-5" />
        </span>
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Forms &amp; Templates</h1>
          <p className="text-sm text-muted-foreground">
            Every form the system can render. Adding a paper form is a schema entry, not a release.
          </p>
        </div>
      </div>

      {error && <p className="text-sm font-medium text-destructive">{error}</p>}

      {byCategory.map(([category, group]) => (
        <section key={category} className="rounded-2xl border bg-card">
          <h2 className="border-b px-4 py-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
            {category}
          </h2>
          <ul className="divide-y">
            {group.map((schema) => (
              <li key={schema.id} className="flex items-center gap-3 px-4 py-3">
                {schema.unlocks_media ? (
                  <Camera className="size-4 shrink-0 text-primary" />
                ) : (
                  <FileText className="size-4 shrink-0 text-muted-foreground" />
                )}
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">
                    {schema.title}
                    {schema.title_mr && (
                      <span className="ml-2 font-normal text-muted-foreground">
                        {schema.title_mr}
                      </span>
                    )}
                  </p>
                  {schema.description && (
                    <p className="text-xs text-muted-foreground">{schema.description}</p>
                  )}
                </div>
                {schema.unlocks_media && <Badge>unlocks media</Badge>}
                <span className="shrink-0 text-xs text-muted-foreground">v{schema.version}</span>
              </li>
            ))}
          </ul>
        </section>
      ))}

      {schemas.length === 0 && !error && (
        <p className="text-sm text-muted-foreground">Loading templates...</p>
      )}
    </div>
  );
}
