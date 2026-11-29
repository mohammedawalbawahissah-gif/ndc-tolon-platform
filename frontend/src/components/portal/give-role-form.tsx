"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { ApiRequestError } from "@/lib/api/client";
import { firstMessage } from "@/lib/format";
import { giveRole } from "@/services/officers";
import type { Role, Unit } from "@/types/api";

export function GiveRoleForm({
  officerId,
  roles,
  areas,
  branches,
}: {
  officerId: string;
  roles: Role[];
  areas: Unit[];
  branches: Unit[];
}) {
  const router = useRouter();
  const [code, setCode] = useState("");
  const [unit, setUnit] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const role = roles.find((item) => item.code === code);
  const units = role?.level === "electoral_area" ? areas : role?.level === "branch" ? branches : null;
  const unitLabel = role?.level === "branch" ? "Branch" : "Electoral Area";

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await giveRole({
        user: officerId,
        role: code,
        electoral_area: role?.level === "electoral_area" ? unit : undefined,
        branch: role?.level === "branch" ? unit : undefined,
      });
      setCode("");
      setUnit("");
      router.refresh();
    } catch (caught) {
      if (caught instanceof ApiRequestError) {
        const { fields, message } = caught.detail;
        setError(Object.values(fields).map(firstMessage).join(" ") || message);
      } else {
        setError("The server could not be reached.");
      }
    }
    setBusy(false);
  }

  return (
    <form method="post" onSubmit={submit} className="space-y-4">
      <Select
        label="Role"
        name="role"
        value={code}
        onChange={(event) => {
          setCode(event.target.value);
          setUnit("");
        }}
        options={roles.map((item) => ({
          value: item.code,
          label: item.is_sensitive ? `${item.name} (needs approval)` : item.name,
        }))}
        required
      />
      {units &&
        (units.length > 0 ? (
          <Select
            label={unitLabel}
            name="unit"
            value={unit}
            onChange={(event) => setUnit(event.target.value)}
            options={units.map((item) => ({ value: item.id, label: item.name }))}
            required
          />
        ) : (
          <p className="text-secondary text-sm">
            No {unitLabel === "Branch" ? "Branches" : "Electoral Areas"} have been recorded yet.
          </p>
        ))}
      {error && (
        <p role="alert" className="text-danger text-sm">
          {error}
        </p>
      )}
      <Button type="submit" disabled={busy || !role || (units !== null && !unit)}>
        Give role
      </Button>
    </form>
  );
}
