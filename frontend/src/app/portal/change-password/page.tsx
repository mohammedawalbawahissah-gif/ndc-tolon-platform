import { AuthCard } from "@/components/portal/auth-card";
import { ChangePasswordForm } from "@/components/portal/change-password-form";
import { SignOutButton } from "@/components/portal/sign-out-button";
import { requireOfficer } from "@/services/session";

export const dynamic = "force-dynamic";

export default async function ChangePasswordPage() {
  const me = await requireOfficer();

  return (
    <AuthCard title="Change password">
      {me.must_change_password && (
        <p className="text-secondary mt-3 text-sm">
          You are using a temporary password. Choose your own to continue.
        </p>
      )}
      <ChangePasswordForm />
      <div className="mt-4">
        <SignOutButton />
      </div>
    </AuthCard>
  );
}
