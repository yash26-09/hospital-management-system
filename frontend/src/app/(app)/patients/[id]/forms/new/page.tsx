"use client";

/**
 * Pick a form to fill. The list comes entirely from `form_schemas` - adding one
 * of the doctor's paper forms makes it appear here with no frontend change.
 */

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import { Camera, FileText } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, ApiError, type FormSchemaSummary } from "@/lib/api";

export default function NewFormPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [schemas, setSchemas] = React.useState<FormSchemaSummary[]>([]);
  const [error, setError] = React.useState<string | null>(null);
  const [starting, setStarting] = React.useState<string | null>(null);

  React.useEffect(() => {
    api
      .listFormSchemas()
      // Forms like the surgical consent are reached only by choosing the
      // branch that opens them, so they never appear in this list.
      .then((all) => setSchemas(all.filter((schema) => !schema.opened_by_choice)))
      .catch(() => setError("Could not load the list of forms"));
  }, []);

  const start = async (schema: FormSchemaSummary) => {
    setStarting(schema.key);
    setError(null);
    try {
      // Created as a draft up front so media fields have a record to attach to.
      const instance = await api.createFormInstance({
        patient_id: id,
        form_key: schema.key,
        status: "draft",
      });
      router.push(`/forms/${instance.id}`);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not start this form");
      setStarting(null);
    }
  };

  const byCategory = React.useMemo(() => {
    const groups = new Map<string, FormSchemaSummary[]>();
    for (const schema of schemas) {
      groups.set(schema.category, [...(groups.get(schema.category) ?? []), schema]);
    }
    return [...groups.entries()].sort(([a], [b]) => a.localeCompare(b));
  }, [schemas]);

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Choose a form</h1>
      {error && <p className="text-sm font-medium text-destructive">{error}</p>}

      {byCategory.map(([category, group]) => (
        <Card key={category}>
          <CardHeader>
            <CardTitle className="capitalize">{category}</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <ul className="divide-y">
              {group.map((schema) => (
                <li key={schema.id}>
                  <button
                    type="button"
                    onClick={() => start(schema)}
                    disabled={starting !== null}
                    className="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-accent/40 disabled:opacity-60"
                  >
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
                    <span className="text-xs text-muted-foreground">v{schema.version}</span>
                  </button>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ))}

      {schemas.length === 0 && !error && (
        <p className="text-sm text-muted-foreground">Loading available forms...</p>
      )}
    </div>
  );
}
