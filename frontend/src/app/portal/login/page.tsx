import { redirect } from "next/navigation";

import { AuthCard } from "@/components/portal/auth-card";
import { LoginForm } from "@/components/portal/login-form";
import { getHealth } from "@/services/health";
import { getMe } from "@/services/session";

export const dynamic = "force-dynamic";

export default async function LoginPage() {
  const healthy = (await getHealth()).status === "ok";
  if (healthy && (await getMe())) redirect("/portal");

  return (
    <AuthCard title="Officer sign-in">
      {!healthy && (
        <p role="alert" className="text-danger mt-3 text-sm">
          The server is not reachable at the moment.
        </p>
      )}
      <LoginForm />
    </AuthCard>
  );
}
