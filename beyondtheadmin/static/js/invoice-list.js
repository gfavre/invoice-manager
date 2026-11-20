(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.BtaInvoiceList = factory();
})(typeof window === 'undefined' ? globalThis : window, function () {
  'use strict';

  const STATUS = Object.freeze({
    ALL: '',
    DRAFT: 'draft',
    SENT: 'sent',
    OVERDUE: 'overdue',
    PAID: 'paid',
    CANCELED: 'canceled'
  });
  const ACTION = Object.freeze({
    VIEW: 'view',
    CANCEL: 'cancel',
    EDIT: 'edit',
    PAID: 'paid',
    REMINDER: 'reminder'
  });
  const FILTER = Object.freeze({
    CLIENT: 'client',
    YEAR: 'year',
    STATUS: 'status',
    OVERDUE: 'overdue'
  });
  const COLUMN = Object.freeze({
    REFERENCE: 0,
    CLIENT: 1,
    DATE: 2,
    DUE_DATE: 3,
    STATUS: 4,
    AMOUNT: 5,
    ACTIONS: 6,
    OVERDUE: 7,
    YEAR: 8
  });
  const PRIMARY_ACTION = {
    [STATUS.DRAFT]: ACTION.EDIT,
    [STATUS.SENT]: ACTION.PAID,
    [STATUS.OVERDUE]: ACTION.REMINDER
  };
  const STATE_KEY = 'invoiceFilters';
  const RENDER_DISPLAY = 'display';
  const MONEY_GROUP_PART = 'group';
  const MONEY_LOCALE = 'de-CH';
  const SEARCH_DELAY_MS = 250;
  const AJAX_ABORT_STATUS = 'abort';
  const SORT_DESCENDING = 'desc';
  const DATATABLES_FORMAT = 'datatables';
  const ESCAPE_KEY = 'Escape';
  const PAGE_LENGTHS = [10, 25, 50, 100];
  const VISIBLE_COLUMNS = new Set([
    COLUMN.REFERENCE,
    COLUMN.CLIENT,
    COLUMN.DATE,
    COLUMN.DUE_DATE,
    COLUMN.STATUS,
    COLUMN.AMOUNT,
    COLUMN.ACTIONS
  ]);
  const STATUS_VALUES = new Set(Object.values(STATUS));

  function escapeHtml(value) {
    const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(value == null ? '' : value).replace(
      /[&<>"']/g,
      (character) => entities[character]
    );
  }

  function normalizeFilters(value) {
    const source = value || {};
    return {
      status: STATUS_VALUES.has(source.status) ? source.status : STATUS.ALL,
      client: Array.isArray(source.client) ? source.client.map(String) : [],
      year: Array.isArray(source.year) ? source.year.map(String) : []
    };
  }

  function applyFilters(request, filters) {
    [FILTER.CLIENT, FILTER.YEAR].forEach((name) => {
      filters[name].forEach((value, index) => {
        request['searchPanes[' + name + '][' + index + ']'] = value;
      });
    });
    if (filters.status === STATUS.OVERDUE)
      request['searchPanes[' + FILTER.OVERDUE + '][0]'] = STATUS.OVERDUE;
    else if (filters.status) request['searchPanes[' + FILTER.STATUS + '][0]'] = filters.status;
  }

  function formatAmount(amount) {
    return new Intl.NumberFormat(MONEY_LOCALE, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    })
      .formatToParts(amount)
      .map((part) => (part.type === MONEY_GROUP_PART ? "'" : part.value))
      .join('');
  }

  function pageTotals(rows) {
    const totals = new Map();
    rows.forEach((invoice) => {
      const currency = invoice.client.currency;
      totals.set(currency, (totals.get(currency) || 0) + Math.round(Number(invoice.total) * 100));
    });
    return Array.from(totals, ([currency, cents]) => ({
      currency: currency,
      amount: cents / 100
    }));
  }

  function renderReference(data, type, row) {
    if (type !== RENDER_DISPLAY) return data;
    const view = row.actions.find((action) => action.key === ACTION.VIEW);
    const reference = escapeHtml(data);
    const title = row.title
      ? '<span class="invoice-reference-title" title="' +
        escapeHtml(row.title) +
        '">' +
        escapeHtml(row.title) +
        '</span>'
      : '';
    return (
      '<div class="invoice-reference-cell"><span class="invoice-document-icon" aria-hidden="true"><i class="bi bi-file-earmark-text"></i></span><div>' +
      (view
        ? '<a class="invoice-reference-link" href="' +
          escapeHtml(view.url) +
          '">' +
          reference +
          '</a>'
        : '<span class="invoice-reference-link">' + reference + '</span>') +
      title +
      '<span class="invoice-reference-client">' +
      escapeHtml(row.client.name) +
      '</span><span class="invoice-reference-mobile-status">' +
      renderStatus(row.status, RENDER_DISPLAY) +
      '</span></div></div>'
    );
  }

  function renderStatus(data, type) {
    if (type !== RENDER_DISPLAY) return data.label;
    const state = STATUS_VALUES.has(data.value) ? data.value : STATUS.DRAFT;
    return (
      '<span class="invoice-status invoice-status--' +
      state +
      '">' +
      escapeHtml(data.label) +
      '</span>'
    );
  }

  function renderActions(actions, type, row, labels) {
    if (type !== RENDER_DISPLAY) return '';
    const primary =
      actions.find((action) => action.key === PRIMARY_ACTION[row.status.value]) ||
      actions.find((action) => action.key === ACTION.VIEW);
    const others = actions.filter((action) => action !== primary);
    const link = (action) =>
      '<a class="' +
      (action.key === ACTION.CANCEL ? 'invoice-action-cancel' : '') +
      '" href="' +
      escapeHtml(action.url) +
      '" aria-label="' +
      escapeHtml(action.label + ' · ' + row.code) +
      '"><i class="' +
      escapeHtml(action.icon_class) +
      '" aria-hidden="true"></i><span>' +
      escapeHtml(action.label) +
      '</span></a>';
    const primaryLink = primary
      ? '<span class="invoice-primary-action">' + link(primary) + '</span>'
      : '';
    return (
      '<div class="invoice-row-actions">' +
      primaryLink +
      (others.length
        ? '<details class="invoice-row-menu"><summary aria-label="' +
          escapeHtml(labels.actions + ' · ' + row.code) +
          '"><i class="bi bi-three-dots" aria-hidden="true"></i></summary><div class="invoice-row-menu-items">' +
          others.map(link).join('') +
          '</div></details>'
        : '') +
      '</div>'
    );
  }

  function mount(panel, config) {
    if (!panel) return;
    const $ = window.jQuery;
    const labels = config.labels;
    const locale = config.locale || document.documentElement.lang;
    const tableElement = panel.querySelector('table');
    const search = panel.querySelector('#invoice-search');
    const reset = panel.querySelector('.invoice-reset');
    const error = panel.querySelector('.invoice-list-error');
    const stateBar = panel.querySelector('.invoice-state-filters');
    const defaultOrder = [[COLUMN.DATE, SORT_DESCENDING]];
    let filters = normalizeFilters();
    let searchTimer;
    let table;

    Object.entries(STATUS).forEach(([name, value]) => {
      const key = name.toLowerCase();
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.status = value;
      button.setAttribute('aria-pressed', String(value === filters.status));
      button.innerHTML = escapeHtml(labels[key]) + '<span class="invoice-state-count">—</span>';
      if (value === STATUS.CANCELED) button.hidden = true;
      stateBar.appendChild(button);
    });

    function syncControls() {
      stateBar
        .querySelectorAll('button')
        .forEach((button) =>
          button.setAttribute('aria-pressed', String(button.dataset.status === filters.status))
        );
      panel.querySelectorAll('.invoice-filter').forEach((dropdown) => {
        const values = filters[dropdown.dataset.filter];
        const count = dropdown.querySelector('.invoice-filter-count');
        count.hidden = !values.length;
        count.textContent = values.length;
        dropdown.querySelectorAll('input[type="checkbox"]').forEach((input) => {
          input.checked = values.includes(input.value);
        });
      });
      reset.hidden = !(
        filters.status ||
        filters.client.length ||
        filters.year.length ||
        search.value
      );
    }

    function populateOptions(name, values) {
      const container = panel.querySelector(
        '[data-filter="' + name + '"] .invoice-filter-options'
      );
      const fragment = document.createDocumentFragment();
      if (!values.length) {
        const empty = document.createElement('p');
        empty.className = 'invoice-filter-empty';
        empty.textContent = labels.noOptions;
        fragment.appendChild(empty);
      }
      values.forEach((option) => {
        const label = document.createElement('label');
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.value = option.value;
        const text = document.createElement('span');
        text.textContent = String(option.label).replace(/\s+/g, ' ');
        const count = document.createElement('small');
        count.textContent = option.total;
        label.append(checkbox, text, count);
        fragment.appendChild(label);
      });
      container.replaceChildren(fragment);
    }

    function receiveOptions(json) {
      const options = json.searchPanes && json.searchPanes.options;
      if (!options) return;
      [FILTER.CLIENT, FILTER.YEAR].forEach((name) => populateOptions(name, options[name] || []));
      const counts = new Map((options.status || []).map((option) => [option.value, option.total]));
      const overdue = (options.overdue || []).find((option) => option.value === STATUS.OVERDUE);
      counts.set(STATUS.ALL, json.recordsTotal);
      counts.set(STATUS.OVERDUE, overdue ? overdue.total : 0);
      stateBar.querySelectorAll('button').forEach((button) => {
        const count = counts.get(button.dataset.status) || 0;
        button.querySelector('.invoice-state-count').textContent = count;
        if (button.dataset.status === STATUS.CANCELED) button.hidden = !count;
      });
      syncControls();
    }

    function resetFilters() {
      clearTimeout(searchTimer);
      filters = normalizeFilters();
      search.value = '';
      panel.querySelectorAll('[data-option-search]').forEach((input) => {
        input.value = '';
      });
      panel.querySelectorAll('.invoice-filter-options label').forEach((label) => {
        label.hidden = false;
      });
      table.search('');
      syncControls();
      table.ajax.reload();
    }

    $(tableElement).on('preXhr.dt', function () {
      error.hidden = true;
      panel.classList.remove('has-error');
      panel.setAttribute('aria-busy', 'true');
    });
    table = $(tableElement).DataTable({
      ajax: {
        url: panel.dataset.url,
        headers: { 'Accept-Language': locale },
        data: function (request) {
          request.format = DATATABLES_FORMAT;
          applyFilters(request, filters);
        },
        dataSrc: function (json) {
          error.hidden = true;
          panel.classList.remove('has-error');
          receiveOptions(json);
          return json.data;
        },
        error: function (xhr, status) {
          if (status === AJAX_ABORT_STATUS) return;
          error.hidden = false;
          panel.classList.add('has-error');
          panel.setAttribute('aria-busy', 'false');
        }
      },
      rowId: 'id',
      serverSide: true,
      processing: true,
      autoWidth: false,
      responsive: true,
      stateSave: true,
      stateDuration: -1,
      pageLength: PAGE_LENGTHS[0],
      lengthMenu: PAGE_LENGTHS,
      order: defaultOrder,
      dom: '<"invoice-table-scroll"t><"invoice-list-footer"ilp>',
      stateLoadParams: function (settings, state) {
        filters = normalizeFilters(state[STATE_KEY]);
        if (state.columns)
          state.columns.forEach((column, index) => {
            column.visible = VISIBLE_COLUMNS.has(index);
          });
      },
      stateSaveParams: function (settings, state) {
        state[STATE_KEY] = filters;
      },
      columns: [
        {
          data: 'code',
          name: 'code,title',
          className: 'invoice-reference all',
          responsivePriority: 1,
          render: renderReference
        },
        {
          data: 'client',
          name: 'client.id,client.company_name,client.contact_first_name,client.contact_last_name',
          responsivePriority: 4,
          render: function (client, type) {
            return type === RENDER_DISPLAY
              ? '<a class="invoice-client-link" href="' +
                  escapeHtml(client.dashboard_url) +
                  '">' +
                  escapeHtml(client.name) +
                  '</a>'
              : client.name;
          }
        },
        { data: 'displayed_date', className: 'invoice-date', responsivePriority: 7 },
        { data: 'due_date', className: 'invoice-due-date', responsivePriority: 6 },
        {
          data: 'status',
          className: 'invoice-status-cell',
          responsivePriority: 5,
          render: renderStatus
        },
        {
          data: 'total',
          className: 'invoice-amount all',
          responsivePriority: 2,
          render: function (amount, type, row) {
            return type === RENDER_DISPLAY
              ? '<span class="invoice-currency">' +
                  escapeHtml(row.client.currency) +
                  '</span><strong>' +
                  formatAmount(amount) +
                  '</strong>'
              : amount;
          }
        },
        {
          data: 'actions',
          className: 'invoice-actions',
          responsivePriority: 3,
          searchable: false,
          orderable: false,
          render: function (actions, type, row) {
            return renderActions(actions, type, row, labels);
          }
        },
        { data: 'overdue', searchable: false, orderable: false, visible: false },
        { data: 'year', searchable: false, orderable: false, visible: false }
      ],
      columnDefs: [
        {
          targets: [COLUMN.DATE, COLUMN.DUE_DATE],
          render: function (date, type, row, meta) {
            if (type !== RENDER_DISPLAY) return date.timestamp || '';
            if (!date.timestamp) return '—';
            const formatted = new Intl.DateTimeFormat(locale + '-CH', {
              day: '2-digit',
              month: '2-digit',
              year: 'numeric'
            }).format(new Date(date.timestamp + 'T00:00:00'));
            const followUp =
              meta.col === COLUMN.DUE_DATE &&
              [STATUS.SENT, STATUS.OVERDUE].includes(row.status.value);
            return (
              '<span>' +
              formatted +
              '</span>' +
              (followUp ? '<small>' + escapeHtml(date.natural) + '</small>' : '')
            );
          }
        }
      ],
      createdRow: function (row, invoice) {
        if (invoice.overdue) row.classList.add('invoice-row-overdue');
      },
      drawCallback: function () {
        panel.setAttribute('aria-busy', 'false');
        const totals = pageTotals(this.api().rows({ page: 'current' }).data().toArray());
        const output = panel.querySelector('.invoice-page-totals');
        output.innerHTML = totals
          .map(
            (total) =>
              '<span><span class="invoice-currency">' +
              escapeHtml(total.currency) +
              '</span><strong>' +
              formatAmount(total.amount) +
              '</strong></span>'
          )
          .join('');
        panel.querySelector('.invoice-page-summary').hidden = !totals.length;
      },
      initComplete: function () {
        search.value = this.api().search();
        syncControls();
      },
      language: {
        emptyTable:
          '<div class="invoice-empty"><i class="bi bi-file-earmark-plus" aria-hidden="true"></i><p>' +
          escapeHtml(labels.empty) +
          '</p><a class="btn btn-primary" href="' +
          escapeHtml(panel.dataset.createUrl) +
          '">' +
          escapeHtml(labels.create) +
          '</a></div>',
        zeroRecords:
          '<div class="invoice-empty"><i class="bi bi-search" aria-hidden="true"></i><p>' +
          escapeHtml(labels.noResults) +
          '</p><button type="button" class="btn btn-outline-secondary" data-clear-filters>' +
          escapeHtml(labels.reset) +
          '</button></div>',
        processing: labels.loading,
        loadingRecords: labels.loading,
        info: labels.info,
        infoEmpty: labels.infoEmpty,
        infoFiltered: labels.infoFiltered,
        lengthMenu: labels.pageSize,
        paginate: { previous: labels.previous, next: labels.next }
      }
    });

    stateBar.addEventListener('click', function (event) {
      const button = event.target.closest('button');
      if (!button) return;
      filters.status = button.dataset.status;
      syncControls();
      table.ajax.reload();
    });
    search.addEventListener('input', function () {
      clearTimeout(searchTimer);
      syncControls();
      searchTimer = setTimeout(() => {
        table.search(search.value).draw();
      }, SEARCH_DELAY_MS);
    });
    panel.addEventListener('change', function (event) {
      const dropdown = event.target.closest('.invoice-filter');
      if (!dropdown || event.target.type !== 'checkbox') return;
      const name = dropdown.dataset.filter;
      filters[name] = Array.from(
        dropdown.querySelectorAll('input:checked'),
        (input) => input.value
      );
      syncControls();
      table.ajax.reload();
    });
    panel.addEventListener('click', function (event) {
      if (event.target.closest('[data-clear-filters], .invoice-reset')) resetFilters();
      if (event.target.closest('[data-retry]')) table.ajax.reload(null, false);
    });
    panel.querySelectorAll('.invoice-filter').forEach((dropdown) => {
      if (dropdown.dataset.filter !== FILTER.CLIENT) return;
      const input = document.createElement('input');
      input.type = 'search';
      input.className = 'form-control invoice-client-search';
      input.dataset.optionSearch = '';
      input.placeholder = labels.clientSearch;
      input.setAttribute('aria-label', labels.clientSearch);
      dropdown.querySelector('.invoice-filter-panel').prepend(input);
      input.addEventListener('input', function () {
        const query = input.value.trim().toLocaleLowerCase();
        dropdown.querySelectorAll('.invoice-filter-options label').forEach((label) => {
          label.hidden = !label.textContent.toLocaleLowerCase().includes(query);
        });
      });
    });
    document.addEventListener('click', function (event) {
      panel.querySelectorAll('details[open]').forEach((menu) => {
        if (!menu.contains(event.target)) menu.open = false;
      });
    });
    panel.addEventListener('keydown', function (event) {
      if (event.key !== ESCAPE_KEY) return;
      const menu = event.target.closest('details[open]');
      if (menu) {
        menu.open = false;
        menu.querySelector('summary').focus();
      }
    });
    return table;
  }

  return {
    mount: mount,
    STATUS: STATUS,
    COLUMN: COLUMN,
    normalizeFilters: normalizeFilters,
    applyFilters: applyFilters,
    escapeHtml: escapeHtml,
    pageTotals: pageTotals,
    formatAmount: formatAmount,
    renderReference: renderReference,
    renderStatus: renderStatus,
    renderActions: renderActions
  };
});
