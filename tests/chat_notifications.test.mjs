import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import vm from 'node:vm';

const source = await readFile(new URL('../panel/chat_page.py', import.meta.url), 'utf8');

function runSection(sandbox, start, end) {
  const from = source.indexOf(start);
  const to = source.indexOf(end, from + start.length);
  assert.ok(from >= 0 && to > from);
  vm.createContext(sandbox);
  vm.runInContext(source.slice(from, to), sandbox);
}

test('an SSE heartbeat after a panel restart resets the cursor and keeps fallback polling', () => {
  const listeners = new Map();
  const polls = new Map();
  const state = {eventId: 99, eventFailures: 0, selected: null, eventSource: null, pollTimer: null};
  const box = {
    state,
    document: {hidden: false},
    apiBase: '/mock',
    loadChats: async () => {},
    setRealtimeStatus() {},
    setTimeout() {},
    setInterval(callback) { polls.set(1, callback); return 1; },
    clearInterval(id) { polls.delete(id); },
    EventSource: class {
      addEventListener(type, callback) { listeners.set(type, callback); }
      close() {}
    },
  };
  runSection(box, '  function startPolling', '  function setUnreadOnly');
  box.startPolling();
  box.connectEvents();
  state.eventSource.onopen();
  listeners.get('heartbeat')({lastEventId: '0', data: '{"event_id":0}'});
  assert.equal(state.eventId, 0);
  assert.equal(polls.size, 1);
});

test('the unread filter leaves later pages accessible when the current page is empty', () => {
  const list = {children: [], replaceChildren(...children) { this.children = children; }};
  const element = (tag, className, text) => ({
    tag, className, text, children: [],
    addEventListener() {}, append(...children) { this.children.push(...children); },
  });
  const box = {
    state: {chats: [], unreadOnly: true, chatHasMore: true},
    $: () => list, element, loadChats() {},
  };
  runSection(box, '  function renderChats', '  function setComposerButtons');
  box.renderChats(true);
  assert.ok(list.children.some(node => node.className === 'list-loader'));
});

test('refreshing the expanded unread list uses offsets across an empty filtered page', async () => {
  const offsets = [];
  const box = {
    state: {chatLoadedLimit: 130, chats: [], unreadOnly: true, selected: null},
    URLSearchParams, location: {search: ''}, $: () => ({value: ''}), apiBase: '/mock',
    renderChats() {}, renderListError(error) { throw new Error(error); },
    async request(url) {
      const offset = Number(new URLSearchParams(url.split('?')[1]).get('offset'));
      offsets.push(offset);
      return offset === 0
        ? {items: [], next_offset: 100, has_more: true}
        : {items: [{chat_ref: 'later-unread', unread_count: 1}], next_offset: 130, has_more: false};
    },
  };
  runSection(box, '  async function loadChats', '  function setActiveChat');
  await box.loadChats({preserveLoaded: true});
  assert.deepEqual(offsets, [0, 100]);
  assert.equal(box.state.chats[0]?.chat_ref, 'later-unread');
});

test('an initial chat list is quiet and a newly observed incoming message only alerts once', async () => {
  let items = [{chat_ref: 'chat-1', unread_count: 1, last_incoming_ref: 'old', timestamp: 10}];
  const toasts = [];
  const box = {
    state: {chats: [], chatLoadedLimit: 30, unreadOnly: false, selected: null},
    document: {hidden: false}, location: {search: ''},
    $: () => ({value: ''}), URLSearchParams, apiBase: '/mock',
    request: async () => ({items, next_offset: items.length, has_more: false}),
    renderChats() {}, renderConversationIdentity() {}, renderListError(error) { throw new Error(error); },
    toast(message) { toasts.push(message); }, displayName: () => '客户',
  };
  runSection(box, '  async function loadChats', '  function setActiveChat');
  await box.loadChats();
  assert.deepEqual(toasts, []);
  items = [{...items[0], last_incoming_ref: 'new', unread_count: 2}];
  await box.loadChats({preserveLoaded: true, notifyIncoming: true});
  await box.loadChats({preserveLoaded: true, notifyIncoming: true});
  assert.equal(toasts.length, 1);
  assert.match(toasts[0], /新消息/);
});

