"use client";

import { useSyncExternalStore } from "react";

const format = (value: string, options?: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    ...options,
  }).format(new Date(value));

const subscribe = () => () => {};

/** A time in the user's own time zone. Only the browser knows it, so the server sends UTC first. */
export function LocalTime({ value }: { value: string }) {
  const text = useSyncExternalStore(
    subscribe,
    () => format(value),
    () => format(value, { timeZone: "UTC", timeZoneName: "short" }),
  );
  return <time dateTime={value}>{text}</time>;
}
