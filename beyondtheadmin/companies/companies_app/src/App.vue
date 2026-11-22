<template>
  <p v-if="isLoading" role="status">{{ $t('Loading…') }}</p>
  <p v-if="isSaving" role="status">{{ $t('Saving…') }}</p>
  <div v-if="saveError" class="alert alert-danger" role="alert">{{ saveError }}</div>

  <!-- creation: a four-step wizard -->
  <template v-if="!editMode">
    <div class="card-header border-bottom">
      <div class="nav nav-pills nav-justified flex-column flex-xl-row nav-wizard" id="wizard-steps" role="navigation" :aria-label="$t('Company settings')">
        <button type="button" class="nav-item nav-link border-0" v-for="step in steps" :key="step.index"
                :id="`wizard${step.index}-tab`" :aria-controls="`wizard${step.index}`"
                :class="{'active': stepIndex === step.index, disabled: !stepsFinished[step.index - 1]}"
                :disabled="loadFailed || isSaving || isLoading || !stepsFinished[step.index - 1]"
                :aria-current="stepIndex === step.index ? 'step' : undefined" @click="goToStep(step.index)">
          <div class="wizard-step-icon">{{ step.index }}</div>
          <div class="wizard-step-text">
            <div class="wizard-step-text-name">{{ $t(step.name) }}</div>
            <div class="wizard-step-text-details">{{ $t(step.details) }}</div>
          </div>
        </button>
      </div>
    </div>

    <fieldset :disabled="loadFailed || isSaving || isLoading" class="border-left-info shadow" id="wizard1" v-if="stepIndex === 1">
      <legend>{{ $t("Step 1") }}</legend>
      <p class="lead">{{ $t("Setup your company's contact informations") }}</p>
      <div class="form-group register-search">
        <label for="id_register_search">{{ $t("Find your company in the commercial register") }}</label>
        <company-search
            input-id="id_register_search"
            described-by="hint_register_search"
            autocompleteUrl="/api/companies-search/"
            companyDetailUrl="/api/company-detail/"
            :placeholder="$t('Search on company register')"
            @callback="companyDetailLookupResult"></company-search>
        <small id="hint_register_search" class="form-text text-muted">{{ $t("registerSearchHelp") }}</small>
      </div>
      <CompanyForm ref="companyForm"
                   :company="company"
                   @next="nextStep"
                   :on-update="onCompanyUpdate"
      />
    </fieldset>
    <fieldset :disabled="loadFailed || isSaving || isLoading" class="border-left-warning shadow" id="wizard2" v-if="stepIndex === 2">
      <legend>{{ $t("Step 2") }}</legend>
      <p class="lead">{{ $t("Setup your payment and banking informations") }}</p>
      <BankingForm ref="bankingForm"
                   :company="company"
                   :ibanUrl="urls.ibanUrl"
                   @prev="previousStep"
                   @next="nextStep"
                   @stash="stashCompany"
                   @finish="createFirstInvoice"
                   :on-update="onCompanyUpdate"
      />
    </fieldset>
    <fieldset :disabled="loadFailed || isSaving || isLoading" class="border-left-primary shadow" id="wizard3" v-if="stepIndex === 3">
      <legend>{{ $t("Step 3") }}</legend>
      <p class="lead">{{ $t("Setup the invoices' look and feel") }}</p>
      <InvoiceSettingsForm @error="showSaveError" @busy="isSaving = $event" ref="invoiceSettingsForm"
                           :company="company"
                           :update-logo-url="urls.updateLogoUrl"
                           :update-signature-image-url="urls.updateSignatureImageUrl"
                           @prev="previousStep"
                           @next="nextStep"
                           :on-update="onCompanyUpdate"
      />
    </fieldset>
    <fieldset :disabled="loadFailed || isSaving || isLoading" class="border-left-primary shadow" id="wizard4" v-if="stepIndex === 4">
      <legend>{{ $t("Step 4") }}</legend>
      <p class="lead">{{ $t("Setup the email used to send invoices") }}</p>
      <InvoiceEmailForm ref="invoiceEmailForm"
                        :company="company"
                        @prev="previousStep"
                        @submit="submit"
                        :on-update="onCompanyUpdate"
      />
    </fieldset>
  </template>

  <!-- edition: every section on one page, each saved on its own -->
  <template v-else-if="loaded">
    <nav class="section-nav" :aria-label="$t('Company settings')">
      <a v-for="step in steps" :key="step.index" :href="`#wizard${step.index}`">{{ $t(step.name) }}</a>
    </nav>

    <fieldset :disabled="isSaving" class="company-section" id="wizard1">
      <legend>{{ $t("Company") }}</legend>
      <p class="lead">{{ $t("Contact informations") }}</p>
      <CompanyForm ref="companyForm" :company="company" :on-update="onCompanyUpdate" edit-mode/>
    </fieldset>
    <fieldset :disabled="isSaving" class="company-section" id="wizard2">
      <legend>{{ $t("Payment") }}</legend>
      <p class="lead">{{ $t("How you will get paid") }}</p>
      <BankingForm ref="bankingForm" :company="company" :ibanUrl="urls.ibanUrl" :on-update="onCompanyUpdate" edit-mode/>
    </fieldset>
    <fieldset :disabled="isSaving" class="company-section" id="wizard3">
      <legend>{{ $t("Invoices") }}</legend>
      <p class="lead">{{ $t("What invoices will look like") }}</p>
      <InvoiceSettingsForm @error="showSaveError" @busy="isSaving = $event" ref="invoiceSettingsForm"
                           :company="company"
                           :update-logo-url="urls.updateLogoUrl"
                           :update-signature-image-url="urls.updateSignatureImageUrl"
                           :on-update="onCompanyUpdate" edit-mode/>
    </fieldset>
    <fieldset :disabled="isSaving" class="company-section" id="wizard4">
      <legend>{{ $t("Emails") }}</legend>
      <p class="lead">{{ $t("How are the invoices sent") }}</p>
      <InvoiceEmailForm ref="invoiceEmailForm" :company="company" :on-update="onCompanyUpdate" edit-mode/>
    </fieldset>
  </template>

