<template>
  <p v-if="isLoading" role="status">{{ $t('Loading…') }}</p>
  <div v-if="saveError" class="alert alert-danger" role="alert">{{ saveError }}</div>
  <fieldset :disabled="loadFailed || isSaving || isLoading" class="border-0 p-0 m-0">
  <div id="div_id_company" class="form-group" v-if="companies.length > 1">
    <label for="id_company_0" class=" requiredField">
      {{ $t('Client for')}}<span class="asteriskField">*</span>
    </label>
    <div>
      <div class="custom-control custom-radio custom-control-inline"
           v-for="cItem in companies" :key="cItem.id">
        <input type="radio" class="custom-control-input" name="company" required=""
               :value="cItem.id" :id="'company-' + cItem.id" v-model="company"
        />
        <label class="custom-control-label"
               :for="'company-' + cItem.id">
          {{ cItem.name }}
        </label>
      </div>
    </div>
    <hr>
  </div>

  <div id="div_id_client_type" class="form-group">
    <label for="id_client_type_0" class=" requiredField">
      {{ $t("Type of client") }}<span class="asteriskField">*</span>
    </label>
    <div>
      <div class="custom-control custom-radio custom-control-inline">
        <input type="radio" class="custom-control-input" name="client_type" value="company"
               id="id_client_type_0" required=""
               v-model="clientType"/>
        <label class="custom-control-label" for="id_client_type_0">
          <i class="bi bi-buildings"></i> {{ $t("Company") }}
        </label>
      </div>
      <div class="custom-control custom-radio custom-control-inline">
        <input type="radio" class="custom-control-input" name="client_type" value="person"
               id="id_client_type_1" required=""
               v-model="clientType"/>
        <label class="custom-control-label" for="id_client_type_1">
          <i class="bi bi-person-fill"></i>
          {{ $t("Person") }}
        </label>
      </div>
    </div>
  </div>

  <section v-show="isPerson">
    <fieldset class="border-left-info shadow" id="company_infos">
      <legend class=" mb-1">{{ $t("Person") }}</legend>
      <person-form ref="personForm"

                   @update:lastName="slugUpdate"></person-form>
    </fieldset>
  </section>

  <section v-show="isCompany">
    <fieldset class="border-left-primary shadow" id="company_infos">
      <legend class=" mb-1">{{ $t("Company") }}</legend>
      <company-form ref="companyForm"

                    @update:name="slugUpdate"></company-form>
    </fieldset>
  </section>

  <section>
    <fieldset class="border-left-success shadow ">
      <legend class=" mb-1">{{ $t("Invoices") }}</legend>
      <InvoiceForm ref="invoiceForm"

                   :company="selectedCompany"
                   :default-language="defaultLanguage"
                   :is-vat-enabled="vatEnabled"
                   :updated-slug="slug"></InvoiceForm>
    </fieldset>
  </section>

  <div class="buttonHolder">
    <button type="button" class="btn btn-primary" @click="saveClient">
      {{ isSaving ? $t('Saving…') : $t('Save client') }}
    </button>

  </div>
  </fieldset>
</template>

<script>
'use strict';

import PersonForm from '@/components/PersonForm.vue';
import CompanyForm from '@/components/CompanyForm.vue';
import InvoiceForm from "@/components/InvoiceForm.vue";
import {useI18n} from 'vue-i18n'


