const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createRequire} = require('node:module');
const vm = require('node:vm');
const {test} = require('node:test');

const root = path.resolve(__dirname, '../..');
const invoiceRoot = 'beyondtheadmin/invoices/invoices_app';
const companyRoot = 'beyondtheadmin/companies/companies_app';
const clientRoot = 'beyondtheadmin/clients/clients_app';
const frontendRequire = createRequire(path.join(root, invoiceRoot, 'package.json'));
const babel = frontendRequire('@babel/core');
const compiler = frontendRequire('@vue/compiler-sfc');

function component(relative, globals = {}) {
  const filename = path.join(root, relative);
  const {descriptor} = compiler.parse(fs.readFileSync(filename, 'utf8'));
  const {code} = babel.transformSync(descriptor.script.content, {
    filename,
    babelrc: false,
    configFile: false,
    plugins: [frontendRequire.resolve('@babel/plugin-transform-modules-commonjs')],
  });
  const localRequire = createRequire(filename);
  const module = {exports: {}};
  const context = {
    module, exports: module.exports, console, URL, URLSearchParams,
    window: {location: {href: '', search: '', pathname: '/invoices/new/', origin: 'http://localhost'}},
    require(name) {
      if (name.endsWith('.vue') || name.endsWith('.css')) return {};
      if (name === '@vuelidate/core') return {__esModule: true, default: () => ({})};
      return localRequire(name);
    },
    ...globals,
  };
  vm.runInNewContext(code, context, {filename});
  return {options: module.exports.default, globals: context};
}

function instance(options, overrides = {}) {
  const ctx = {$t: value => value, ...overrides};
  Object.assign(ctx, options.data ? options.data.call(ctx) : {}, overrides);
  for (const [name, method] of Object.entries(options.methods || {})) ctx[name] = method.bind(ctx);
  for (const [name, getter] of Object.entries(options.computed || {})) {
    if (!(name in overrides)) Object.defineProperty(ctx, name, {get: () => getter.call(ctx)});
  }
  return ctx;
}

function deferred() {
  let resolve;
  const promise = new Promise(done => { resolve = done; });
  return {promise, resolve};
}

function storage() {
  const values = new Map();
  return {
    setItem: (key, value) => values.set(key, value),
    getItem: key => values.get(key) || null,
    removeItem: key => values.delete(key),
  };
}

function invoiceApp(globals = {}, overrides = {}) {
  const loaded = component(invoiceRoot + '/src/App.vue', globals);
  return {...loaded, ctx: instance(loaded.options, {
    isLoading: false,
    $v: {},
    v$: {$validate: async () => true},
    company: {id: 'company'}, client: {id: 'client'},
    ...overrides,
  })};
}

test('creating a client preserves an incomplete new invoice and restores its dates and lines', async () => {
  const store = storage();
  const {ctx, globals} = invoiceApp({sessionStorage: store});
  ctx.urls.createClientUrl = '/clients/new/';
  ctx.draftStorageKey = 'current-user-and-page';
  ctx.invoice.title = 'Work already entered';
  ctx.invoice.lines = [{uid: 'line', description: 'Analysis', total: 123.45}];
  await ctx.createClient();
  assert.equal(new URL(globals.window.location.href).searchParams.get('invoice'), 'new');
  assert.equal(new URL(globals.window.location.href).searchParams.get('company'), 'company');
  ctx.invoice = {};
  globals.window.location.search = '?client=created-client';
  assert.equal(ctx.restoreClientReturn(), true);
  assert.equal(ctx.invoice.title, 'Work already entered');
  assert.equal(ctx.invoice.lines[0].description, 'Analysis');
  assert.ok(Number.isFinite(ctx.invoice.displayed_date.getTime()));
  assert.equal(store.getItem(ctx.draftStorageKey), null);
});

test('client detour does not silently save or discard an existing invalid invoice', async () => {
  const store = storage();
  const {ctx, globals} = invoiceApp({sessionStorage: store});
  ctx.draftStorageKey = 'current-page';
  ctx.invoice.id = 'existing-invoice';
  ctx.invoice.title = '';
  ctx.urls.createClientUrl = '/clients/new/';
  await ctx.createClient();
  assert.equal(new URL(globals.window.location.href).searchParams.get('invoice'), 'existing-invoice');
  assert.equal(JSON.parse(store.getItem(ctx.draftStorageKey)).invoice.id, 'existing-invoice');
});

test('unavailable draft storage keeps the user on the invoice with an explanation', async () => {
  const {ctx, globals} = invoiceApp({sessionStorage: {setItem() { throw Error('quota'); }}});
  await ctx.createClient();
  assert.equal(globals.window.location.href, '');
  assert.match(ctx.saveError, /could not be preserved/);
});