</template>

<script>

/* How does this thing work?
1. The main app.vue includes 4 components: CompanyForm, BankingForm, InvoiceSettingsForm, InvoiceEmailForm for
the for steps of the wizard. Actions on one component do not touch data for other components at the exception to
search company (see 4.)

2. In the mounted() section of the app.vue, the company object is initialized with the data from the server. The
incoming data is mapped to the local company object using the localToServerFieldMapping object (mostly because
the python serializers outputs snake_case whereas JS is more friendly with camelCase).

3. When the user hits a next/prev button, the component calls a callback function via @update (function is named
onCompanyUpdate here). The component will then fire a prev/next event, which modifies the stepIndex.

4. Selecting a company in the search box will trigger the update of the company object and its transmission to
components via the setCompany method.
 */

import CompanyForm from './components/CompanyForm.vue'
import {useI18n} from 'vue-i18n'
import CompanySearch from "@/components/CompanySearch.vue";
import BankingForm from "@/components/BankingForm.vue";
import InvoiceSettingsForm from "@/components/InvoiceSettingsForm.vue";
import InvoiceEmailForm from "@/components/InvoiceEmailForm.vue";
import {DIRECTION} from "./constants";

const WIZARD_FORM_REFS = ['companyForm', 'bankingForm', 'invoiceSettingsForm', 'invoiceEmailForm'];

// the four steps (creation) or sections (edition); labels are translation keys
const STEPS = [
  {index: 1, name: "Company", details: "Contact informations"},
  {index: 2, name: "Payment", details: "How you will get paid"},
  {index: 3, name: "Invoices", details: "What invoices will look like"},
  {index: 4, name: "Emails", details: "How are the invoices sent"},
];

const localToServerFieldMapping = {
  "zipCode": "zip_code",
  "additionalPhone": "additional_phone",

  "vatEnabled": "enable_vat",
  "vatId": "vat_id",
  "vatRate": "vat_rate",

  "hourlyRate": "default_hourly_rate",
  "paymentDelay": "payment_delay_days",

  "nameForBank": "name_for_bank",
  "swift": "bic",
  "showBankDetails": "show_bank_details",

  "contrastColor": "contrast_color",
  "invoiceNote": "invoice_note",
  "signatureText": "signature_text",
  "signatureImage": "signature_image",
  "thanksMessage": "thanks",
  "emailSignature": "email_signature",
  "fromEmail": "from_email",
  "bccEmail": "bcc_email",
};
const ServerToLocalFieldMapping = {};
for (const [key, value] of Object.entries(localToServerFieldMapping)) {
  ServerToLocalFieldMapping[value] = key;
}

