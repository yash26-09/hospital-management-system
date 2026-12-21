"use client";

/**
 * The clinic's own medicine list - what the Rx picker in the OPD and IPD forms
 * suggests as the doctor types.
 *
 * Anyone clinical can search and add (a new medicine often turns up mid-clinic).
 * Editing and removing are for the doctor and admin; the API enforces the same.
 * Removing only stops a medicine being suggested - prescriptions already written
 * keep their text.
 */

import * as React from "react";
import { Check, Pencil, Pill, Plus, Search, Trash2, X } from "lucide-react";

import { useAuth } from "@/components/auth-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  api,
  ApiError,
  DOSAGE_FORMS,
  type DosageForm,
  type Medicine,
  type MedicineInput,
} from "@/lib/api";

const PAGE_SIZE = 50;

const EMPTY: MedicineInput = { name: "", generic_name: "", dosage_form: "Tablet", strength: "" };

/** Blank optional fields go to the API as null, not "". */
function toPayload(input: MedicineInput): MedicineInput {
  return {
    name: input.name.trim(),
    generic_name: input.generic_name?.trim() || null,
    dosage_form: input.dosage_form,
    strength: input.strength?.trim() || null,
  };
}

function MedicineFields({
  value,
  onChange,
  idPrefix,
  compact = false,
}: {
  value: MedicineInput;
  onChange: (next: MedicineInput) => void;
  idPrefix: string;
  compact?: boolean;
}) {
  const set = (patch: Partial<MedicineInput>) => onChange({ ...value, ...patch });
  const size = compact ? "h-8 text-sm" : undefined;
  return (
    <>
      <div className="space-y-1">
        {!compact && <Label htmlFor={`${idPrefix}-name`}>Name *</Label>}
        <Input
          id={`${idPrefix}-name`}
          value={value.name}
          onChange={(event) => set({ name: event.target.value })}
          placeholder="e.g. Paracetamol"
          aria-label="Medicine name"
          className={size}
          required
        />
      </div>
      <div className="space-y-1">
        {!compact && <Label htmlFor={`${idPrefix}-generic`}>Generic name</Label>}
        <Input
          id={`${idPrefix}-generic`}
          value={value.generic_name ?? ""}
          onChange={(event) => set({ generic_name: event.target.value })}
          placeholder="optional"
          aria-label="Generic name"
          className={size}
        />
      </div>
      <div className="space-y-1">
        {!compact && <Label htmlFor={`${idPrefix}-form`}>Form</Label>}
        <Select
          id={`${idPrefix}-form`}
          value={value.dosage_form}
          onChange={(event) => set({ dosage_form: event.target.value as DosageForm })}
          aria-label="Form"
          className={size}
        >
          {DOSAGE_FORMS.map((form) => (
            <option key={form} value={form}>
              {form}
            </option>
          ))}
        </Select>
      </div>
      <div className="space-y-1">
        {!compact && <Label htmlFor={`${idPrefix}-strength`}>Strength</Label>}
        <Input
          id={`${idPrefix}-strength`}
          value={value.strength ?? ""}
          onChange={(event) => set({ strength: event.target.value })}
          placeholder="e.g. 500 mg"
          aria-label="Strength"
          className={size}
        />
      </div>
    </>
  );
}

