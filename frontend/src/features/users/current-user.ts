import "server-only";

import { cookies } from "next/headers";
import { cache } from "react";

import { getJson } from "@/lib/api";

export type User = {
  id: string;
  name: string;
  role: "QUALITY_ENGINEER" | "PRODUCTION_SUPERVISOR";
};

export const USER_COOKIE = "demo_user_id";

export const isEngineer = (user: User) => user.role === "QUALITY_ENGINEER";

export const getUsers = () => getJson<User[]>("/users");

/**
 * The demo users and the chosen one, which is an engineer until someone switches.
 * This only decides what to show. The API checks the role again on every request.
 * `cache` shares the result between the header and the page within one request.
 */
export const getUserSelection = cache(async () => {
  const chosenId = (await cookies()).get(USER_COOKIE)?.value;
  const users = await getUsers();
  const currentUser = users.find((user) => user.id === chosenId) ?? users.find(isEngineer);
  if (!currentUser) {
    throw new Error("No demo users found. Run the backend seed script.");
  }
  return { users, currentUser };
});
