const assert = require('node:assert/strict');
const {test} = require('node:test');
const list = require('../../beyondtheadmin/static/js/invoice-list.js');

const invoice = {
  code: 'client-1', title: '<img src=x onerror=alert(1)>',
  client: {name: 'Client & Company', currency: 'CHF'},
  status: {value: list.STATUS.DRAFT, label: 'Brouillon'},
  actions: [
    {key: 'view', url: '/preview/', label: 'Voir', icon_class: 'bi-file-earmark-text'},
    {key: 'edit', url: '/edit/', label: 'Modifier', icon_class: 'bi-pencil'},
    {key: 'cancel', url: '/cancel/', label: 'Annuler', icon_class: 'bi-trash'}
  ]
};

test('the overdue shortcut uses the calculated overdue filter, not a nonexistent status', () => {
  const request = {};
  list.applyFilters(request, list.normalizeFilters({status: list.STATUS.OVERDUE}));
  assert.deepEqual(request, {'searchPanes[overdue][0]': list.STATUS.OVERDUE});
});

test('client and year filters retain multiple selections', () => {
  const request = {};
  list.applyFilters(request, list.normalizeFilters({status: list.STATUS.SENT, client: ['first', 'second'], year: [2025, 2026]}));
  assert.deepEqual(request, {
    'searchPanes[client][0]': 'first', 'searchPanes[client][1]': 'second',
    'searchPanes[year][0]': '2025', 'searchPanes[year][1]': '2026',
    'searchPanes[status][0]': list.STATUS.SENT
  });
});

test('stale or malformed filter state falls back to an unfiltered list', () => {
  assert.deepEqual(list.normalizeFilters({status: 'retired-status', client: {}, year: '2026'}), {status: '', client: [], year: []});
});

test('reference titles and client names cannot inject markup', () => {
  const html = list.renderReference(invoice.code, 'display', invoice);
  assert.ok(html.includes('&lt;img'));
  assert.ok(html.includes('Client &amp; Company'));
  assert.ok(!html.includes('<img'));
  assert.ok(html.includes('href="/preview/"'));
});

test('draft rows offer editing first and preserve the other actions in the menu', () => {
  const html = list.renderActions(invoice.actions, 'display', invoice, {actions: 'Autres actions'});
  assert.ok(html.indexOf('/edit/') < html.indexOf('<details'));
  assert.ok(html.indexOf('/cancel/') > html.indexOf('<details'));
  assert.ok(html.includes('/preview/'));
  assert.ok(html.includes('class="invoice-action-cancel"'));
  assert.ok(html.includes('aria-label="Autres actions · client-1"'));
});

test('unknown status values cannot inject classes or attributes', () => {
  const html = list.renderStatus({value: '\" onmouseover=alert(1)', label: '<Overdue>'}, 'display');
  assert.ok(!html.includes('onmouseover'));
  assert.ok(html.includes('&lt;Overdue&gt;'));
});

test('amounts consistently use Swiss accounting punctuation', () => {
  assert.equal(list.formatAmount(1234.5), "1'234.50");
  assert.equal(list.formatAmount(0), '0.00');
});
