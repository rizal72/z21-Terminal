/**
 * Client of the assistant's chat service: the two endpoints the dashboard may call.
 *
 * The service holds the model key; the widget never sends or needs a credential.
 * Only /health and /chat are reached: never the model gateway, never OpenSearch.
 */

export const MAX_QUESTION_LENGTH = 1000;
export const HEALTH_TIMEOUT_MS = 3000;
export const CHAT_TIMEOUT_MS = 70000;

/** Error with a code from the service ('invalid', 'busy', 'failed', 'timeout') or 'network'. */
export class ChatError extends Error {
  constructor(code, message) {
    super(message);
    this.name = 'ChatError';
    this.code = code;
  }
}

function withTimeout(ms) {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), ms);
  return { signal: controller.signal, done: () => clearTimeout(id) };
}

/**
 * Whether the assistant can answer.
 *
 * @param {string} baseUrl Service base URL, no trailing slash.
 * @param {typeof fetch} [fetchImpl] Replaceable for tests.
 * @returns {Promise<boolean>} True only for HTTP 200 with {"ready": true} within 3 seconds.
 */
export async function checkHealth(baseUrl, fetchImpl = fetch) {
  const timer = withTimeout(HEALTH_TIMEOUT_MS);
  try {
    const res = await fetchImpl(`${baseUrl}/health`, { signal: timer.signal, cache: 'no-store' });
    if (res.status !== 200) return false;
    const body = await res.json();
    return body?.ready === true;
  } catch {
    return false;
  } finally {
    timer.done();
  }
}

function normalizeSource(source) {
  if (typeof source === 'string') return { title: source, detail: '' };
  if (source && typeof source === 'object' && typeof source.title === 'string') {
    return { title: source.title, detail: typeof source.detail === 'string' ? source.detail : '' };
  }
  return null;
}

/**
 * Ask one question.
 *
 * @param {string} baseUrl Service base URL, no trailing slash.
 * @param {string} question 1 to 1000 characters.
 * @param {string|null} conversationId Null for the first question, then the value returned.
 * @param {typeof fetch} [fetchImpl] Replaceable for tests.
 * @returns {Promise<{conversationId: string|null, answer: string, sources: Array<{title: string, detail: string}>}>}
 * @throws {ChatError} With a message ready to show.
 */
export async function askAssistant(baseUrl, question, conversationId, fetchImpl = fetch) {
  const timer = withTimeout(CHAT_TIMEOUT_MS);
  try {
    const res = await fetchImpl(`${baseUrl}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, conversation_id: conversationId ?? null }),
      signal: timer.signal,
    });
    const body = await res.json().catch((err) => {
      if (err?.name === 'AbortError') throw err;
      return null;
    });

    if (res.ok) {
      if (typeof body?.answer !== 'string') {
        throw new ChatError('failed', 'The assistant sent an answer that could not be read.');
      }
      return {
        conversationId: typeof body.conversation_id === 'string' ? body.conversation_id : conversationId ?? null,
        answer: body.answer,
        sources: (Array.isArray(body.sources) ? body.sources : []).map(normalizeSource).filter(Boolean),
      };
    }

    const error = body?.error;
    throw new ChatError(
      typeof error?.code === 'string' ? error.code : 'failed',
      typeof error?.message === 'string' ? error.message : `The assistant answered with status ${res.status}.`,
    );
  } catch (err) {
    if (err instanceof ChatError) throw err;
    if (err?.name === 'AbortError') {
      throw new ChatError('timeout', 'No answer within 70 seconds. Try again.');
    }
    throw new ChatError('network', 'The assistant cannot be reached.');
  } finally {
    timer.done();
  }
}
