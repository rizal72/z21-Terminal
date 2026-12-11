// Offline check of the assistant widget's logic: the keyboard guard and the chat client.
// Run: node test/check_chat_widget.mjs   (no browser, no network, no service needed)
import assert from 'node:assert/strict';
import { createKeyGuard } from '../web/src/utils/chatKeyGuard.js';
import { askAssistant, checkHealth, ChatError } from '../web/src/utils/chatClient.js';

let failures = 0;
const check = async (name, fn) => {
  try {
    await fn();
    console.log(`ok   ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`FAIL ${name}\n     ${err.message}`);
  }
};

// --- keyboard guard -------------------------------------------------------
const inside = {};
const outside = {};
const widget = { contains: (node) => node === inside };
const key = (k, extra = {}) => ({ key: k, target: outside, isTrusted: true, repeat: false, ...extra });
const PASS = { block: false, close: false };
const openGuard = () => {
  const guard = createKeyGuard();
  guard.setOpen(true);
  return guard;
};

await check('collapsed: every key passes, Escape included, held or not', () => {
  const guard = createKeyGuard();
  for (const k of ['t', 'T', 'p', 'd', 'e', 'v', 'a', 'r', 'Tab', '1', '0', '\\', 'ArrowLeft', 'Escape']) {
    assert.deepEqual(guard.onKeyDown(key(k), widget), PASS, k);
  }
  assert.deepEqual(guard.onKeyDown(key('Escape', { repeat: true }), widget), PASS);
});

await check('open: every dashboard key from outside the widget is blocked', () => {
  const guard = openGuard();
  for (const k of ['t', 'T', 'p', 'd', 'e', 'v', 'a', 'r', 'Tab', '1', '5', '0', '\\', '|', 'ArrowLeft', 'ArrowRight', ' ']) {
    assert.deepEqual(guard.onKeyDown(key(k), widget), { block: true, close: false }, k);
  }
  assert.equal(guard.isOpen(), true);
});

await check('open: keys inside the widget are left to the widget, which stops them at its root', () => {
  const guard = openGuard();
  assert.deepEqual(guard.onKeyDown(key('a', { target: inside }), widget), PASS);
});

await check('open: Escape closes the panel and never reaches the dashboard, in the input or outside', () => {
  for (const target of [outside, inside]) {
    const guard = openGuard();
    assert.deepEqual(guard.onKeyDown(key('Escape', { target }), widget), { block: true, close: true });
    assert.equal(guard.isOpen(), false);
  }
});

await check('a held Escape: its repeats after the panel closed are swallowed too', () => {
  const guard = openGuard();
  assert.deepEqual(guard.onKeyDown(key('Escape'), widget), { block: true, close: true });
  for (let i = 0; i < 30; i += 1) {
    assert.deepEqual(guard.onKeyDown(key('Escape', { repeat: true }), widget), { block: true, close: false });
  }
});

await check('after the release, a fresh Escape is the emergency stop again', () => {
  const guard = openGuard();
  guard.onKeyDown(key('Escape'), widget);
  guard.onKeyDown(key('Escape', { repeat: true }), widget);
  assert.deepEqual(guard.onKeyDown(key('Escape'), widget), PASS); // new press, no key release seen
  assert.deepEqual(guard.onKeyDown(key('Escape'), widget), PASS);
});

await check('reopening the panel clears a pending hold', () => {
  const guard = openGuard();
  guard.onKeyDown(key('Escape'), widget);
  guard.setOpen(true);
  assert.deepEqual(guard.onKeyDown(key('Escape', { repeat: true }), widget), { block: true, close: true });
});

await check('keys other than Escape pass once the panel is closed', () => {
  const guard = openGuard();
  guard.onKeyDown(key('Escape'), widget);
  assert.deepEqual(guard.onKeyDown(key('1'), widget), PASS);
  assert.deepEqual(guard.onKeyDown(key('Tab'), widget), PASS);
});

await check('keys stop at the widget root only while the panel is open', () => {
  const guard = createKeyGuard();
  assert.equal(guard.stopsKeysAtRoot(), false); // collapsed: the round button may hold the focus
  guard.setOpen(true);
  assert.equal(guard.stopsKeysAtRoot(), true);
});

await check('Escape closes the panel, then the second Escape on the round button reaches the stop', () => {
  const guard = openGuard();
  const onButton = key('Escape', { target: inside });
  assert.deepEqual(guard.onKeyDown(onButton, widget), { block: true, close: true });
  assert.equal(guard.stopsKeysAtRoot(), false); // the root no longer swallows keys
  assert.deepEqual(guard.onKeyDown(onButton, widget), PASS); // fresh press: window handlers get it
  assert.deepEqual(guard.onKeyDown(key('1', { target: inside }), widget), PASS);
});

await check('the dashboard Test button synthetic key still works, panel open or not', () => {
  assert.deepEqual(openGuard().onKeyDown(key('T', { isTrusted: false }), widget), PASS);
  assert.deepEqual(createKeyGuard().onKeyDown(key('T', { isTrusted: false }), widget), PASS);
});

await check('open with no widget element: every non-Escape key is blocked', () => {
  assert.deepEqual(openGuard().onKeyDown(key('1'), null), { block: true, close: false });
});

// --- chat client ----------------------------------------------------------
const reply = (status, body, { raw } = {}) => async () => ({
  status,
  ok: status >= 200 && status < 300,
  json: async () => {
    if (raw) throw new SyntaxError('bad json');
    return body;
  },
});

await check('health: 200 with ready true is on, everything else is off', async () => {
  assert.equal(await checkHealth('http://x', reply(200, { ready: true })), true);
  assert.equal(await checkHealth('http://x', reply(200, { ready: false })), false);
  assert.equal(await checkHealth('http://x', reply(503, { ready: true })), false);
  assert.equal(await checkHealth('http://x', async () => { throw new TypeError('network'); }), false);
});

await check('health: no reply within 3 seconds is off', async () => {
  const hang = (_url, { signal }) =>
    new Promise((_resolve, reject) => signal.addEventListener('abort', () => reject(Object.assign(new Error('x'), { name: 'AbortError' }))));
  const started = Date.now();
  assert.equal(await checkHealth('http://x', hang), false);
  assert.ok(Date.now() - started < 4000);
});

await check('chat: sends question and conversation id, returns answer and sources', async () => {
  let sent;
  const fetchImpl = async (url, init) => {
    sent = { url, init };
    return reply(200, {
      conversation_id: 'abc',
      answer: 'CV 5.',
      sources: [{ title: 'Manual', detail: 'p. 46' }, 'plain', { nope: 1 }],
    })();
  };
  const out = await askAssistant('http://x', 'Which CV?', null, fetchImpl);
  assert.equal(sent.url, 'http://x/chat');
  assert.equal(sent.init.method, 'POST');
  assert.deepEqual(JSON.parse(sent.init.body), { question: 'Which CV?', conversation_id: null });
  assert.equal(sent.init.headers.Authorization, undefined);
  assert.equal(out.conversationId, 'abc');
  assert.equal(out.answer, 'CV 5.');
  assert.deepEqual(out.sources, [{ title: 'Manual', detail: 'p. 46' }, { title: 'plain', detail: '' }]);
  const second = await askAssistant('http://x', 'and the minimum?', 'abc', fetchImpl);
  assert.deepEqual(JSON.parse(sent.init.body), { question: 'and the minimum?', conversation_id: 'abc' });
  assert.equal(second.conversationId, 'abc');
});

await check('chat: service errors keep their message and code', async () => {
  for (const [status, code] of [[400, 'invalid'], [429, 'busy'], [502, 'failed'], [504, 'timeout']]) {
    await assert.rejects(
      askAssistant('http://x', 'q', null, reply(status, { error: { code, message: `msg ${code}` } })),
      (err) => err instanceof ChatError && err.code === code && err.message === `msg ${code}`,
    );
  }
});

await check('chat: network failure and unreadable bodies give a ready message', async () => {
  await assert.rejects(
    askAssistant('http://x', 'q', null, async () => { throw new TypeError('network'); }),
    (err) => err.code === 'network' && err.message.length > 0,
  );
  await assert.rejects(
    askAssistant('http://x', 'q', null, reply(200, null, { raw: true })),
    (err) => err.code === 'failed',
  );
  await assert.rejects(
    askAssistant('http://x', 'q', null, reply(500, null, { raw: true })),
    (err) => err.code === 'failed' && err.message.includes('500'),
  );
});

if (failures) {
  console.log(`\n${failures} check(s) failed`);
  process.exit(1);
}
console.log('\nall checks passed');