export default {
  name: 'App',
  components: {
    PersonForm,
    CompanyForm,
    InvoiceForm,

  },
  computed: {
    isCompany() {
      return this.clientType === 'company';
    },
    isPerson() {
      return this.clientType === 'person';
    },
    isFormComplete() {
      let dataForm = this.isPerson ? this.$refs.personForm : this.$refs.companyForm;
      return !!this.company && !!dataForm && !!this.$refs.invoiceForm &&
        dataForm.isFormComplete() && this.$refs.invoiceForm.isFormComplete();
    }
  },

  data() {
    return {
      clientType: 'company',
      slug: "",
      client: null,
      clientId: null,
      companies: [],
      company: "",
      selectedCompany: {},
      vatRate: 0,
      vatEnabled: true,

      isSaving: false,
      isLoading: true,
      loadFailed: false,
      saveError: '',
      defaultLanguage: '',
      urls: {
        clientCreateUrl: '',
        clientUpdateUrl: '',
        clientRedirectUrl: '',
        companiesUrl: '',
      },
      redirectToInvoice: false,
    }
  },
  methods: {
    focusFirstError(){
      const formInputs = document.querySelectorAll('input, select, textarea');
      const invalidInputs = Array.from(formInputs).filter(input => input.getClientRects().length && !input.validity.valid);
      invalidInputs.forEach(input => {
        input.classList.add('is-invalid');
      });
      const validInputs = Array.from(formInputs).filter(input => input.validity.valid);
      validInputs.forEach(input => {
        input.classList.remove('is-invalid');
      });
      invalidInputs[0]?.focus();
    },

    async saveClient() {
      if (this.loadFailed || this.isSaving || this.isLoading) return false;
      this.saveError = '';
      if (!this.isFormComplete) {
        this.saveError = this.$t('Check the highlighted fields before saving.');
        this.focusFirstError();
        return false;
      }
      this.isSaving = true;
      try {
        const contactForm = this.isPerson ? this.$refs.personForm : this.$refs.companyForm;
        const data = {
          company: this.company,
          client_type: this.clientType,
          ...contactForm.getData(),
          ...this.$refs.invoiceForm.getData(),
        };
        const response = this.clientId
          ? await this.$http.patch(this.urls.clientUpdateUrl, data)
          : await this.$http.post(this.urls.clientCreateUrl, data);
        this.clientId = response.data.id;
        this.urls.clientUpdateUrl = response.data.url;
        const target = new URL(this.urls.clientRedirectUrl, window.location.origin);
        if (this.redirectToInvoice) target.searchParams.set('client', this.clientId);
        window.location.href = target.href;
        return true;
      } catch (error) {
        this.saveError = this.$t('The client could not be saved. Your changes are still here. Please try again.');
        this.$refs.personForm.errors = error.response?.data || {};
        return false;
      } finally {
        this.isSaving = false;
      }
    },
    slugUpdate(name) {
      if (this.slug === "") {
        this.slug = name;
      }
    },
  },
  async mounted() {
    this.$i18n.locale = this.$el.parentNode.dataset.languageCode;
    this.defaultLanguage = this.$el.parentNode.dataset.languageCode;
    this.urls.clientCreateUrl = this.$el.parentNode.dataset.clientCreateUrl;
    this.urls.clientUpdateUrl = this.$el.parentNode.dataset.clientUpdateUrl;
    this.urls.clientRedirectUrl = this.$el.parentNode.dataset.clientRedirectUrl;
    this.urls.companiesUrl = this.$el.parentNode.dataset.companiesUrl;
    this.clientId = this.$el.parentNode.dataset.clientId;
    this.company = this.$el.parentNode.dataset.companyId || "";
    if (this.$el.parentNode.dataset.redirectToInvoice === '1') {
      this.redirectToInvoice = true;
    }

    try {
      await this.$http.get(this.urls.companiesUrl).then(response => {
        this.companies = response.data.results;
        if (this.companies.length === 1) {
          this.company = this.companies[0].id
        }
      });

      if (this.urls.clientUpdateUrl) {
        await this.$http.get(this.urls.clientUpdateUrl).then(response => {
          this.client = response.data;
          this.clientType = this.client.client_type;
          this.company = this.client.company;
          this.selectedCompany = this.companies.find(company => company.id === this.company);
          this.slug = this.client.slug;
          this.$refs.companyForm.setClient(this.client);
          this.$refs.invoiceForm.setClient(this.client);
          this.$refs.personForm.setClient(this.client);
        });
      }
    } catch (error) {
      this.loadFailed = true;
      this.saveError = this.$t('The client could not be loaded. Reload the page to try again.');
    } finally {
      this.isLoading = false;
    }
  },
  watch:{
    company(companyId) {
      this.selectedCompany = this.companies.find(company => company.id === companyId);
      if (this.selectedCompany !== undefined) {
        this.vatEnabled = this.selectedCompany.enable_vat;
        this.vatRate = this.selectedCompany.vat_rate;
      }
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
</style>