test('one SSE response can deliver multiple new messages without ACK or polling duplicates', () => {
  const toasts = [];
  const listeners = new Map();
  const reconnects = [];
  const chat = {chat_ref: 'chat-1', name: '客户', unread_count: 1, last_incoming_ref: 'previous'};
  let closed = false;
  const box = {
    state: {eventId: -1, chats: [chat], selected: null},
    apiBase: '/mock', document: {hidden: false},
    loadChats: async () => {},
    setRealtimeStatus() {}, markSuggestionStale() {},
    setInterval: () => 1, setTimeout: callback => reconnects.push(callback),
    toast: message => toasts.push(message), displayName: item => item.name,
    EventSource: class {
      constructor(url) { assert.match(url, /after=-1$/); }
      addEventListener(type, callback) { listeners.set(type, callback); }
      close() { closed = true; }
    },
  };
  runSection(box, '  function rememberIncoming', '  function setActiveChat');
  runSection(box, '  function startPolling', '  function setUnreadOnly');
  box.observeChatIncoming([chat], false);
  box.connectEvents();
  const send = (id, fields) => listeners.get('message')({
    lastEventId: String(id), data: JSON.stringify({chat_ref: chat.chat_ref, type: 'message', ...fields}),
  });
  send(10, {incoming_ref: 'new-1'});
  send(11, {event: 'message.ack'});
  send(12, {incoming_ref: 'new-2'});
  send(13, {incoming_ref: 'new-2'});
  box.observeChatIncoming([{...chat, last_incoming_ref: 'new-2'}], true);
  assert.equal(closed, false);
  assert.equal(toasts.length, 2);
  assert.equal(box.state.eventId, 13);
  box.state.eventSource.onerror();
  assert.equal(closed, true);
  assert.equal(reconnects.length, 1);
});

test('only an actually loaded, visible conversation at the latest position sends a read watermark', async () => {
  const state = {
    selected: {chat_ref: 'chat-1'}, messages: [], messageCache: new Map(),
    messageRequestId: 0, messageOffset: 0, messageHasMore: false,
  };
  const document = {hidden: true, querySelector() { return null; }};
  const area = {scrollHeight: 1000, clientHeight: 300, scrollTop: 100};
  const acknowledged = [];
  let mobile = false;
  let opened = true;
  let through = 12;
  const box = {
    state, document, URLSearchParams, AbortController, apiBase: '/mock',
    matchMedia: () => ({matches: mobile}),
    $: id => id === 'app' ? {classList: {contains: () => opened}} : area,
    async request(url, options) {
      if (url.endsWith('/read')) {
        acknowledged.push({...options.json});
        return {ok: true};
      }
      return {items: [{message_ref: String(through), timestamp: through, body: 'hello'}], read_through: through};
    },
    requestAnimationFrame: callback => callback(),
    setTakeover() {}, renderMessages() {}, setMessageLoading() {}, renderMessageSkeleton() {},
    loadChats: async () => {}, loadFollowUps: async () => {}, loadCachedTranslations: async () => {},
    renderMessageError(error) { throw new Error(error); }, toast(error) { throw new Error(error); },
  };
  runSection(box, '  function isMessageNearBottom', '  function messageNodeKey');
  box.ensureMessageScrollTracking = () => {};
  box.setMessageScrollTop = value => { area.scrollTop = value; };
  box.scrollToBottom = () => { area.scrollTop = 700; box.acknowledgeLoadedMessages?.(); };
  vm.runInContext('let messageScrollGeneration = 0; let messageFollowLatest = true;', box);
  await box.loadMessages();
  assert.deepEqual(acknowledged, []);
  document.hidden = false;
  await box.loadMessages();
  assert.deepEqual(acknowledged, []);
  area.scrollTop = 700;
  mobile = true;
  opened = false;
  await box.loadMessages();
  assert.deepEqual(acknowledged, []);
  opened = true;
  through = 13;
  await box.loadMessages();
  assert.deepEqual(acknowledged, [{chat_ref: 'chat-1', read_through: 13}]);
});

test('cross-account event alerts preserve the current chat and identify the source session', () => {
  assert.match(source, /globalEventSource/);
  assert.match(source, /other account|其他账号|sessionUnread|unread_count/);
  assert.match(source, new RegExp('globalEventSource[\\s\\S]*api/events\\?after='));
  assert.match(source, /function switchSession/);
});
