"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ChevronLeft, ChevronRight, FileSearch, LoaderCircle, Plus, RefreshCw, Search } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogTitle } from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { apiClient } from "@/lib/api/client";
import { apiErrorMessage } from "@/lib/api/services/api";
import { isBackendPaginatedResponse } from "@/lib/api/pagination";

export type RecordRow = Record<string, unknown>;
export type RecordField = {
  key: string;
  label: string;
  type?: "text" | "number" | "date" | "time" | "email" | "password" | "textarea";
  min?: number;
  max?: number;
  step?: number;
  optional?: boolean;
  options?: { value: string; label: string }[];
  lookup?: { url: string; value?: string; label?: string };
};
type Query = { skip: number; limit: number; search?: string };
type Edit = { fields: RecordField[] };
type Identifier = string | number;

interface ApiListPageProps {
  title: string;
  description: string;
  fetchData: (query: Query) => Promise<unknown>;
  createConfig?: Edit & { label?: string; onCreate: (payload: RecordRow) => Promise<unknown> };
  updateConfig?: Edit & { idKey: string; onUpdate: (id: Identifier, payload: RecordRow) => Promise<unknown> };
  deleteConfig?: { idKey: string; onDelete: (id: Identifier) => Promise<unknown> };
  columns?: string[];
  actions?: (row: RecordRow, reload: () => void) => ReactNode;
  serverSearch?: boolean;
  initialCreate?: boolean;
}

function heading(value: string) {
  return value.replace(/_/g, " ").replace(/\b(id|url)\b/gi, (word) => word.toUpperCase()).replace(/^./, (letter) => letter.toUpperCase());
}

function cell(value: unknown, column: string) {
  if (value == null || value === "") return "—";
  if (typeof value === "boolean") return column === "is_published" ? value ? "Published" : "Draft" : value ? "Yes" : "No";
  if (typeof value === "number") return new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(value);
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T/.test(value)) {
    const date = new Date(value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : value + "Z");
    return Number.isNaN(date.getTime()) ? value : date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  }
  return typeof value === "object" ? "—" : String(value);
}