test('a failed invoice save keeps entered data and allows a retry', async () => {
  const {ctx, globals} = invoiceApp({}, {$http: {post: async () => { throw Error('offline'); }}});
  ctx.invoice.title = 'Unsaved title';
  assert.equal(await ctx.saveInvoice(true), false);
  assert.equal(ctx.invoice.title, 'Unsaved title');
  assert.equal(ctx.isSaving, false);
  assert.match(ctx.saveError, /could not be saved/);
  assert.equal(globals.window.location.href, '');
});

test('concurrent save clicks make only one request, including during validation', async () => {
  const validation = deferred();
  let requests = 0;
  const {ctx} = invoiceApp({}, {
    v$: {$validate: () => validation.promise},
    $http: {post: async () => { requests++; return {data: {id: 'invoice', code: 'c-1', url: '/api/invoice/', preview_url: '/preview/'}}; }},
  });
  const first = ctx.saveInvoice(false);
  assert.equal(await ctx.saveInvoice(false), false);
  validation.resolve(true);
  assert.equal(await first, true);
  assert.equal(requests, 1);
  assert.equal(ctx.saveMessage, 'Draft saved.');
});

for (const success of [true, false]) {
  test(`company email step waits for persistence and ${success ? 'then finishes' : 'stays on failure'}`, async () => {
    const {options} = component(companyRoot + '/src/components/InvoiceEmailForm.vue');
    const saved = deferred();
    const events = [];
    const ctx = instance(options, {company: {}, onUpdate: () => saved.promise, $emit: name => events.push(name)});
    const submitting = ctx.handleSubmit();
    assert.deepEqual(events, []);
    saved.resolve(success);
    await submitting;
    assert.deepEqual(events, success ? ['submit'] : []);
  });
}

test('invoice appearance is saved before uploads and a failed upload prevents advancing', async () => {
  const {options} = component(companyRoot + '/src/components/InvoiceSettingsForm.vue');
  let fields;
  const events = [];
  const ctx = instance(options, {
    company: {}, logo: [{}], contrastColor: '#123456', invoiceNote: 'Note',
    onUpdate: async data => { fields = data; return true; },
    $emit: name => events.push(name),
    $http: {put: async () => { throw Error('upload failed'); }},
  });
  await ctx.handleSubmit(1);
  assert.equal(fields.contrastColor, '#123456');
  assert.equal(fields.invoiceNote, 'Note');
  assert.ok(events.includes('error'));
  assert.ok(!events.includes('next'));
});

test('failed company persistence stays retryable and reports an error', async () => {
  const {options} = component(companyRoot + '/src/App.vue');
  const ctx = instance(options, {$http: {post: async () => { throw Error('offline'); }}});
  assert.equal(await ctx.onCompanyUpdate({name: 'My company'}), false);
  assert.equal(ctx.company.name, 'My company');
  assert.equal(ctx.isSaving, false);
  assert.match(ctx.saveError, /could not be saved/);
});

test('typeahead searches literal characters rather than interpreting a regex', () => {
  const {options} = component(invoiceRoot + '/src/components/TypeaheadInput.vue');
  const ctx = instance(options, {value: '', inputId: 'client', items: [{id: 'a', name: 'Client [A]'}, {id: 'b', name: '<Client B>'}], $attrs: {}});
  ctx.searchQuery = '[';
  assert.equal(ctx.matchingItems.length, 1);
  ctx.searchQuery = '';
  assert.equal(ctx.matchingItems.length, 2);
  ctx.searchQuery = 'missing';
  const events = [];
  ctx.$emit = name => events.push(name);
  ctx.isDropdownOpen = true;
  assert.doesNotThrow(() => ctx.onKeydown({key: 'Enter', preventDefault() {}}));
  assert.equal(events.length, 0);
});

test('client creation sends all fields in one request and retries without partial saves', async () => {
  const {options, globals} = component(clientRoot + '/src/App.vue');
  const calls = [];
  const ctx = instance(options, {
    isLoading: false, isFormComplete: true, isPerson: false,
    company: 'company', clientType: 'company',
    urls: {clientCreateUrl: '/api/clients/', clientRedirectUrl: '/invoices/new/'},
    $refs: {companyForm: {getData: () => ({company_name: 'Client name'})}, invoiceForm: {getData: () => ({slug: 'client', currency: 'CHF'})}, personForm: {}},
    $http: {post: async (url, data) => { calls.push(data); throw Error('offline'); }},
  });
  assert.equal(await ctx.saveClient(), false);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].company_name, 'Client name');
  assert.equal(calls[0].slug, 'client');
  assert.equal(ctx.clientId, null);
  assert.equal(ctx.isSaving, false);
  assert.equal(globals.window.location.href, '');
});

