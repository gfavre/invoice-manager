<template>
  <p v-if="isLoading" role="status">{{ $t('Loading…') }}</p>
  <p v-if="isSaving" role="status">{{ $t('Saving…') }}</p>
  <div v-if="saveError" class="alert alert-danger" role="alert">{{ saveError }}</div>

  <div class="card-header border-bottom">
    <!-- Wizard navigation-->
    <div class="nav nav-pills nav-justified flex-column flex-xl-row nav-wizard" id="wizard-steps" role="navigation" :aria-label="$t('Company settings')">
      <!-- Wizard navigation item 1-->

      <!-- find a way to add aria-selected="true" -->
      <button type="button" class="nav-item nav-link border-0"
         aria-controls="wizard1"
         :class="{'active': stepIndex === 1}" :disabled="loadFailed || isSaving || isLoading || !stepsFinished[0]" :aria-current="stepIndex === 1 ? 'step' : undefined" @click="goToStep(1)">
        <div class="wizard-step-icon">1</div>
        <div class="wizard-step-text">
          <div class="wizard-step-text-name">{{ $t("Company") }}</div>
          <div class="wizard-step-text-details">{{ $t("Contact informations") }}</div>
        </div>
      </button>
      <!-- Wizard navigation item 2-->
      <button type="button" class="nav-item nav-link border-0" id="wizard2-tab"
         aria-controls="wizard2"
         :class="{'active': stepIndex === 2, disabled: !stepsFinished[1]}" :disabled="loadFailed || isSaving || isLoading || !stepsFinished[1]" :aria-current="stepIndex === 2 ? 'step' : undefined" @click="goToStep(2)">
        <div class="wizard-step-icon">2</div>
        <div class="wizard-step-text">
          <div class="wizard-step-text-name">{{ $t("Payment") }}</div>
          <div class="wizard-step-text-details">{{ $t("How you will get paid") }}</div>
        </div>
      </button>
      <!-- Wizard navigation item 3-->
      <button type="button" class="nav-item nav-link border-0" id="wizard3-tab"
         aria-controls="wizard3"
         :class="{'active': stepIndex === 3, disabled: !stepsFinished[2]}" :disabled="loadFailed || isSaving || isLoading || !stepsFinished[2]" :aria-current="stepIndex === 3 ? 'step' : undefined" @click="goToStep(3)">
        <div class="wizard-step-icon">3</div>
        <div class="wizard-step-text">
          <div class="wizard-step-text-name">{{ $t("Invoices") }}</div>
          <div class="wizard-step-text-details">{{ $t("What invoices will look like") }}</div>
        </div>
      </button>

       <button type="button" class="nav-item nav-link border-0" id="wizard3-tab"
         aria-controls="wizard3"
         :class="{'active': stepIndex === 4, disabled: !stepsFinished[3]}" :disabled="loadFailed || isSaving || isLoading || !stepsFinished[3]" :aria-current="stepIndex === 4 ? 'step' : undefined" @click="goToStep(4)">
        <div class="wizard-step-icon">4</div>
        <div class="wizard-step-text">
          <div class="wizard-step-text-name">{{ $t("Emails") }}</div>
          <div class="wizard-step-text-details">{{ $t("How are the invoices sent") }}</div>
        </div>
      </button>


    </div>
  </div>

  <fieldset :disabled="loadFailed || isSaving || isLoading" class="border-left-info shadow" id="wizard1" v-if="stepIndex === 1">
    <legend>{{ $t("Step 1") }}</legend>
    <p class="lead">{{ $t("Setup your company's contact informations") }}</p>
    <div class="form-group">
      <company-search
          autocompleteUrl="/api/companies-search/"
          companyDetailUrl="/api/company-detail/"
          :placeholder="$t('Search on company register')"
          @callback="companyDetailLookupResult"></company-search>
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

const WIZARD_FORM_REFS = ['companyForm', 'bankingForm', 'invoiceSettingsForm', 'invoiceEmailForm'];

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
        country: '',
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
    async goToStep(target) {
      if (this.isSaving || this.isLoading || this.loadFailed || this.pendingStep !== null ||
          target === this.stepIndex || !this.stepsFinished[target - 1]) return;
      this.pendingStep = target;
      try {
        await this.$refs[WIZARD_FORM_REFS[this.stepIndex - 1]].handleSubmit(-1);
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
        const company = response.data;
        this.setCompany(company);
        this.$refs.companyForm.setCompany(this.company);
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
    this.userEmail = mainAppNode.getAttribute('data-user-email');
    this.userName = mainAppNode.getAttribute('data-user-name');

    if (this.urls.companyUpdateUrl) {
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
