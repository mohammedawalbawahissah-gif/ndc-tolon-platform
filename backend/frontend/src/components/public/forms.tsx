"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import type { Dictionary } from "@/i18n/en";
import type { Locale } from "@/i18n/config";
import { ApiRequestError, apiPost } from "@/lib/api/client";
import { firstMessage } from "@/lib/format";
import type { ApiError } from "@/types/api";

function usePublicForm(path: string, failed: string, extra: Record<string, string> = {}) {
  const [state, setState] = useState<"ready" | "busy" | "sent">("ready");
  const [errors, setErrors] = useState<ApiError["fields"]>({});
  const [message, setMessage] = useState("");

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = { ...Object.fromEntries(form), consent: form.get("consent") === "on", ...extra };
    setState("busy");
    setErrors({});
    setMessage("");
    try {
      await apiPost(path, body);
      setState("sent");
    } catch (caught) {
      if (caught instanceof ApiRequestError) {
        setErrors(caught.detail.fields);
        setMessage(firstMessage(caught.detail.fields.non_field_errors) ?? caught.detail.message);
      } else {
        setMessage(failed);
      }
      setState("ready");
    }
  }
  return { state, errors, message, submit };
}

/* A field people never see. Automated spam tends to fill it. */
const Trap = () => (
  <div aria-hidden="true" className="absolute -left-[9999px]">
    <label htmlFor="website">Website</label>
    <input id="website" name="website" tabIndex={-1} autoComplete="off" />
  </div>
);

function Consent({ label, error }: { label: string; error?: string }) {
  return (
    <div>
      <label className="flex items-start gap-2 text-sm">
        <input type="checkbox" name="consent" required className="mt-1" />
        <span>{label}</span>
      </label>
      {error && <p className="text-danger text-sm">{error}</p>}
    </div>
  );
}

function Outcome({ message }: { message: string }) {
  return message ? (
    <p role="alert" className="text-danger text-sm">
      {message}
    </p>
  ) : null;
}

export function RegistrationForm({ slug, text }: { slug: string; text: Dictionary }) {
  const form = usePublicForm(`public/events/${slug}/register/`, text.sendFailed);
  if (form.state === "sent") return <p role="status">{text.sent}</p>;
  return (
    <form method="post" onSubmit={form.submit} className="mt-3 max-w-md space-y-4">
      <p className="text-secondary text-sm">{text.registrationNotice}</p>
      <Input label={text.fullName} name="full_name" required maxLength={150}
        error={firstMessage(form.errors.full_name)} />
      <Input label={text.phone} name="phone" type="tel" required error={firstMessage(form.errors.phone)} />
      <Trap />
      <Consent label={text.consent} error={firstMessage(form.errors.consent)} />
      <Outcome message={form.message} />
      <Button type="submit" disabled={form.state === "busy"}>
        {form.state === "busy" ? text.sending : text.register}
      </Button>
    </form>
  );
}

export function EnquiryForm({ locale, text }: { locale: Locale; text: Dictionary }) {
  const form = usePublicForm("public/enquiries/", text.sendFailed, { language: locale });
  if (form.state === "sent") return <p role="status">{text.sent}</p>;
  const categories = [
    ["general", text.categoryGeneral],
    ["membership", text.categoryMembership],
    ["events", text.categoryEvents],
    ["media", text.categoryMedia],
    ["privacy", text.categoryPrivacy],
    ["other", text.categoryOther],
  ];
  return (
    <form method="post" onSubmit={form.submit} className="mt-3 max-w-md space-y-4">
      <Select label={text.messageType} name="kind" required placeholder={text.choose} options={[
        { value: "enquiry", label: text.enquiry },
        { value: "feedback", label: text.feedback },
      ]} />
      <Select label={text.subject} name="category" required placeholder={text.choose}
        options={categories.map(([value, label]) => ({ value, label }))} />
      <Input label={text.fullName} name="name" required maxLength={150} error={firstMessage(form.errors.name)} />
      <Input label={text.phone} name="phone" type="tel" hint={text.contactNotice}
        error={firstMessage(form.errors.phone)} />
      <Input label={text.email} name="email" type="email" error={firstMessage(form.errors.email)} />
      <div>
        <label htmlFor="message" className="block text-sm font-medium">
          {text.message}
        </label>
        <textarea id="message" name="message" required rows={6} maxLength={3000}
          className="border-border bg-background mt-1 w-full rounded-md border px-3 py-2.5" />
      </div>
      <Trap />
      <Consent label={text.consent} error={firstMessage(form.errors.consent)} />
      <Outcome message={form.message} />
      <Button type="submit" disabled={form.state === "busy"}>
        {form.state === "busy" ? text.sending : text.send}
      </Button>
    </form>
  );
}
