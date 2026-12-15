import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import vm from 'node:vm';
import { checkInlineScripts } from '../scripts/check_frontend_syntax.mjs';

const appSource = await readFile(new URL('../panel/app.py', import.meta.url), 'utf8');
const productImageSource = await readFile(new URL('../panel/product_image_page.py', import.meta.url), 'utf8');
const marketingSource = await readFile(new URL('../panel/marketing_page.py', import.meta.url), 'utf8');
const chatSource = await readFile(new URL('../panel/chat_page.py', import.meta.url), 'utf8');
const overviewSource = await readFile(new URL('../panel/static/views/overview.js', import.meta.url), 'utf8');
const scripts = [...appSource.matchAll(/<script>\s*([\s\S]*?)\s*<\/script>/g)];


test('product image library exposes roles, variants, catalog CRUD, flags, search, and non-sending diagnostics', () => {
  for (const token of ['productId','variant','allowVisual','allowAuto','reference_role','matchForm','product-image-match-test','productForm','catalogKey','confidenceThreshold','cooldownSeconds','shadowMode']) assert.match(productImageSource, new RegExp(token));
  assert.match(productImageSource, /不会发送 WhatsApp/);
});

test('marketing administration page exposes campaign controls and valid inline JavaScript', () => {
  for (const token of ['campaignForm','allowImageSend','marketing/campaigns','pause','resume','contacts','product_image_global_kill_switch']) assert.match(marketingSource, new RegExp(token));
  assert.doesNotThrow(() => checkInlineScripts(marketingSource, 'panel/marketing_page.py'));
});

test('product image search and match diagnostics wire real browser behavior', async () => {
  const script = productImageSource.match(/<script>\s*([\s\S]*?)\s*<\/script>/)?.[1];
  assert.ok(script, 'expected product image page script');
  const calls = [];
  const nodes = new Map();
  const makeNode = (id) => {
    const node = {
      id, value: '', checked: false, files: [], textContent: '', className: '', children: [],
      listeners: new Map(), classList: { add() {}, remove() {} },
      addEventListener(type, callback) { this.listeners.set(type, callback); },
      replaceChildren(...children) { this.children = children; },
      append(...children) { this.children.push(...children); },
      setAttribute() {},
    };
    nodes.set(id, node);
    return node;
  };
  for (const id of ['tagFilter', 'productSearch', 'assets', 'tagList', 'autoSend', 'dailyLimit', 'confidenceThreshold', 'cooldownSeconds', 'shadowMode', 'matchForm', 'matchImage', 'matchProduct', 'matchNotice', 'uploadNotice', 'settingsNotice', 'newTag', 'catalogItems', 'productForm', 'catalogKey', 'catalogName', 'catalogSku', 'catalogAliases', 'catalogDescription', 'catalogAiImage', 'catalogMarketingImage', 'catalogReset', 'catalogNotice']) makeNode(id);
  const response = (payload) => ({
    ok: true,
    headers: { get: () => 'application/json' },
    json: async () => payload,
    text: async () => JSON.stringify(payload),
  });
  class FakeFormData {
    constructor() { this.fields = new Map(); }
    set(name, value) { this.fields.set(name, value); }
  }
  const fetch = async (url, options = {}) => {
    calls.push({ url, options });
    if (url === '/api/security/csrf') return response({ csrf_token: 'fixture-csrf' });
    if (url.startsWith('/api/product-images?')) return response({ items: [], total: 0 });
    if (url === '/api/product-tags') return response({ items: [] });
    if (url.startsWith('/api/product-image-settings')) return response({ auto_send_enabled: true, daily_limit: 20, product_image_confidence_threshold: 0.85, product_image_cooldown_seconds: 0 });
    if (url.startsWith('/api/product-catalog')) return response({ items: [], total: 0 });
    if (url === '/api/product-image-match-test') return response({ status: 'MATCHED', candidates: [{ asset_id: 'asset-1' }] });
    throw new Error(`unexpected fetch ${url}`);
  };
  const context = vm.createContext({
    console, fetch, Headers, FormData: FakeFormData,
    document: {
      getElementById: (id) => nodes.get(id) || makeNode(id),
      createElement: (tag) => ({ tagName: tag, className: '', textContent: '', children: [], classList: { add() {}, remove() {} }, append(...children) { this.children.push(...children); }, appendChild(child) { this.children.push(child); }, setAttribute() {}, addEventListener() {} }),
      createTextNode: (text) => ({ textContent: text }),
    },
    encodeURIComponent,
  });
  vm.runInContext(script, context);
  await new Promise((resolve) => setTimeout(resolve, 0));

  nodes.get('productSearch').value = 'G5 Plus';
  await nodes.get('productSearch').listeners.get('input')();
  const searchCall = calls.find((item) => item.url.startsWith('/api/product-images?') && item.url.includes('product='));
  assert.ok(searchCall, 'product search must reload the API');
  assert.match(searchCall.url, /product=G5%20Plus/);

  nodes.get('matchProduct').value = 'product-1';
  nodes.get('matchImage').files = [{ name: 'probe.png' }];
  let prevented = false;
  await nodes.get('matchForm').listeners.get('submit')({ preventDefault() { prevented = true; } });
  assert.equal(prevented, true);
  const matchCall = calls.find((item) => item.url === '/api/product-image-match-test');
  assert.ok(matchCall, 'diagnostic submit must call the match endpoint');
  assert.equal(matchCall.options.method, 'POST');
  assert.equal(matchCall.options.body.constructor, FakeFormData);
  assert.equal(matchCall.options.body.fields.get('candidate_product_id'), 'product-1');
  assert.equal(matchCall.options.body.fields.get('image').name, 'probe.png');
  assert.match(nodes.get('matchNotice').textContent, /不会发送 WhatsApp/);
});

