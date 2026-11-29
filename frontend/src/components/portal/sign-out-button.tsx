"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { signOut } from "@/services/auth";

export function SignOutButton() {
  const [failed, setFailed] = useState(false);

  async function click() {
    try {
      await signOut();
      // A full load on purpose: it discards pages cached for the signed-in officer.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/portal/login");
    } catch {
      setFailed(true); // never pretend the session ended
    }
  }

  return (
    <>
      <Button variant="secondary" onClick={click}>
        Sign out
      </Button>
      {failed && (
        <p role="alert" className="text-danger mt-2 text-sm">
          Sign-out failed. Close the browser to end this session.
        </p>
      )}
    </>
  );
}