test('client redirect selects the created client without losing existing URL parameters', async () => {
  const {options, globals} = component(clientRoot + '/src/App.vue');
  const ctx = instance(options, {
    isLoading: false, isFormComplete: true, isPerson: false, redirectToInvoice: true,
    urls: {clientCreateUrl: '/api/clients/', clientRedirectUrl: '/invoices/new/?company=issuer'},
    $refs: {companyForm: {getData: () => ({})}, invoiceForm: {getData: () => ({})}},
    $http: {post: async () => ({data: {id: 'new-client', url: '/api/clients/new/'}})},
  });
  assert.equal(await ctx.saveClient(), true);
  assert.equal(new URL(globals.window.location.href).searchParams.get('client'), 'new-client');
  assert.equal(new URL(globals.window.location.href).searchParams.get('company'), 'issuer');
});

test('table totals separate currencies and add cents without binary floating point drift', () => {
  const {pageTotals} = require('../../beyondtheadmin/static/js/invoice-list.js');
  const rows = [{total: 0.1, client: {currency: 'CHF'}}, {total: 0.2, client: {currency: 'CHF'}}, {total: 120, client: {currency: 'EUR'}}];
  assert.deepEqual(pageTotals(rows), [{currency: 'CHF', amount: 0.3}, {currency: 'EUR', amount: 120}]);
});

test('switching company settings waits for saving the current step', async () => {
  const {options} = component(companyRoot + '/src/App.vue');
  const save = deferred();
  const ctx = instance(options, {
    stepIndex: 2, stepsFinished: [true, true, true, true],
    $refs: {bankingForm: {handleSubmit: async () => { await save.promise; ctx.previousStep(); }}},
  });
  const navigation = ctx.goToStep(4);
  assert.equal(ctx.stepIndex, 2);
  save.resolve();
  await navigation;
  assert.equal(ctx.stepIndex, 4);
  assert.equal(ctx.pendingStep, null);
});

test('an unsuccessful settings tab switch keeps the current panel and can be retried', async () => {
  const {options} = component(companyRoot + '/src/App.vue');
  const ctx = instance(options, {
    stepIndex: 2, stepsFinished: [true, true, true, true],
    $refs: {bankingForm: {handleSubmit: async () => false}},
  });
  await ctx.goToStep(4);
  assert.equal(ctx.stepIndex, 2);
  assert.equal(ctx.pendingStep, null);
});

test('editing an invoice line preserves its server identity', () => {
  const {options} = component(invoiceRoot + '/src/components/InvoiceLine.vue');
  let updated;
  const ctx = instance(options, {line: {id: 'server-line', uid: 'ui-line'}, $emit: (name, value) => { updated = value; }});
  ctx.updateLine();
  assert.equal(updated.id, 'server-line');
});

function bankingForm(overrides = {}) {
  const {options} = component(companyRoot + '/src/components/BankingForm.vue');
  const calls = {saved: null, events: []};
  const ctx = instance(options, {
    company: {name: 'ACME', vatRate: 0.081}, ibanUrl: '/api/iban/',
    v$: {$validate: async () => true},
    $nextTick: callback => callback(),
    $el: {parentElement: {querySelector: () => null}},
    onUpdate: async fields => { calls.saved = fields; return true; },
    $emit: (name, value) => calls.events.push([name, value]),
    ...overrides,
  });
  return {ctx, calls};
}

test('a wrong IBAN never blocks going back: its values wait, unsaved', async () => {
  const {ctx, calls} = bankingForm();
  ctx.iban = 'CH93 0076 2011 6238 5295 8';
  ctx.ibanValid = false;
  await ctx.handleSubmit(-1);
  assert.equal(calls.saved, null);
  assert.deepEqual(calls.events.map(([name]) => name), ['stash', 'prev']);
  assert.equal(calls.events[0][1].iban, 'CH93 0076 2011 6238 5295 8');
});

test('a wrong or too short IBAN is marked and blocks going forward', async () => {
  const {ctx, calls} = bankingForm();
  ctx.iban = 'CH93 0076';
  await ctx.handleSubmit(1);
  assert.equal(ctx.classIbanValid, 'is-invalid');
  assert.equal(ctx.ibanMessage, 'The IBAN is too short');
  assert.equal(calls.saved, null);
  assert.deepEqual(calls.events, []);
});

test('the UID found in the company register is saved with the first step', async () => {
  const {options} = component(companyRoot + '/src/components/CompanyForm.vue');
  let saved;
  const ctx = instance(options, {
    company: {name: 'ACME', vatId: 'CHE-123.456.789'},
    v$: {$validate: async () => true},
    onUpdate: async fields => { saved = fields; return true; },
    $emit: () => {},
  });
  await ctx.handleSubmit();
  assert.equal(saved.vatId, 'CHE-123.456.789');
});

test('the stepper saves the current step forward or backward depending on the target', async () => {
  const {options} = component(companyRoot + '/src/App.vue');
  const directions = [];
  const ctx = instance(options, {
    stepIndex: 2, stepsFinished: [true, true, true, true],
    $refs: {bankingForm: {handleSubmit: async direction => { directions.push(direction); }}},
  });
  await ctx.goToStep(1);
  await ctx.goToStep(3);
  assert.deepEqual(directions, [-1, 1]);
});