test('IPTV shared playback server is labeled, restored, and included in settings saves', () => {
  assert.ok(/<label for="iptvPlaybackServer">播放服务器地址<\/label><input id="iptvPlaybackServer" type="url"/.test(appSource), 'expected a labeled playback server URL input');
  const source = scripts.find(([, body]) => body.includes('function collectIptvSettings()'))?.[1];
  const render = source?.match(/    function renderIptvSettings\(data\) \{[\s\S]*?\n    \}/)?.[0];
  const collect = source?.match(/    function collectIptvSettings\(\) \{[\s\S]*?\n    \}/)?.[0];
  assert.ok(render && collect);
  const nodes = new Map(['iptvPanel','iptvEnabled','iptvPack','iptvDailyLimit','iptvDurationConfirmed',
    'iptvKeyState','iptvKey','clearIptvKey','iptvPlaybackServer'].map(id => [id, {value:'',checked:false}]));
  const context = vm.createContext({$: id => nodes.get(id)});
  vm.runInContext(`let iptvAvailable = false; ${render}\n${collect}`, context);
  context.config = {enabled:true,pack:'all',daily_limit:20,duration_confirmed:true,api_key_configured:true,
    playback_server:'http://playback.example'};
  vm.runInContext('renderIptvSettings(config)', context);
  assert.equal(nodes.get('iptvPlaybackServer').value, 'http://playback.example');
  nodes.get('iptvPlaybackServer').value = ' https://other.example:8443 ';
  const payload = vm.runInContext('collectIptvSettings()', context);
  assert.equal(payload.playback_server, 'https://other.example:8443');
  assert.equal(payload.api_key, '');
  delete context.config.playback_server;
  vm.runInContext('renderIptvSettings(config)', context);
  assert.equal(nodes.get('iptvPlaybackServer').value, '');
});

test('every inline script in panel/app.py has valid JavaScript syntax', () => {
  assert.doesNotThrow(() => checkInlineScripts(appSource), 'all inline scripts should parse');
  assert.ok(scripts.length >= 3, 'expected the panel templates to contain inline scripts');
});

test('administrator save handlers close their forEach and addEventListener calls', () => {
  assert.ok(
    appSource.includes("saveAdmin(button.closest('.admin-row'))));"),
    'administrator save handler should close closest, saveAdmin, addEventListener, and forEach',
  );
});

test('chat management inline JavaScript has valid syntax', () => {
  assert.doesNotThrow(() => checkInlineScripts(chatSource, 'panel/chat_page.py'));
});

