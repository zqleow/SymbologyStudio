/**
 * Simulated sign-in. The assignment does not require authentication, so the
 * user picks a demo identity, which is sent as X-User-Id. Replacing this with
 * real auth (OIDC) only changes this hook and the API client's middleware.
 */
import { useEffect, useState } from "react";
import { setApiUser } from "../api/client";

export const DEMO_USERS = ["alice", "bob", "carol"] as const;
const STORAGE_KEY = "symbology-studio.user";

function initialUser(): string {
  const stored = window.localStorage.getItem(STORAGE_KEY);
  return stored && (DEMO_USERS as readonly string[]).includes(stored) ? stored : DEMO_USERS[0];
}

export function useCurrentUser() {
  const [userId, setUserId] = useState<string>(() => {
    const user = initialUser();
    setApiUser(user); // set before the first request goes out
    return user;
  });

  useEffect(() => {
    setApiUser(userId);
    window.localStorage.setItem(STORAGE_KEY, userId);
  }, [userId]);

  return { userId, setUserId };
}
