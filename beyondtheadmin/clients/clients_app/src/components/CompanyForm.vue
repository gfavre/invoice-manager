<template>
  <div class="form-group register-search">
    <label for="id_register_search">{{ $t("Find the client in the commercial register") }}</label>
    <company-search
        input-id="id_register_search"
        described-by="hint_register_search"
        autocompleteUrl="/api/companies-search/"
        companyDetailUrl="/api/company-detail/"
        :placeholder="$t('Search on company register')"
        @callback="companyDetailLookupResult"></company-search>
    <small id="hint_register_search" class="form-text text-muted">{{ $t("clientRegisterSearchHelp") }}</small>
  </div>

  <div id="div_id_company_name" class="form-group">
    <label for="id_company_name" class="requiredField">
      {{ $t("Company name") }}
      <span class="asteriskField">*</span>
    </label>
    <textarea name="company_name" cols="40" rows="2" class="textarea form-control" id="id_company_name"
              v-model="name" required="required" @blur="nameChanged"></textarea>
  </div>
  <div id="div_id_address" class="form-group">
    <label for="id_company_address">{{ $t("Address") }}</label>
    <textarea name="address" cols="40" rows="2" class="textarea form-control" id="id_company_address"
              v-model="address"
    ></textarea>
  </div>
  <div class="form-row">
    <city-auto-complete
        v-model:city="city"
        v-model:zipcode="zipcode"
        id-prefix="company_"
        :city-label="$t('City')"
        :zipcode-label="$t('Postal code')"
    ></city-auto-complete>
  </div>
  <div class="form-group">
    <label for="id_company_country">{{ $t("Country") }}</label>
    <CountrySelect id="id_company_country" v-model="country"/>
  </div>
  <hr>
  <div class="form-row ">
    <div class="col-md-3">
      <div class="form-group">
        <label for="id_contact_salutation">{{ $t("Form of address") }}</label>
        <select name="salutation" class="select custom-select" id="id_contact_salutation"
                v-model="salutation" aria-describedby="hint_id_contact_salutation">
          <option value="">—</option>
          <option value="mr">{{ $t("Mr") }}</option>
          <option value="ms">{{ $t("Ms") }}</option>
        </select>
      </div>
    </div>
    <div class="col-md ">
      <div id="div_id_contact_first_name" class="form-group">
        <label for="id_contact_first_name">{{ $t("Contact's first name") }}</label>
        <input type="text" name="contact_first_name" maxlength="255"
                 class="textinput textInput form-control" id="id_contact_first_name"
                v-model="contactFirstName" ref="contactFirstName"
          />
      </div>
    </div>
    <div class="col-md ">
      <div id="div_id_contact_last_name" class="form-group">
        <label for="id_contact_last_name">{{ $t("Contact's last name") }}</label>
        <input type="text" name="contact_last_name" maxlength="255"
               class="textinput textInput form-control" id="id_contact_last_name"
               v-model="contactLastName"
        />
      </div>
    </div>
  </div>
  <small id="hint_id_contact_salutation" class="form-text text-muted mt-n2 mb-3">
    {{ $t("Used in formal emails (Mr Martin). Empty: first and last name") }}
  </small>
  <div id="div_id_contact_email" class="form-group">
    <label for="id_contact_email">{{ $t("Contact's email") }}</label>
    <input type="email" name="contact_email" maxlength="254"
           class="emailinput form-control" id="id_contact_email"
           v-model="contactEmail"
    />
  </div>
</template>

<script>
'use strict';

import CityAutoComplete from "@/components/CityAutoComplete.vue";
import CompanySearch from "@/components/CompanySearch.vue";
import CountrySelect from '@shared/CountrySelect.vue';
import { useI18n } from 'vue-i18n';

export default {
  name: "CompanyForm",
  components: {
    CompanySearch,
    CountrySelect,
    CityAutoComplete,
  },

  data() {
    return {
      name: "",
      salutation: "",
      address: "",
      country: "CH",
      zipcode: "",
      cities: [],
      city: "",
      contactFirstName: "",
      contactLastName: "",
      contactEmail: "",
    };
  },
  methods: {
    companyDetailLookupResult(company) {
      this.name = company.name;
      this.address = company.address;
      this.country = company.country;
      this.city = company.city;
      this.zipcode = company.zip_code;
      this.nameChanged();
      this.$refs.contactFirstName.focus();

    },
    isFormComplete(){
      return this.name.length > 0;
    },
    getData() {
      return {
        company_name: this.name,
        address: this.address,
        country: this.country,
        city: this.city,
        zip_code: this.zipcode,
        salutation: this.salutation,
        contact_first_name: this.contactFirstName,
        contact_last_name: this.contactLastName,
        contact_email: this.contactEmail,
        client_type: 'company',
      };
    },
    setClient(client){
      this.name = client.company_name;
      this.address = client.address;
      this.country = client.country;
      this.city = client.city;
      this.zipcode = client.zip_code;
      this.salutation = client.salutation || '';
      this.contactFirstName = client.contact_first_name;
      this.contactLastName = client.contact_last_name;
      this.contactEmail = client.contact_email;
    },
    onWindowClick(event) {
      if (this.$refs.dropdown && !this.$refs.dropdown.contains(event.target)) {
        this.cities = [];
      }
    },
    nameChanged(){
      this.$emit('update:name', this.name)
    }
  },
  setup(){
    const { t } = useI18n();
    return { t }
  }
}
</script>

<style scoped>

</style>
