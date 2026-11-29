import { Input } from "@/components/ui/input";
import { firstMessage } from "@/lib/format";
import type { OfficerFields } from "@/services/officers";
import type { ApiError, Officer } from "@/types/api";

export const readOfficerForm = (form: FormData): OfficerFields => ({
  first_name: String(form.get("first_name")).trim(),
  last_name: String(form.get("last_name")).trim(),
  email: String(form.get("email")).trim(),
  phone: String(form.get("phone")).trim(),
});

export function OfficerInputs({ officer, errors }: { officer?: Officer; errors: ApiError["fields"] }) {
  return (
    <>
      <Input
        label="First name"
        name="first_name"
        defaultValue={officer?.first_name}
        error={firstMessage(errors.first_name)}
        autoComplete="off"
        required
      />
      <Input
        label="Last name"
        name="last_name"
        defaultValue={officer?.last_name}
        error={firstMessage(errors.last_name)}
        autoComplete="off"
        required
      />
      <Input
        label="Email address"
        name="email"
        type="email"
        defaultValue={officer?.email ?? ""}
        error={firstMessage(errors.email)}
        hint="Give an email address, a phone number or both."
        autoComplete="off"
      />
      <Input
        label="Phone number"
        name="phone"
        type="tel"
        defaultValue={officer?.phone ?? ""}
        error={firstMessage(errors.phone)}
        autoComplete="off"
      />
    </>
  );
}
