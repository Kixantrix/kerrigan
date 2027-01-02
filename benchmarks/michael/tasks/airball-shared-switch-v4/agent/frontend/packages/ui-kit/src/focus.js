// D-pad / keyboard focus manager. Arrow keys move focus spatially between focusable elements inside a root;
// Enter/Space activate through the browser's native behaviour; Back (Escape, Backspace outside a text field,
// and the TV remote codes) calls `onBack`. Focus is always visible after a key press (data-input="key").

export const FOCUSABLE =
  'a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"]), [data-focusable]';

const BACK_KEYS = new Set(['Escape', 'GoBack', 'BrowserBack', 'XF86Back']);
const BACK_CODES = new Set([461, 10009]); // LG webOS, Samsung Tizen
const DIRECTIONS = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' };

/**
 * Pick the best next rect in `direction` (rects are {left, top, right, bottom}).
 * Candidates must lie in the direction half-plane; score = primary distance + 2 x cross-axis offset,
 * so a nearby element in line wins over a far one that is slightly closer in a straight line.
 */
export function pickNext(current, candidates, direction) {
  let best = null;
  let bestScore = Infinity;
  const cx = (current.left + current.right) / 2;
  const cy = (current.top + current.bottom) / 2;
  for (const candidate of candidates) {
    if (candidate === current) continue;
    const r = candidate.rect ?? candidate;
    const x = (r.left + r.right) / 2;
    const y = (r.top + r.bottom) / 2;
    let primary;
    let cross;
    if (direction === 'right') {
      if (r.left < current.right - 1 && x <= cx) continue;
      primary = Math.max(0, r.left - current.right);
      cross = overlapGap(current.top, current.bottom, r.top, r.bottom, cy, y);
    } else if (direction === 'left') {
      if (r.right > current.left + 1 && x >= cx) continue;
      primary = Math.max(0, current.left - r.right);
      cross = overlapGap(current.top, current.bottom, r.top, r.bottom, cy, y);
    } else if (direction === 'down') {
      if (r.top < current.bottom - 1 && y <= cy) continue;
      primary = Math.max(0, r.top - current.bottom);
      cross = overlapGap(current.left, current.right, r.left, r.right, cx, x);
    } else {
      if (r.bottom > current.top + 1 && y >= cy) continue;
      primary = Math.max(0, current.top - r.bottom);
      cross = overlapGap(current.left, current.right, r.left, r.right, cx, x);
    }
    const score = primary + 2 * cross;
    if (score < bestScore) {
      bestScore = score;
      best = candidate;
    }
  }
  return best;
}

// Zero when the spans overlap, else the centre-to-centre offset.
function overlapGap(aStart, aEnd, bStart, bEnd, aCentre, bCentre) {
  return aStart < bEnd && bStart < aEnd ? 0 : Math.abs(aCentre - bCentre);
}

function visible(el) {
  if (el.disabled || el.getAttribute('aria-hidden') === 'true' || el.closest('[inert]')) return false;
  const rect = el.getBoundingClientRect();
  return rect.width > 0 && rect.height > 0;
}

function isTextField(el) {
  return el instanceof HTMLTextAreaElement
    || (el instanceof HTMLInputElement && !['button', 'checkbox', 'radio', 'submit', 'reset'].includes(el.type))
    || el?.isContentEditable === true;
}

/** Attach to `root` (default document body). Returns {focusFirst, destroy}. */
export function createFocusManager({ root = document.body, onBack, autofocus = true } = {}) {
  const doc = root.ownerDocument;

  const items = () => [...root.querySelectorAll(FOCUSABLE)].filter(visible);

  function focusFirst() {
    const list = items();
    const preferred = list.find((el) => el.hasAttribute('data-autofocus')) ?? list[0];
    preferred?.focus({ preventScroll: false });
    return preferred ?? null;
  }

  function onKeyDown(event) {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
    const active = doc.activeElement;
    const direction = DIRECTIONS[event.key];
    const wantsBack = BACK_KEYS.has(event.key) || BACK_CODES.has(event.keyCode)
      || (event.key === 'Backspace' && !isTextField(active));
    if (direction || wantsBack || event.key === 'Enter' || event.key === ' ') {
      doc.documentElement.dataset.input = 'key';
    }
    if (wantsBack) {
      if (onBack) {
        event.preventDefault();
        onBack(event);
      }
      return;
    }
    if (!direction) return;
    // Inside a text field, left/right belong to the caret; up/down leave the field.
    if (isTextField(active) && (direction === 'left' || direction === 'right')) return;
    const list = items();
    if (!active || active === doc.body || !root.contains(active)) {
      event.preventDefault();
      focusFirst();
      return;
    }
    const current = active.getBoundingClientRect();
    const candidates = list.filter((el) => el !== active).map((el) => ({ el, rect: el.getBoundingClientRect() }));
    const next = pickNext(current, candidates, direction);
    if (next) {
      event.preventDefault();
      next.el.focus();
      next.el.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
    }
  }

  const onPointer = () => {
    delete doc.documentElement.dataset.input;
  };

  doc.addEventListener('keydown', onKeyDown);
  doc.addEventListener('pointerdown', onPointer, true);
  if (autofocus) queueMicrotask(focusFirst);

  return {
    focusFirst,
    destroy() {
      doc.removeEventListener('keydown', onKeyDown);
      doc.removeEventListener('pointerdown', onPointer, true);
    },
  };
}
