const TIME_FORMAT = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeStyle: "medium",
});

// The API answers in UTC, people read the time of their own timezone.
export const formatEventTime = (iso: string) =>
  TIME_FORMAT.format(new Date(iso));

const TYPE_LABELS: Record<string, string> = {
  motion: "Motion",
  cat: "Cat",
};

export const eventLabel = (type: string) => TYPE_LABELS[type] ?? type;
