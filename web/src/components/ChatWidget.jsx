import { useCallback, useEffect, useRef, useState } from 'react';
import { askAssistant, checkHealth, MAX_QUESTION_LENGTH } from '../utils/chatClient';
import { createKeyGuard } from '../utils/chatKeyGuard';

// Base URL of the chat service, from web/.env.local (never a tracked file: the repo is public).
// Without it the widget renders nothing and the dashboard looks as it did before.
const CHAT_URL = (import.meta.env.VITE_CHAT_URL || '').trim().replace(/\/+$/, '');

const HEALTH_INTERVAL_MS = 30000;
const HINT_VISIBLE_MS = 6000;

function OffHint() {
  return (
    <>
      Assistant off: run <code className="font-mono">z21-search start</code>
    </>
  );
}

function Message({ message }) {
  if (message.role === 'user') {
    return (
      <div className="self-end max-w-[85%] rounded-lg bg-signal-amber/15 border border-signal-amber/40 px-3 py-2 text-sm text-gray-100 whitespace-pre-wrap break-words">
        {message.text}
      </div>
    );
  }
  if (message.role === 'error') {
    return (
      <div className="self-start max-w-[90%] rounded-lg border border-signal-red/60 bg-signal-red/10 px-3 py-2 text-sm text-gray-100 whitespace-pre-wrap break-words">
        {message.text}
      </div>
    );
  }
  return (
    <div className="self-start max-w-[90%] rounded-lg bg-control-grey px-3 py-2 text-sm text-gray-100 break-words">
      {/* Plain text only: the answer is never rendered as HTML */}
      <div className="whitespace-pre-wrap">{message.text}</div>
      {message.sources.length > 0 && (
        <ul className="mt-2 space-y-0.5 border-t border-white/10 pt-2 text-xs text-gray-400">
          {message.sources.map((source, index) => (
            <li key={index}>
              <span className="text-gray-200">{source.title}</span>
              {source.detail && <span>, {source.detail}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function ChatPanel({ baseUrl }) {
  const [open, setOpen] = useState(false);
  const [ready, setReady] = useState(false);
  const [hint, setHint] = useState(false);
  const [messages, setMessages] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [input, setInput] = useState('');
  const [pending, setPending] = useState(false);

  // Keyboard policy (see chatKeyGuard.js): kept outside React state so it is current on the very
  // keydown that closes the panel.
  const [guard] = useState(createKeyGuard);

  const rootRef = useRef(null);
  const buttonRef = useRef(null);
  const inputRef = useRef(null);
  const listRef = useRef(null);
  const aliveRef = useRef(true);
  const pendingRef = useRef(false);
  const hintTimerRef = useRef(null);

  const refreshHealth = useCallback(async () => {
    const ok = await checkHealth(baseUrl);
    if (aliveRef.current) setReady(ok);
  }, [baseUrl]);

  // Health: on load, every 30 s while the tab is visible, and when the tab comes back.
  useEffect(() => {
    aliveRef.current = true;
    refreshHealth();
    const tick = () => {
      if (document.visibilityState === 'visible') refreshHealth();
    };
    const id = setInterval(tick, HEALTH_INTERVAL_MS);
    document.addEventListener('visibilitychange', tick);
    return () => {
      aliveRef.current = false;
      clearInterval(id);
      clearTimeout(hintTimerRef.current);
      document.removeEventListener('visibilitychange', tick);
    };
  }, [refreshHealth]);

  const changeOpen = useCallback((value) => {
    guard.setOpen(value);
    setOpen(value);
  }, [guard]);

  // While the panel is open no dashboard shortcut fires and Escape closes the panel instead of
  // cutting the track power; the repeats of a held Escape are swallowed after it closes.
  useEffect(() => {
    const onKeyDown = (event) => {
      const verdict = guard.onKeyDown(event, rootRef.current);
      if (verdict.block) event.stopImmediatePropagation();
      if (verdict.close) {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKeyDown, true);
    return () => window.removeEventListener('keydown', onKeyDown, true);
  }, [guard]);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  useEffect(() => {
    const list = listRef.current;
    if (list) list.scrollTop = list.scrollHeight;
  }, [messages, pending, open]);

  const toggle = () => {
    if (open) {
      changeOpen(false);
    } else if (ready) {
      changeOpen(true);
    } else {
      // Off: say why. A tap has no hover, so the hint is also shown on click.
      setHint(true);
      clearTimeout(hintTimerRef.current);
      hintTimerRef.current = setTimeout(() => setHint(false), HINT_VISIBLE_MS);
    }
  };

  const send = async () => {
    const question = input.trim();
    if (!question || !ready || pendingRef.current) return;
    pendingRef.current = true;
    setPending(true);
    setMessages((prev) => [...prev, { role: 'user', text: question }]);
    setInput('');
    try {
      const reply = await askAssistant(baseUrl, question, conversationId);
      if (!aliveRef.current) return;
      setConversationId(reply.conversationId);
      setMessages((prev) => [...prev, { role: 'assistant', text: reply.answer, sources: reply.sources }]);
    } catch (err) {
      if (!aliveRef.current) return;
      setMessages((prev) => [...prev, { role: 'error', text: err.message }]);
      setInput((current) => current || question); // keep the question for a retry
      refreshHealth();
    } finally {
      pendingRef.current = false;
      if (aliveRef.current) setPending(false);
    }
  };

  const onInputKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      send();
    }
  };

  // Keys typed inside the widget stop here, so they never reach the window listeners of the
  // dashboard, but only while the panel is open: the focus stays on the round button after Escape
  // closes the panel, and the next Escape must reach the emergency stop.
  // Escape never gets this far while open: the guard above has already closed the panel.
  const onRootKeyDown = (event) => {
    if (guard.stopsKeysAtRoot()) event.stopPropagation();
  };

  const canSend = ready && !pending && input.trim().length > 0;

  return (
    <div
      ref={rootRef}
      onKeyDown={onRootKeyDown}
      className="fixed z-40 flex flex-col items-end gap-3 pointer-events-none font-body"
      style={{
        right: 'max(0.75rem, env(safe-area-inset-right))',
        bottom: 'max(0.75rem, env(safe-area-inset-bottom))',
      }}
    >
      {open && (
        <section
          role="dialog"
          aria-label="Assistant"
          className="pointer-events-auto flex h-[32rem] max-h-[calc(100dvh-9rem)] w-[calc(100vw-1.5rem)] flex-col overflow-hidden rounded-lg border-2 border-control-grey bg-control-dark shadow-2xl sm:w-96"
        >
          <header className="flex items-center justify-between border-b border-control-grey px-3 py-2">
            <h2 className="font-display text-sm font-semibold text-gray-100">Assistant</h2>
            <button
              type="button"
              onClick={() => changeOpen(false)}
              aria-label="Collapse assistant"
              className="flex h-8 w-8 items-center justify-center rounded text-gray-400 md:hover:text-white"
            >
              <i className="fa-solid fa-xmark" />
            </button>
          </header>

          <div ref={listRef} className="flex flex-1 flex-col gap-2 overflow-y-auto px-3 py-3" aria-live="polite">
            {messages.length === 0 && (
              <p className="text-sm text-gray-400">
                Ask about CVs, decoders, the manuals or the notes on a locomotive. It only reads: it cannot drive a
                train or change a setting.
              </p>
            )}
            {messages.map((message, index) => (
              <Message key={index} message={message} />
            ))}
            {pending && (
              <div className="self-start flex items-center gap-2 text-sm text-gray-400">
                <i className="fa-solid fa-circle-notch fa-spin" />
                Searching the documents...
              </div>
            )}
          </div>

          <div className="border-t border-control-grey p-2">
            {!ready && (
              <p className="mb-2 text-xs text-signal-amber">
                <OffHint />
              </p>
            )}
            <div className="flex items-end gap-2">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={onInputKeyDown}
                maxLength={MAX_QUESTION_LENGTH}
                rows={2}
                placeholder="Ask a question"
                aria-label="Question"
                className="min-h-[2.75rem] flex-1 resize-none rounded border border-control-grey bg-control-black px-2 py-1.5 text-sm [@media(pointer:coarse)]:text-base text-gray-100 placeholder-gray-500 focus:border-signal-amber focus:outline-none"
              />
              <button
                type="button"
                onClick={send}
                disabled={!canSend}
                aria-label="Send question"
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded bg-signal-amber text-black disabled:cursor-not-allowed disabled:opacity-40"
              >
                <i className="fa-solid fa-paper-plane" />
              </button>
            </div>
          </div>
        </section>
      )}

      {!ready && hint && !open && (
        <div role="status" className="pointer-events-auto max-w-[16rem] rounded border border-control-grey bg-control-dark px-3 py-2 text-xs text-gray-200 shadow-lg">
          <OffHint />
        </div>
      )}

      <button
        ref={buttonRef}
        type="button"
        onClick={toggle}
        aria-expanded={open}
        aria-label={open ? 'Collapse assistant' : ready ? 'Open assistant' : 'Assistant off'}
        title={ready ? 'Assistant' : 'Assistant off: run z21-search start'}
        className={`pointer-events-auto flex h-12 w-12 items-center justify-center rounded-full border-2 shadow-lg transition-colors ${
          ready
            ? 'border-signal-amber bg-signal-amber text-black md:hover:bg-signal-amber-light'
            : 'border-control-grey bg-control-grey text-gray-500'
        }`}
      >
        <i className="fa-solid fa-comments text-lg" />
      </button>
    </div>
  );
}

/**
 * Floating assistant for the dashboard: a button at the bottom right opens a chat panel.
 * Renders nothing when VITE_CHAT_URL is not set.
 */
export default function ChatWidget() {
  return CHAT_URL ? <ChatPanel baseUrl={CHAT_URL} /> : null;
}
