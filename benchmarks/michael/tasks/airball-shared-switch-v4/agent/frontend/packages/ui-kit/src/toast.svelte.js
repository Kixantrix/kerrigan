// Shared toast queue. Call toast('Saved', { kind: 'ok' }) from anywhere; render <Toaster /> once per app.
let nextId = 1;

export const toasts = $state([]);

export function dismiss(id) {
  const index = toasts.findIndex((t) => t.id === id);
  if (index >= 0) toasts.splice(index, 1);
}

/** kind: info | ok | warn | rec. A `ms` of 0 keeps the toast until dismissed. */
export function toast(message, { kind = 'info', ms = 5000 } = {}) {
  const id = nextId++;
  toasts.push({ id, message, kind });
  if (ms > 0) setTimeout(() => dismiss(id), ms);
  return id;
}
