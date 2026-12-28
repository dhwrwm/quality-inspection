"use server";

import { cookies } from "next/headers";

import { getUsers, USER_COOKIE } from "./current-user";

export async function switchUser(formData: FormData) {
  const userId = formData.get("userId");
  const user = (await getUsers()).find((candidate) => candidate.id === userId);
  if (!user) return;

  // Setting a cookie in a Server Action also re-renders the current page.
  (await cookies()).set(USER_COOKIE, user.id, { httpOnly: true, sameSite: "lax" });
}
