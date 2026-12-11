/**
 * Keyboard guard of the assistant panel (a safety requirement).
 *
 * While the panel is open, no dashboard shortcut fires and Escape closes the panel: people press
 * Escape to close a window, so it must not also cut the track power. The dashboard binds letters,
 * digits, Tab and the arrows to trains and test mode, and a sentence typed into the chat must never
 * reach them. Collapsed, the keyboard is untouched, Escape as emergency stop included.
 *
 * The guard is consulted from a capture-phase `keydown` listener on `window`, which runs before
 * every dashboard handler. A key held down repeats: the press that closes the panel starts a run of
 * repeats that arrive after the panel is gone, and they must not reach the stop either. They are
 * recognised by `event.repeat` and swallowed until a fresh press (repeat false) arrives, so a lost
 * key release can never leave the emergency stop disabled.
 *
 * @returns {{
 *   setOpen: function(boolean): void,
 *   isOpen: function(): boolean,
 *   onKeyDown: function({key: string, target: EventTarget|null, repeat?: boolean, isTrusted?: boolean},
 *                       {contains: function(EventTarget|null): boolean}|null): {block: boolean, close: boolean},
 * }} `onKeyDown` says whether the event must not reach the dashboard (`block`) and whether the
 *   panel must close (`close`). Keys typed inside the widget are not blocked here: the widget
 *   stops them at its own root, so its input still receives them.
 */
export function createKeyGuard() {
  let open = false;
  let escapeHeld = false;

  const pass = { block: false, close: false };

  return {
    setOpen(value) {
      open = value;
      if (value) escapeHeld = false;
    },

    isOpen: () => open,

    /**
     * Whether a key that reached the widget's root must stop there. Only while the panel is open:
     * collapsed, the focus can sit on the round button (it stays there after Escape closes the
     * panel) and its keys, Escape first, must keep reaching the emergency stop.
     */
    stopsKeysAtRoot: () => open,

    onKeyDown(event, widgetEl) {
      // The dashboard's own Test button dispatches a synthetic 'T'; clicking it must keep working.
      if (event.isTrusted === false) return pass;

      if (event.key === 'Escape') {
        if (open) {
          open = false;
          escapeHeld = true;
          return { block: true, close: true };
        }
        if (escapeHeld && event.repeat) return { block: true, close: false };
        escapeHeld = false;
        return pass;
      }

      if (!open) return pass;
      return { block: !(widgetEl && widgetEl.contains(event.target)), close: false };
    },
  };
}