export default function MedicinesPage() {
  const { user } = useAuth();
  const canManage = user?.role === "doctor" || user?.role === "admin";

  const [query, setQuery] = React.useState("");
  const [items, setItems] = React.useState<Medicine[]>([]);
  const [total, setTotal] = React.useState(0);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [notice, setNotice] = React.useState<string | null>(null);
  const [reloadKey, setReloadKey] = React.useState(0);

  const [draft, setDraft] = React.useState<MedicineInput>(EMPTY);
  const [adding, setAdding] = React.useState(false);
  const [editing, setEditing] = React.useState<{ id: string; value: MedicineInput } | null>(null);
  const [busyId, setBusyId] = React.useState<string | null>(null);

  // Debounced so typing in the search box does not fire a request per key.
  React.useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      setLoading(true);
      api
        .listMedicines({ q: query.trim() || undefined, limit: PAGE_SIZE })
        .then((page) => {
          if (cancelled) return;
          setItems(page.items);
          setTotal(page.total);
        })
        .catch((caught) => {
          if (!cancelled) setError(caught instanceof ApiError ? caught.message : "Failed to load");
        })
        .finally(() => !cancelled && setLoading(false));
    }, 200);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query, reloadKey]);

  const report = (caught: unknown, fallback: string) =>
    setError(caught instanceof ApiError ? caught.message : fallback);

  const add = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!draft.name.trim()) return;
    setAdding(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.addMedicine(toPayload(draft));
      setNotice(`Added ${created.label}`);
      setDraft({ ...EMPTY, dosage_form: draft.dosage_form });
      setReloadKey((key) => key + 1);
    } catch (caught) {
      report(caught, "Could not add the medicine");
    } finally {
      setAdding(false);
    }
  };

  const save = async () => {
    if (!editing || !editing.value.name.trim()) return;
    setBusyId(editing.id);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.updateMedicine(editing.id, toPayload(editing.value));
      setItems((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      setNotice(`Saved ${updated.label}`);
      setEditing(null);
    } catch (caught) {
      report(caught, "Could not save the medicine");
    } finally {
      setBusyId(null);
    }
  };

  const remove = async (medicine: Medicine) => {
    const ok = window.confirm(
      `Remove "${medicine.label}" from the medicine list?\n\n` +
        "It will no longer be suggested. Prescriptions already written keep it.",
    );
    if (!ok) return;
    setBusyId(medicine.id);
    setError(null);
    setNotice(null);
    try {
      await api.removeMedicine(medicine.id);
      setNotice(`Removed ${medicine.label}`);
      setReloadKey((key) => key + 1);
    } catch (caught) {
      report(caught, "Could not remove the medicine");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Pill className="size-5 text-primary" />
        <h1 className="text-xl font-semibold">Medicines</h1>
        <Badge variant="secondary">{total}</Badge>
        <p className="w-full text-sm text-muted-foreground">
          The list the OPD and IPD prescription columns suggest from. Pick from it while
          prescribing, or type a medicine that is not listed.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Add a medicine</CardTitle>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={add}
            className="grid grid-cols-1 items-end gap-3 sm:grid-cols-2 lg:grid-cols-[2fr_2fr_1fr_1fr_auto]"
          >
            <MedicineFields value={draft} onChange={setDraft} idPrefix="new" />
            <Button type="submit" disabled={adding || !draft.name.trim()} className="gap-2">
              <Plus className="size-4" />
              {adding ? "Adding..." : "Add"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {error && (
        <p role="alert" className="text-sm font-medium text-destructive">
          {error}
        </p>
      )}
      {notice && !error && (
        <p role="status" className="text-sm text-primary">
          {notice}
        </p>
      )}

      <Card>
        <CardContent className="p-0">
          <div className="border-b p-3">
            <div className="relative max-w-sm">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 size-4 text-muted-foreground" />
              <Input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search by name or generic name"
                className="pl-8"
                aria-label="Search medicines"
              />
            </div>
          </div>

          {loading && items.length === 0 ? (
            <p className="p-6 text-sm text-muted-foreground">Loading medicines...</p>
          ) : items.length === 0 ? (
            <p className="p-6 text-sm text-muted-foreground">
              {query ? "No medicine matches that search." : "The medicine list is empty."}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-muted/40 text-left text-xs uppercase tracking-wide text-muted-foreground">
                  <tr>
                    <th className="px-3 py-2 font-medium">Name</th>
                    <th className="px-3 py-2 font-medium">Generic name</th>
                    <th className="px-3 py-2 font-medium">Form</th>
                    <th className="px-3 py-2 font-medium">Strength</th>
                    <th className="px-3 py-2 font-medium">Prescribed as</th>
                    {canManage && <th className="px-3 py-2" aria-label="Actions" />}
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {items.map((medicine) =>
                    editing?.id === medicine.id ? (
                      <tr key={medicine.id} className="bg-accent/30">
                        <td className="px-2 py-1.5" colSpan={4}>
                          <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
                            <MedicineFields
                              value={editing.value}
                              onChange={(value) => setEditing({ id: medicine.id, value })}
                              idPrefix={`edit-${medicine.id}`}
                              compact
                            />
                          </div>
                        </td>
                        <td className="px-3 py-1.5 text-muted-foreground">-</td>
                        <td className="px-2 py-1.5">
                          <div className="flex justify-end gap-1">
                            <Button
                              size="icon"
                              variant="ghost"
                              className="size-8"
                              onClick={save}
                              disabled={busyId === medicine.id || !editing.value.name.trim()}
                              aria-label="Save"
                            >
                              <Check className="size-4" />
                            </Button>
                            <Button
                              size="icon"
                              variant="ghost"
                              className="size-8"
                              onClick={() => setEditing(null)}
                              aria-label="Cancel"
                            >
                              <X className="size-4" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ) : (
                      <tr key={medicine.id}>
                        <td className="px-3 py-2 font-medium">{medicine.name}</td>
                        <td className="px-3 py-2 text-muted-foreground">
                          {medicine.generic_name ?? ""}
                        </td>
                        <td className="px-3 py-2">{medicine.dosage_form}</td>
                        <td className="px-3 py-2">{medicine.strength ?? ""}</td>
                        <td className="px-3 py-2 text-muted-foreground">{medicine.label}</td>
                        {canManage && (
                          <td className="px-2 py-1.5">
                            <div className="flex justify-end gap-1">
                              <Button
                                size="icon"
                                variant="ghost"
                                className="size-8"
                                onClick={() =>
                                  setEditing({
                                    id: medicine.id,
                                    value: {
                                      name: medicine.name,
                                      generic_name: medicine.generic_name ?? "",
                                      dosage_form: medicine.dosage_form,
                                      strength: medicine.strength ?? "",
                                    },
                                  })
                                }
                                aria-label={`Edit ${medicine.label}`}
                              >
                                <Pencil className="size-4" />
                              </Button>
                              <Button
                                size="icon"
                                variant="ghost"
                                className="size-8 text-destructive"
                                onClick={() => remove(medicine)}
                                disabled={busyId === medicine.id}
                                aria-label={`Remove ${medicine.label}`}
                              >
                                <Trash2 className="size-4" />
                              </Button>
                            </div>
                          </td>
                        )}
                      </tr>
                    ),
                  )}
                </tbody>
              </table>
            </div>
          )}

          {total > items.length && (
            <p className="border-t px-3 py-2 text-xs text-muted-foreground">
              Showing {items.length} of {total}. Search to narrow the list.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
