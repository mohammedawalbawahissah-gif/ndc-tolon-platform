"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import type { Field, Option } from "@/config/resources";
import { ApiRequestError, apiPatch, apiPost } from "@/lib/api/client";
import { firstMessage } from "@/lib/format";
import type { ApiError } from "@/types/api";

type Values = Record<string, unknown>;

const box = "border-border bg-background mt-1 w-full rounded-md border px-3 py-2";

export function ResourceForm({
  api,
  slug,
  id,
  fields,
  initial = {},
  options,
}: {
  api: string;
  slug: string;
  id?: string;
  fields: Field[];
  initial?: Values;
  options: Record<string, Option[]>;
}) {
  const router = useRouter();
  const [errors, setErrors] = useState<ApiError["fields"]>({});
  const [message, setMessage] = useState("");
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const creating = !id;
  const shown = fields.filter((f) =>
    creating ? !f.editOnly : !f.createOnly && !(f.fixed && f.kind === "file"),
  );

  function body(form: FormData): FormData | Values {
    const editable = shown.filter((f) => creating || !f.fixed);
    if (editable.some((f) => f.kind === "file")) {
      const data = new FormData();
      for (const field of editable) {
        const value = form.get(field.name);
        if (field.kind === "checkbox") data.set(field.name, value ? "true" : "false");
        else if (value instanceof File ? value.size > 0 : value) data.set(field.name, value as Blob | string);
      }
      return data;
    }
    return Object.fromEntries(
      editable.map((field) => {
        if (field.kind === "checkbox") return [field.name, form.get(field.name) === "on"];
        const text = String(form.get(field.name) ?? "").trim();
        const nullable = ["number", "date", "datetime", "lookup"].includes(field.kind ?? "") ||
          ["latitude", "longitude"].includes(field.name);
        return [field.name, text === "" && nullable ? null : text];
      }),
    );
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const payload = body(new FormData(event.currentTarget));
    // Leave out empty optional values when creating, so server defaults apply.
    if (creating && !(payload instanceof FormData)) {
      for (const [key, value] of Object.entries(payload)) {
        if (value === "" || value === null) delete payload[key];
      }
    }
    setBusy(true);
    setErrors({});
    setMessage("");
    setSaved(false);
    try {
      if (creating) {
        const record = await apiPost<{ id: string }>(`${api}/`, payload);
        router.push(`/portal/${slug}/${record.id}`);
        router.refresh();
        return;
      }
      await apiPatch(`${api}/${id}/`, payload);
      setSaved(true);
      router.refresh();
    } catch (caught) {
      if (caught instanceof ApiRequestError) {
        setErrors(caught.detail.fields);
        setMessage(firstMessage(caught.detail.fields.non_field_errors) ?? caught.detail.message);
      } else {
        setMessage("The server could not be reached.");
      }
    }
    setBusy(false);
  }

  return (
    <form method="post" onSubmit={submit} className="space-y-4">
      {shown.map((field) => (
        <Control
          key={field.name}
          field={field}
          value={initial[field.name]}
          creating={creating}
          options={field.options ?? options[field.name] ?? []}
          error={firstMessage(errors[field.name])}
        />
      ))}
      {message && (
        <p role="alert" className="text-danger text-sm">
          {message}
        </p>
      )}
      {saved && (
        <p role="status" className="text-success text-sm">
          Saved.
        </p>
      )}
      <Button type="submit" disabled={busy}>
        {busy ? "Saving…" : creating ? "Create" : "Save"}
      </Button>
    </form>
  );
}

function Control({
  field,
  value,
  creating,
  options,
  error,
}: {
  field: Field;
  value: unknown;
  creating: boolean;
  options: Option[];
  error?: string;
}) {
  const locked = !creating && field.fixed;
  const common = {
    id: field.name,
    name: field.name,
    disabled: locked,
    required: field.required && !locked,
    "aria-invalid": error ? true : undefined,
  };
  const text = value === null || value === undefined ? "" : String(value);
  let control: React.ReactNode;

  if (field.kind === "checkbox") {
    const checked = value === undefined ? field.name === "is_active" : Boolean(value);
    return (
      <div>
        <label className="flex items-center gap-2 text-sm font-medium">
          <input type="checkbox" {...common} required={false} defaultChecked={checked} />
          {field.label}
        </label>
        {error && <p className="text-danger mt-1 text-sm">{error}</p>}
      </div>
    );
  }
  if (field.kind === "textarea") {
    control = <textarea {...common} rows={5} defaultValue={text} className={box} />;
  } else if (field.kind === "select" || field.kind === "lookup") {
    // Keep a current value that is no longer in the list.
    const missing = text && !options.some((o) => o.value === text);
    control = (
      <select {...common} defaultValue={text} className={box}>
        <option value="">{field.required ? "Choose…" : "None"}</option>
        {missing && <option value={text}>Current choice</option>}
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    );
  } else if (field.kind === "file") {
    control = <input type="file" {...common} className={box} />;
  } else {
    const type = { number: "number", date: "date", datetime: "datetime-local" }[field.kind as string] ?? "text";
    // Times are Ghana time (UTC), which is what the server sends.
    const shownValue = field.kind === "datetime" ? text.slice(0, 16) : text;
    control = <input type={type} min={type === "number" ? 0 : undefined} {...common} defaultValue={shownValue} className={box} />;
  }

  return (
    <div>
      <label htmlFor={field.name} className="block text-sm font-medium">
        {field.label}
        {field.required && !locked ? " *" : ""}
      </label>
      {control}
      {(error || field.hint) && (
        <p className={`mt-1 text-sm ${error ? "text-danger" : "text-secondary"}`}>{error ?? field.hint}</p>
      )}
    </div>
  );
}