test('customer message images expose a protected preview with bounded zoom controls', () => {
  for (const id of ['imagePreviewDialog', 'imagePreviewZoomIn', 'imagePreviewZoomOut', 'imagePreviewReset', 'imagePreviewClose']) {
    assert.match(chatSource, new RegExp(`id="${id}"`));
  }
  assert.match(chatSource, /function openMessageImage\(/);
  assert.match(chatSource, /function closeMessageImage\(/);
  assert.match(chatSource, /message-image/);
  assert.match(chatSource, /\/media\?/);
  assert.match(chatSource, /event\.key==='Escape'/);
  assert.match(chatSource, /pointermove/);
  assert.match(chatSource, /deltaY/);
  assert.match(chatSource, /prefers-reduced-motion:reduce/);
});

test('overview renders per-account customer statistics from the monitoring payload', () => {
  assert.match(overviewSource, /customer_counts/);
  assert.match(overviewSource, /new_today/);
  assert.match(overviewSource, /total/);
});

test('stale QR requests cannot update a newly selected session', async () => {
  const source = scripts.find(([, body]) => body.includes('async function selectSession(name)') && body.includes('async function loadQr()'))?.[1];
  assert.ok(source, 'expected the multi-session inline script');
  const declarations = source
    .replace(/^\s*<!-- SPONSOR_SCRIPT -->\s*$/m, '')
    .slice(0, source.indexOf("$('themeSelect').addEventListener"));
  const qrWrap = {
    _innerHTML: '',
    dataset: {},
    setAttribute(name, value) { this[name] = value; },
    get innerHTML() { return this._innerHTML; },
    set innerHTML(value) { this._innerHTML = value; delete this.child; },
    replaceChildren(...children) { this.child = children[0]; this._innerHTML = ''; },
  };
  const qrImageLayer = { child: undefined, replaceChildren(...children) { this.child = children[0]; } };
  const qrFrosted = { dataset: {}, setAttribute() {}, textContent: '' };
  const pairingCode = { dataset: {}, hidden: true, setAttribute() {}, replaceChildren() {} };
  const elements = new Map([
    ['globalNotice', { textContent: '' }],
    ['logs', { innerHTML: '' }],
    ['qrButton', { disabled: false }],
    ['pairingButton', { disabled: false, setAttribute() {} }],
    ['qrWrap', qrWrap],
    ['qrImageLayer', qrImageLayer],
    ['qrFrosted', qrFrosted],
    ['qrTitle', { textContent: '' }],
    ['qrDetail', { textContent: '' }],
    ['pairingCode', pairingCode],
  ]);
  const deferred = () => {
    let resolve;
    const promise = new Promise((done) => { resolve = done; });
    return { promise, resolve };
  };
  const first = deferred();
  const second = deferred();
  const staleError = deferred();
  const current = deferred();
  const qrResponses = {
    default: [first.promise, staleError.promise],
    sales: [second.promise, current.promise],
  };
  const fetch = (url) => {
    if (url.startsWith('/api/status?')) return new Promise(() => {});
    if (url.includes('/default/qr?')) return qrResponses.default.shift();
    if (url.includes('/sales/qr?')) return qrResponses.sales.shift();
    throw new Error(`unexpected fetch ${url}`);
  };
  class TestURL extends URL {
    static revoked = [];
    static createObjectURL(blob) { return `blob:${blob.id}`; }
    static revokeObjectURL(url) { TestURL.revoked.push(url); }
  }
  const context = vm.createContext({
    console,
    document: {
      createElement: (tag) => tag === 'img' ? { src: '', alt: '', decode: async () => {} } : {},
      getElementById: (id) => elements.get(id) || { addEventListener() {} },
      querySelectorAll: () => [],
    },
    encodeURIComponent,
    fetch,
    Headers,
    AbortController,
    history: { replaceState() {} },
    localStorage: { getItem: () => null, setItem() {} },
    location: { href: 'http://panel.local/?session=default', search: '?session=default' },
    URL: TestURL,
    URLSearchParams,
    requestAnimationFrame: (callback) => callback(),
  });
  vm.runInContext(`${declarations}\nglobalThis.qrTest = { loadQr, selectSession, setSelectedSession };`, context);

  const firstLoad = context.qrTest.loadQr();
  void context.qrTest.selectSession('sales');
  const secondLoad = context.qrTest.loadQr();
  first.resolve(imageResponse('default'));
  await firstLoad;

  assert.equal(elements.get('qrImageLayer').child, undefined, 'session A must not replace session B loading state');
  assert.ok(TestURL.revoked.includes('blob:default'), 'stale QR object URL must be released');
  assert.equal(elements.get('qrButton').disabled, true, 'session A must not release session B button ownership');

  second.resolve(imageResponse('sales'));
  await secondLoad;
  assert.equal(elements.get('qrImageLayer').child.src, 'blob:sales');
  assert.equal(elements.get('qrButton').disabled, false);

  context.qrTest.setSelectedSession('default');
  const staleErrorLoad = context.qrTest.loadQr();
  context.qrTest.setSelectedSession('sales');
  const currentLoad = context.qrTest.loadQr();
  staleError.resolve({
    ok: false,
    headers: { get: () => 'application/json' },
    json: async () => ({ message: 'stale default failure' }),
  });
  await staleErrorLoad;
  assert.doesNotMatch(qrWrap.innerHTML, /二维码获取失败|stale default failure/);
  assert.equal(elements.get('qrButton').disabled, true, 'stale error must not release current button ownership');

  current.resolve(imageResponse('sales-current'));
  await currentLoad;
  assert.equal(elements.get('qrImageLayer').child.src, 'blob:sales-current');
  assert.ok(TestURL.revoked.includes('blob:sales'), 'replaced QR object URL must be released');
  assert.equal(elements.get('qrButton').disabled, false);

  assert.match(declarations, /if \(!names\.includes\(selected\)\) setSelectedSession\(/);
  assert.match(declarations, /setSelectedSession\(remaining\[0\]\?\.name \|\| 'default'\)/);
  assert.match(declarations, /setSelectedSession\(data\.name \|\| data\.session_name/);
  assert.equal((declarations.match(/\bselected\s*=(?!=)/g) || []).length, 2, 'only initialization and setSelectedSession may assign selected');

  function imageResponse(id) {
    return {
      ok: true,
      headers: { get: () => 'image/png' },
      blob: async () => ({ id }),
    };
  }
});

test('chat management exposes engagement handlers without replacing dialogs during message refresh', () => {
  for (const name of ['loadLabels', 'saveManualLabel', 'loadSummary', 'generateSummary', 'loadFollowUps', 'createFollowUp', 'cancelFollowUp']) {
    assert.match(chatSource, new RegExp(`function ${name}\\(`));
  }
  assert.match(chatSource, /id="followUpDialog"/);
  assert.match(chatSource, /id="labelDialog"/);
  assert.match(chatSource, /id="summaryDialog"/);
  assert.match(chatSource, /messageStack.*replaceChildren/);
});

test('chat message refresh reuses keyed rows and preserves active scrolling', () => {
  assert.match(chatSource, /function syncMessageRows\(/);
  assert.match(chatSource, /messageNodeByRef/);
  assert.match(chatSource, /messageScrollGeneration/);
  assert.match(chatSource, /const scrollGeneration=messageScrollGeneration/);
  assert.match(chatSource, /const scrollChanged=scrollGeneration!==messageScrollGeneration/);
  assert.match(chatSource, /!scrollChanged&&isConversationVisible\(\)&&\(open\|\|\(wasAtBottom&&messageFollowLatest\)\)\)scrollToBottom\(\)/);
  assert.doesNotMatch(chatSource, /area\.scrollTop=Math\.min\(previousScrollTop/);
});

test('chat management guards engagement responses across chat switches', () => {
  assert.match(chatSource, /requestedChatRef/);
  assert.match(chatSource, /requestGeneration/);
  assert.match(chatSource, /data-task-id/);
  assert.match(chatSource, /updated_at/);
  assert.doesNotMatch(chatSource, /Math\.floor\(Date\.now\(\)\/1000\)/);
});

test('chat engagement cleanup releases only the request-owned pending control', () => {
  assert.match(chatSource, /pendingActions/);
  assert.match(chatSource, /engagementRequestId/);
  assert.match(chatSource, /pendingActions\.label===requestToken/);
  assert.match(chatSource, /pendingActions\.followUpCreate===requestToken/);
  assert.match(chatSource, /pendingActions\.summary===requestToken/);
  assert.match(chatSource, /resetEngagementPending/);
});

test('chat list renders note first and caps labels at four', () => {
  assert.match(chatSource, /item\.note \|\| item\.name \|\| item\.display_id/);
  assert.match(chatSource, /slice\(0, 4\)/);
  assert.match(chatSource, /label_overflow/);
  assert.match(chatSource, /conversationMoreDialog/);
});

test('mobile primary takeover actions remain visible', () => {
  assert.match(chatSource, /人工接管/);
  assert.match(chatSource, /人工接管：开启/);
  assert.doesNotMatch(chatSource, /takeover-actions \.state-pill\{display:none/);
});

test('mobile conversation hides only the global header and keeps the recent-chat view intact', () => {
  assert.match(chatSource, /\.app\.has-chat > \.topbar\{display:none/);
  assert.match(chatSource, /\.app\.has-chat\{grid-template-rows:minmax\(0,1fr\)/);
  assert.match(chatSource, /\.app:not\(\.has-chat\) \.chat-pane\.mobile-view-layer/);
  assert.match(chatSource, /function setMobileView\(view\)\s*\{[\s\S]*?app\.classList/);
});

test('chat avatars are reused across metadata refreshes instead of being rebuilt', () => {
  assert.match(chatSource, /node\.dataset\.avatarUrl/);
  assert.match(chatSource, /sameUrl&&sameFallback/);
  assert.match(chatSource, /image\.dataset\.avatarUrl=avatarUrl/);
  assert.match(chatSource, /node\.dataset\.avatarFailed/);
  assert.match(chatSource, /button\.querySelector\('\.avatar'\)\|\|element\('div','avatar'\)/);
});

test('session control uses a protected current-account avatar proxy', () => {
  assert.match(appSource, /id="identityAvatar"/);
  assert.match(appSource, /function renderIdentityAvatar\(item\)/);
  assert.match(appSource, /avatar_url/);
  assert.match(appSource, /def session_avatar\(/);
  assert.match(appSource, /send_media\(\*self\.state\.session_avatar/);
});

test('translation cards identify the message speaker and send role to the API', () => {
  assert.match(chatSource, /message\.from_me\?'agent':'customer'/);
  assert.match(chatSource, /消息来源/);
  assert.match(chatSource, /speaker_intent_zh/);
  assert.match(chatSource, /客服表达目的/);
});

test('chat motion uses restrained transitions with a reduced-motion fallback', () => {
  assert.match(chatSource, /dialog\[data-motion="opening"\][^\n]*animation:dialog-in 200ms/);
  assert.match(chatSource, /dialog\[data-motion="closing"\][^\n]*animation:dialog-out 200ms/);
  assert.match(chatSource, /toast\.closing[^\n]*200ms/);
  assert.match(chatSource, /mobile-view-layer[^\n]*180ms/);
  assert.match(chatSource, /prefers-reduced-motion:reduce/);
  assert.match(chatSource, /function closeWithMotion\(/);
  assert.match(chatSource, /restoreTarget\?\.focus\(\)/);
});

test('settings page exposes bounded context slider and four media switches', () => {
  assert.match(appSource, /id="contextPerSide"[^>]*min="5"[^>]*max="50"/);
  for (const name of ['image', 'video', 'audio', 'file']) {
    assert.match(appSource, new RegExp('autoReplyMedia_' + name));
  }
  assert.match(appSource, /auto_reply_context_per_side/);
  assert.match(appSource, /auto_reply_media_types/);
});

test('visual theme contract keeps only daylight and night', () => {
  assert.match(appSource, /THEMES = \("daylight", "night"\)/);
  for (const source of [appSource, chatSource]) {
    assert.doesNotMatch(source, /<option value="paper">|data-theme="paper"|--paper\b|var\(--paper\)/);
    assert.match(source, /<option value="daylight">白天<\/option>/);
    assert.match(source, /<option value="night">夜间<\/option>/);
  }
  assert.match(appSource, /const themeNames = \{daylight:'白天', ?night:'夜间'\}/);
  assert.match(chatSource, /function applyTheme\(value\)\{const theme=\['daylight','night'\]\.includes\(value\)\?value:'daylight'/);
});

test('visual redesign keeps Bento overrides isolated to the page templates', () => {
  assert.match(appSource, /Bento visual system: multi-session dashboard/);
  assert.match(appSource, /Bento visual system: automation settings/);
  assert.match(chatSource, /Bento visual system: chat workspace/);
});

test('QR reveal and pairing states are explicit and resource-safe', () => {
  assert.match(appSource, /setQrState\('loading'/);
  assert.match(appSource, /setQrState\('ready'/);
  assert.match(appSource, /setQrState\('error'/);
  assert.match(appSource, /await image\.decode\(\)/);
  assert.match(appSource, /URL\.revokeObjectURL/);
  assert.match(appSource, /ownsRequest\(\)/);
  assert.match(appSource, /420ms ease-out/);
  assert.match(appSource, /legacyQrImageLayer/);
  assert.match(appSource, /requestPairingCode/);
  assert.match(appSource, /setPairingState\(['"]loading/);
  assert.match(appSource, /setPairingState\(['"]ready/);
  assert.match(appSource, /setPairingState\(['"]error/);
  assert.match(appSource, /aria-busy/);
});

test('connected sessions prevent new QR requests and discard a pending QR response', async () => {
  const source = scripts.find(([, body]) => body.includes('async function selectSession(name)'))?.[1];
  const declarations = source.replace(/^\s*<!-- SPONSOR_SCRIPT -->\s*$/m, '')
    .slice(0, source.indexOf("$('themeSelect').addEventListener"));
  const nodes = new Map();
  const getNode = id => {
    if (!nodes.has(id)) nodes.set(id, {
      dataset: {}, disabled: false, textContent: '', children: [], setAttribute() {}, addEventListener() {},
      replaceChildren(...children) { this.children = children; },
    });
    return nodes.get(id);
  };
  let requests = 0;
  let pendingResponse;
  const releasedUrls = [];
  class TestURL extends URL {
    static createObjectURL() { return 'blob:pending-demo-qr'; }
    static revokeObjectURL(url) { releasedUrls.push(url); }
  }
  const context = vm.createContext({
    document: { getElementById: getNode, createElement: () => ({ decode: async () => {} }) },
    location: { search: '?session=default' },
    URL: TestURL, URLSearchParams,
    requestAnimationFrame: callback => callback(),
    fetch() {
      requests++;
      if (pendingResponse) return pendingResponse;
      throw new Error('connected session must not fetch QR');
    },
  });
  vm.runInContext(`${declarations}\nglobalThis.testConnection = {
    setStatus(state) { statusData = { sessions: [{ name: 'default', state }] }; },
    loadQr, syncConnectionPresentation
  };`, context);
  for (const state of ['WORKING', 'CONNECTED']) {
    context.testConnection.setStatus(state);
    await context.testConnection.loadQr();
    assert.equal(requests, 0);
    assert.equal(getNode('qrButton').disabled, true);
    assert.equal(getNode('qrWrap').dataset.state, 'connected');
    assert.match(getNode('qrTitle').textContent, /已连接/);
  }
  context.testConnection.setStatus('SCAN_QR_CODE');
  context.testConnection.syncConnectionPresentation();
  assert.equal(getNode('qrButton').disabled, false);
  assert.equal(getNode('qrWrap').dataset.state, 'idle');

  let resolveResponse;
  pendingResponse = new Promise(resolve => { resolveResponse = resolve; });
  const inFlight = context.testConnection.loadQr();
  assert.equal(getNode('qrWrap').dataset.state, 'loading');
  context.testConnection.setStatus('WORKING');
  context.testConnection.syncConnectionPresentation();
  resolveResponse({ ok: true, headers: { get: () => 'image/png' }, blob: async () => ({}) });
  await inFlight;
  assert.equal(requests, 1);
  assert.equal(getNode('qrWrap').dataset.state, 'connected');
  assert.equal(getNode('qrButton').disabled, true);
  assert.equal(getNode('qrImageLayer').children.length, 0);
  assert.deepEqual(releasedUrls, ['blob:pending-demo-qr']);
});

test('customer inspector updates both layouts safely when selection and reply mode change', () => {
  const helper = chatSource.match(/  function renderCustomerDetails\(item\)\{[\s\S]*?\n  \}/)?.[0];
  assert.ok(helper, 'expected a customer inspector renderer');
  const fields = ['name', 'identifier', 'kind', 'reply', 'translation', 'note'];
  const nodes = fields.flatMap(field => [0, 1].map(() => ({
    dataset: { customerField: field }, textContent: '',
    set innerHTML(_value) { throw new Error('customer content must remain plain text'); },
  })));
  const controls = new Map(['noteButton', 'labelButton', 'summaryButton', 'followUpButton', 'inspectorAvatar', 'customerInspector']
    .map(id => [id, { disabled: false, dataset: {} }]));
  const state = { connected: true };
  const profileActions = [
    { disabled: false, dataset: { inspectorAction: 'noteButton' } },
    { disabled: false, dataset: { inspectorAction: 'replyMode' } },
    { disabled: false, dataset: { inspectorAction: 'openAssistantSettings' } },
  ];
  const context = vm.createContext({
    state,
    $: id => controls.get(id),
    displayName: item => item?.note || item?.name || item?.display_id || '未知客户',
    translationIsEnabled: () => false,
    setAvatar() {},
    document: { querySelectorAll: selector => selector === '[data-customer-field]' ? nodes : selector === '[data-inspector-action]' ? profileActions : [] },
  });
  vm.runInContext(`${helper}\nglobalThis.renderDetails = renderCustomerDetails;`, context);
  const item = { name: '客户 A', display_id: '演示号码 A', note: '<img src=x onerror=alert(1)>', takeover_state: 'HUMAN_TAKEOVER' };
  context.renderDetails(item);
  const values = field => nodes.filter(node => node.dataset.customerField === field).map(node => node.textContent);
  assert.deepEqual(values('note'), [item.note, item.note]);
  assert.deepEqual(values('reply'), ['人工接管中', '人工接管中']);
  context.renderDetails({ name: '客户 B', display_id: '演示号码 B', is_group: true, takeover_state: 'AI_ELIGIBLE' });
  assert.deepEqual(values('identifier'), ['演示号码 B', '演示号码 B']);
  assert.deepEqual(values('note'), ['暂无备注', '暂无备注']);
  assert.deepEqual(values('kind'), ['群聊', '群聊']);
  state.connected = false;
  context.renderDetails({ name: '客户 B' });
  assert.deepEqual(values('reply'), ['会话未连接', '会话未连接']);
  context.renderDetails(null);
  assert.equal(controls.get('noteButton').disabled, true);
  assert.ok(profileActions.slice(0, 2).every(action => action.disabled), 'profile shortcuts must be disabled without a customer');
  assert.equal(profileActions[2].disabled, false, 'global AI settings must remain available without a customer');
  context.renderDetails({ name: '客户 C' });
  assert.ok(profileActions.every(action => !action.disabled), 'profile shortcuts must follow the selected customer');
});

test('overview metrics use session data and navigation follows the selected session', () => {
  const helper = appSource.match(/    function renderOverviewMetrics\(\) \{[\s\S]*?\n    \}/)?.[0];
  assert.ok(helper, 'expected a real-data overview renderer');
  const nodes = new Map();
  const getNode = id => {
    if (!nodes.has(id)) nodes.set(id, { textContent: '', href: '', attributes: {}, setAttribute(name, value) { this.attributes[name] = value; } });
    return nodes.get(id);
  };
  let current = { name: '销售 inbox', updated_at: 1234 };
  const context = vm.createContext({
    statusData: { sessions: [{ state: 'WORKING' }, { state: 'CONNECTED' }, { state: 'STOPPED' }] },
    selected: 'default', $: getNode, currentItem: () => current,
    formatTime: value => value ? 'time:' + value : '—', encodeURIComponent,
  });
  vm.runInContext(helper + '\nglobalThis.renderMetrics = renderOverviewMetrics;', context);
  context.renderMetrics();
  assert.equal(getNode('sessionTotalMetric').textContent, '3');
  assert.equal(getNode('connectedTotalMetric').textContent, '2');
  assert.equal(getNode('overviewUpdatedMetric').textContent, 'time:1234');
  assert.equal(getNode('chatLink').href, '/sessions/' + encodeURIComponent(current.name) + '/chats');
  assert.equal(getNode('settingsLink').href, '/settings?session=' + encodeURIComponent(current.name));
  current = { name: 'sales', updated_at: 5678 };
  context.renderMetrics();
  assert.equal(getNode('chatLink').href, '/sessions/sales/chats');
  current = null;
  context.statusData = { sessions: [] };
  context.renderMetrics();
  assert.equal(getNode('sessionTotalMetric').textContent, '0');
  assert.equal(getNode('connectedTotalMetric').textContent, '0');
  assert.equal(getNode('overviewUpdatedMetric').textContent, '—');
  assert.equal(getNode('chatLink').href, '#');
  assert.equal(getNode('chatLink').attributes['aria-disabled'], 'true');
});