function RecordInput({ field, value, onChange }: { field: RecordField; value: string; onChange: (value: string) => void }) {
  const [choices, setChoices] = useState<RecordRow[]>([]);
  const lookup = field.lookup;

  useEffect(() => {
    if (!lookup) return;
    let active = true;
    void apiClient.get(lookup.url, { limit: 100 }).then((data) => {
      if (active) setChoices(isBackendPaginatedResponse<RecordRow>(data) ? data.data : Array.isArray(data) ? data : []);
    }).catch(() => {});
    return () => { active = false; };
  }, [lookup]);

  const listId = `options-${field.key}`;
  const props = { value, onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => onChange(event.target.value), required: !field.optional };

  return (
    <label className="block space-y-1.5 text-sm font-medium">
      <span>{field.label}</span>
      {field.options ? (
        <select {...props} className="h-10 w-full rounded-md border bg-background px-3 text-sm">
          <option value="">Select…</option>
          {field.options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
      ) : field.type === "textarea" ? (
        <textarea {...props} rows={4} className="w-full rounded-md border bg-background p-3 text-sm" />
      ) : (
        <Input {...props} type={field.type ?? "text"} min={field.min} max={field.max} step={field.step} list={lookup ? listId : undefined} autoComplete={field.type === "password" ? "new-password" : undefined} />
      )}
      {lookup && <datalist id={listId}>{choices.map((item, index) => <option key={String(item.id ?? index)} value={String(item[lookup.value ?? "id"] ?? "")}>{String(item[lookup.label ?? "name"] ?? "")}</option>)}</datalist>}
    </label>
  );
}

export function ApiListPage({ title, description, fetchData, createConfig, updateConfig, deleteConfig, columns, actions, serverSearch, initialCreate }: ApiListPageProps) {
  const [rows, setRows] = useState<RecordRow[]>([]);
  const [total, setTotal] = useState<number>();
  const [page, setPage] = useState(0);
  const [search, setSearch] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [form, setForm] = useState<Record<string, string>>({});
  const [editor, setEditor] = useState<{ id?: Identifier } | null>(initialCreate ? {} : null);
  const [deleting, setDeleting] = useState<Identifier | null>(null);
  const [busy, setBusy] = useState(false);
  const limit = 20;
  const reload = () => setRefresh((value) => value + 1);
  const remoteSearch = serverSearch ? search : undefined;

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const timer = setTimeout(() => {
      void fetchData({ skip: page * limit, limit, search: remoteSearch || undefined }).then((data) => {
        if (!active) return;
        if (isBackendPaginatedResponse<RecordRow>(data)) {
          setTotal(data.meta.total);
          if (page > 0 && data.meta.total <= page * limit) setPage(Math.max(0, Math.ceil(data.meta.total / limit) - 1));
          setRows(data.data);
        } else {
          setTotal(undefined);
          setRows(Array.isArray(data) ? data : data && typeof data === "object" ? [data as RecordRow] : []);
        }
      }).catch((error) => {
        if (active) { setRows([]); setError(apiErrorMessage(error)); }
      }).finally(() => {
        if (active) setLoading(false);
      });
    }, remoteSearch ? 220 : 0);
    return () => { active = false; clearTimeout(timer); };
    // Inline fetch callbacks describe the current route and are refreshed through the table controls.
  }, [page, remoteSearch, refresh]);

  const localQuery = serverSearch ? "" : search.trim().toLowerCase();
  const visible = localQuery ? rows.filter((row) => Object.values(row).some((value) => String(value ?? "").toLowerCase().includes(localQuery))) : rows;
  const keys = columns ?? Object.keys(rows[0] ?? {}).filter((key) => !["password", "created_by"].includes(key)).slice(0, 8);
  const config = editor?.id === undefined ? createConfig : updateConfig;

  function openEditor(row?: RecordRow) {
    const config = row ? updateConfig : createConfig;
    if (!config) return;
    setFormError("");
    setEditor({ id: row && updateConfig ? row[updateConfig.idKey] as Identifier : undefined });
    setForm(Object.fromEntries(config.fields.map(({ key }) => [key, String(row?.[key] ?? "")])));
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editor || !config) return;
    const payload = Object.fromEntries(config.fields.flatMap((field) => {
      const raw = form[field.key] ?? "";
      if (field.optional && !raw.trim()) return [];
      return [[field.key, field.type === "number" ? Number(raw) : field.type === "password" ? raw : raw.trim()]];
    }));
    setBusy(true);
    setFormError("");
    try {
      if (editor.id === undefined) await createConfig?.onCreate(payload);
      else await updateConfig?.onUpdate(editor.id, payload);
      setEditor(null);
      toast.success(editor.id === undefined ? "Record created" : "Changes saved");
      reload();
    } catch (error) {
      setFormError(apiErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (deleting === null || !deleteConfig) return;
    setBusy(true);
    try {
      await deleteConfig.onDelete(deleting);
      toast.success("Record deleted");
      reload();
    } catch (error) {
      toast.error(apiErrorMessage(error));
    } finally {
      setBusy(false);
      setDeleting(null);
    }
  }

  return (
    <>
      <PageHeader title={title} description={description}>
        <Button variant="outline" onClick={reload} disabled={loading}><RefreshCw className={loading ? "animate-spin" : undefined} /> Refresh</Button>
        {createConfig && <Button onClick={() => openEditor()}><Plus /> {createConfig.label ?? "Add record"}</Button>}
      </PageHeader>

      <section className="overflow-hidden rounded-xl border bg-card shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b px-4 py-4 sm:px-5">
          <div className="relative w-full sm:max-w-xs">
            <Search className="pointer-events-none absolute top-2.5 left-3 size-4 text-muted-foreground" />
            <Input type="search" aria-label={serverSearch ? "Search records" : "Filter visible records"} placeholder={serverSearch ? "Search records" : total === undefined ? "Filter records" : "Filter this page"} className="pl-9" value={search} onChange={(event) => { setSearch(event.target.value); if (serverSearch) setPage(0); }} />
          </div>
          <span className="text-sm text-muted-foreground" aria-live="polite">{total ?? rows.length} records</span>
        </div>

        {error ? <p role="alert" className="p-6 text-sm text-destructive">{error}</p> : loading ? (
          <div role="status" className="flex items-center justify-center gap-2 p-12 text-sm text-muted-foreground"><LoaderCircle className="size-4 animate-spin" /> Loading records…</div>
        ) : !visible.length ? (
          <div className="grid justify-items-center gap-2 px-4 py-14 text-center">
            <span className="mb-1 grid size-11 place-items-center rounded-xl bg-primary/10 text-primary"><FileSearch className="size-5" /></span>
            <p className="font-medium">No records found</p>
            <p className="text-sm text-muted-foreground">{search ? "Try a different search." : "Records will appear here when available."}</p>
          </div>
        ) : (
          <Table>
            <TableHeader><TableRow className="bg-muted/50">{keys.map((key) => <TableHead key={key} className="px-4 text-xs font-semibold text-muted-foreground">{heading(key)}</TableHead>)}{(updateConfig || deleteConfig || actions) && <TableHead className="px-4 text-right">Actions</TableHead>}</TableRow></TableHeader>
            <TableBody>{visible.map((row, index) => (
              <TableRow key={String(row.id ?? index)}>
                {keys.map((key, column) => (
                  <TableCell key={key} className="max-w-72 truncate px-4 py-3.5" title={cell(row[key], key)}>
                    {["status", "is_published", "role"].includes(key) ? <span className={`rounded-md px-2 py-1 text-xs font-medium capitalize ${["paid", "present", "published"].includes(cell(row[key], key).toLowerCase()) ? "bg-primary/10 text-primary" : "bg-muted text-muted-foreground"}`}>{cell(row[key], key)}</span> :
                    <span className={column === 0 ? "font-medium" : undefined}>{cell(row[key], key)}</span>}
                  </TableCell>
                ))}
                {(updateConfig || deleteConfig || actions) && <TableCell className="px-4 text-right">
                  <div className="flex items-center justify-end gap-1.5">
                    {actions?.(row, reload)}
                    {updateConfig && row[updateConfig.idKey] != null && <Button variant="ghost" size="sm" onClick={() => openEditor(row)}>Edit</Button>}
                    {deleteConfig && row[deleteConfig.idKey] != null && <Button variant="ghost" size="sm" className="text-destructive hover:text-destructive" onClick={() => setDeleting(row[deleteConfig.idKey] as Identifier)}>Delete</Button>}
                  </div>
                </TableCell>}
              </TableRow>
            ))}</TableBody>
          </Table>
        )}

        {total !== undefined && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-t px-4 py-3 text-sm text-muted-foreground sm:px-5">
            <span>Page {page + 1} of {Math.max(1, Math.ceil(total / limit))}</span>
            <div className="flex gap-2">
              <Button size="icon-sm" variant="outline" aria-label="Previous page" disabled={loading || page === 0} onClick={() => setPage(page - 1)}><ChevronLeft /></Button>
              <Button size="icon-sm" variant="outline" aria-label="Next page" disabled={loading || (page + 1) * limit >= total} onClick={() => setPage(page + 1)}><ChevronRight /></Button>
            </div>
          </div>
        )}
      </section>

      <Dialog open={!!editor} onOpenChange={(open) => { if (!open && !busy) setEditor(null); }}>
        <DialogContent className="max-h-[92dvh] overflow-auto sm:max-w-lg">
          <DialogTitle>{editor?.id === undefined ? createConfig?.label ?? "Add record" : "Edit record"}</DialogTitle>
          <DialogDescription>{title}</DialogDescription>
          <form className="space-y-4" onSubmit={save}>
            {formError && <p role="alert" className="text-sm text-destructive">{formError}</p>}
            <div className="grid gap-4 sm:grid-cols-2">
              {config?.fields.map((field) => <div key={field.key} className={field.type === "textarea" ? "sm:col-span-2" : undefined}><RecordInput field={field} value={form[field.key] ?? ""} onChange={(value) => setForm((prev) => ({ ...prev, [field.key]: value }))} /></div>)}
            </div>
            <DialogFooter><Button type="button" variant="outline" disabled={busy} onClick={() => setEditor(null)}>Cancel</Button><Button type="submit" disabled={busy}>{busy && <LoaderCircle className="animate-spin" />} Save</Button></DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
      <ConfirmDialog open={deleting !== null} onOpenChange={(value) => { if (!value && !busy) setDeleting(null); }}
        title="Delete this record?" description="This action permanently removes the selected record." confirmText="Delete" variant="destructive" onConfirm={() => void remove()} isLoading={busy} />
    </>
  );
}