export default {
  name: 'App',
  components: {
    CompanySearch,
    CompanyForm,
    BankingForm,
    InvoiceSettingsForm,
    InvoiceEmailForm,
  },
  data() {
    return {
      searchTerm: '',
      steps: STEPS,
      editMode: false,
      loaded: false,
      stepIndex: 1,
      pendingStep: null,
      stepsFinished: [true, false, false, false],
      isSaving: false,
      isLoading: false,
      loadFailed: false,
      saveError: '',
      company: {
        id: '',
        name: '',
        address: '',
        zipCode: '',
        city: '',
        country: 'CH',
        phone: '',
        additionalPhone: '',
        email: '',
        website: '',

        vatId: '',
        vatEnabled: true,
        vatRate: 0.081,

        hourlyRate: 0.0,
        paymentDelay: 30,

        iban: '',
        nameForBank: '',
        bank: '',
        swift: '',
        showBankDetails: true,

        logo: '',
        contrastColor: '#000000',
        invoiceNote: '',
        signatureText: '',
        signatureImage: '',
        thanksMessage: '',

        emailSignature: '',
        fromEmail: '',
        bccEmail: '',
      },
      userEmail: '',
      userName: '',
      urls: {
        companiesUrl: '',
        companyUpdateUrl: '',
        ibanUrl: '',
        successUrl: '',
        updateLogoUrl: '',
        updateSignatureImageUrl: '',
        newInvoiceUrl: '',
      }
    }
  },
  methods: {
    companyDetailLookupResult(company) {
      /* This method is called when the user selects a company from the search results, to update our local fields */
      this.company.name = company.name;
      this.company.address = company.address;
      this.company.country = company.country;
      this.company.city = company.city;
      this.company.zipCode = company.zip_code;
      this.company.vatId = company.vat_id;
      this.$refs.companyForm.setCompany(this.company);
      this.$refs.bankingForm?.setCompany(this.company);
    },
    stashCompany(fields) {
      /* values of a step left backwards while invalid: kept locally, unsaved, until the user comes back */
      Object.assign(this.company, fields);
    },
    createFirstInvoice() {
      window.location.href = `${this.urls.newInvoiceUrl}?company=${this.company.id}`;
    },
    async goToStep(target) {
      if (this.isSaving || this.isLoading || this.loadFailed || this.pendingStep !== null ||
          target === this.stepIndex || !this.stepsFinished[target - 1]) return;
      this.pendingStep = target;
      try {
        const direction = target < this.stepIndex ? DIRECTION.BACK : DIRECTION.FORWARD;
        await this.$refs[WIZARD_FORM_REFS[this.stepIndex - 1]].handleSubmit(direction);
      } finally {
        this.pendingStep = null;
      }
    },
    nextStep() {
      this.stepsFinished[this.stepIndex] = true;
      this.stepIndex = this.pendingStep || this.stepIndex + 1;
    },
    previousStep() {
      this.stepIndex = this.pendingStep || this.stepIndex - 1;
    },
    submit() {
      this.stepsFinished[3] = true;
      window.location.href = this.urls.successUrl;
    },
    async onCompanyUpdate(fields) {
      if (this.isSaving) return false;
      this.isSaving = true;
      this.saveError = "";
      let serverFields = {};
      for (const [field, value] of Object.entries(fields)) {
        this.company[field] = value; // update locally (for instant feedback, will be overwritten by server response)
        serverFields[localToServerFieldMapping[field] || field] = value // prepare server value
      }
      const url = this.company.id ? this.urls.companyUpdateUrl : this.urls.companiesUrl;

      const httpMethod = this.company.id ? 'patch' : 'post';
      try {
        const response = await this.$http[httpMethod](url, serverFields);
        this.setCompany(response.data);
        return true;
      } catch (error) {
        this.showSaveError(error);
        return false;
      } finally {
        this.isSaving = false;
      }
    },
    showSaveError() {
      this.saveError = this.$t('The company could not be saved. Your changes are still here. Please try again.');
    },

    cleanCompany(companyServerData) {
      return Object.fromEntries(
        Object.entries(companyServerData).map(([key, value]) => [ServerToLocalFieldMapping[key] || key, value])
      )
    },
    setCompany(companyServerData) {
      this.urls.companyUpdateUrl = this.urls.companiesUrl + companyServerData.id + '/';
      this.company = this.cleanCompany(companyServerData);
      this.company.fromEmail = this.defaultFromEmail;
      this.urls.updateLogoUrl = this.urls.companyUpdateUrl + 'update_logo/';
      this.urls.updateSignatureImageUrl = this.urls.companyUpdateUrl + 'update_signature_image/';
    },
    loadCompany() {
      this.isLoading = true;
      this.$http.get(this.urls.companyUpdateUrl).then(response => {
        this.setCompany(response.data);
        this.loaded = true;
      }).catch(() => {
        this.loadFailed = true;
        this.saveError = this.$t('The company could not be loaded. Reload the page to try again.');
      }).finally(() => { this.isLoading = false; });
    },
  },
  computed: {
    defaultFromEmail() {
      if (this.company.fromEmail) {
        return this.company.fromEmail;
      }
      if (this.userName) {
        return `${this.userName} <${this.userEmail}>`;
      }
      return this.userEmail;
    },
  },
  mounted() {
    const mainAppNode = this.$root.$el.parentElement;
    this.$i18n.locale = mainAppNode.getAttribute("data-language-code");

    this.urls.companiesUrl = mainAppNode.getAttribute('data-companies-url');
    this.urls.ibanUrl = mainAppNode.getAttribute('data-iban-url');
    this.urls.companyUpdateUrl = mainAppNode.getAttribute('data-company-update-url');
    this.urls.successUrl = mainAppNode.getAttribute('data-success-url');
    this.urls.newInvoiceUrl = mainAppNode.getAttribute('data-new-invoice-url');
    this.userEmail = mainAppNode.getAttribute('data-user-email');
    this.userName = mainAppNode.getAttribute('data-user-name');

    if (this.urls.companyUpdateUrl) {
      this.editMode = true;
      this.urls.updateLogoUrl = this.urls.companyUpdateUrl + 'update_logo/';
      this.urls.updateSignatureImageUrl = this.urls.companyUpdateUrl + 'update_signature_image/';
      this.loadCompany();
      this.stepsFinished = [true, true, true, true];
    }
  },
  setup() {
    const {t} = useI18n({
      inheritLocale: true,
      useScope: 'local'
    })
    return {t}
  }
}
</script>

<style>
input::placeholder {
  color: #aaaaaa !important;
}
</style>
