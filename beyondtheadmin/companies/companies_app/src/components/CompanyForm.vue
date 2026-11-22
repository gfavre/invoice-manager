<template>
  <div id="div_id_name" class="form-group">
    <label for="id_name" class="requiredField">
      {{ $t("Company name")}}<span class="asteriskField">*</span>
    </label>
    <div>
      <input type="text" maxlength="255" required="required" id="id_name" name="name"
             class="textinput textInput form-control"
             v-model="name"
             :class="{ 'is-invalid': v$.name.$error && submitAttempted }"
      />
      <span class="invalid-feedback" v-if="v$.name.$error">{{ $t("This field is required")}}</span>
    </div>
  </div>

  <div id="div_id_address" class="form-group">
    <label for="id_address" class="requiredField">{{ $t("Address")}}<span class="asteriskField">*</span></label>
    <div>
      <textarea name="address" cols="40" rows="2" id="id_address" class="textarea form-control"
                required="required" aria-describedby="hint_id_address"
                v-model="address"
                :class="{ 'is-invalid': v$.address.$error && submitAttempted }"
      ></textarea>
      <span class="invalid-feedback" v-if="v$.address.$error">{{ $t("This field is required")}}</span>
      <small id="hint_id_address" class="form-text text-muted">{{ $t("addressQrHelp") }}</small>
    </div>
  </div>

  <div class="form-row">
    <div class="col-md-4">
      <div id="div_id_country" class="form-group">
        <label for="id_country">{{ $t("Country")}}</label>
        <CountrySelect id="id_country" v-model="country"/>
      </div>

    </div>
    <div class="col-md-8">
      <city-auto-complete
          v-model:city="city"
          v-model:zipCode="zipCode"
          :city-label="$t('City')"
          :zip-code-label="$t('Postal code')"
          :zip-code-invalid="v$.zipCode.$error && submitAttempted"
          :city-invalid="v$.city.$error && submitAttempted"
          :required-message="$t('This field is required')"
      ></city-auto-complete>
    </div>
  </div>

  <div id="div_id_email" class="form-group">
    <label for="id_email">{{ $t("Email")}}</label>
    <input type="email" name="email" maxlength="254" id="id_email" class="emailinput form-control"
           v-model="email"
           :class="{ 'is-invalid': v$.email.$error && submitAttempted }"
    />
    <span class="invalid-feedback" v-if="v$.email.$error">{{ $t("Email address is invalid") }}</span>
  </div>

  <!-- secondary contact details, folded away unless filled in or wrong -->
  <details class="more-details" :open="moreDetailsOpen" @toggle="moreDetailsOpen = $event.target.open">
    <summary>{{ $t("More contact details") }}</summary>

    <div id="div_id_phone" class="form-group">
      <label for="id_phone">{{ $t("Phone number")}}</label>
      <input type="tel" maxlength="128" id="id_phone" class="textinput textInput form-control"
             v-model="phone" :class="{ 'is-invalid': v$.phone.$error && submitAttempted }"
      >
      <span class="invalid-feedback" v-if="v$.phone.$error">{{ $t("Phone number is invalid") }}</span>
    </div>

    <div id="div_id_additional_phone" class="form-group">
      <label for="id_additional_phone">{{ $t("Additional phone number")}}</label>
      <input type="tel" maxlength="128" id="id_additional_phone" class="textinput textInput form-control"
             v-model="additionalPhone"
             :class="{ 'is-invalid': v$.additionalPhone.$error && submitAttempted }"
      >
      <span class="invalid-feedback" v-if="v$.additionalPhone.$error">{{ $t("Phone number is invalid") }}</span>
    </div>

    <div id="div_id_website" class="form-group">
      <label for="id_website">{{ $t("Website")}}</label>
      <input type="url" name="website" maxlength="200" id="id_website" class="urlinput form-control"
             placeholder="https://example.com"
             v-model="website"
             :class="{ 'is-invalid': v$.website.$error && submitAttempted }"
      />
      <span class="invalid-feedback" v-if="v$.website.$error">{{ $t("websiteInvalid") }}</span>
    </div>
  </details>

  <div class="buttonHolder">
    <span class="save-status" role="status" v-if="justSaved">{{ $t("Saved") }}</span>
    <input type="submit" name="next-1" :value="editMode ? $t('Save') : $t('Next')" class="btn btn btn-primary white"
           @click="handleSubmit()">
  </div>
</template>

<script>
import { defineComponent } from 'vue'
import CityAutoComplete from "@/components/CityAutoComplete.vue";
import CountrySelect from "@shared/CountrySelect.vue";
import useValidate from '@vuelidate/core'
import { required, email, url } from '@vuelidate/validators'
import {isValidPhoneNumber} from 'libphonenumber-js';
import {SAVED_MESSAGE_DELAY} from "../constants";


const validatePhoneNumber = (value) => {
  if (!value) {
    return true;
  }
  return isValidPhoneNumber(value, 'CH');
}
export default defineComponent({
  name: "CompanyForm",
  components: {
    CityAutoComplete,
    CountrySelect,
  },
  emits: {
    next: null,
  },
  props:
    {
      company: {
        type: Object,
        required: true,
      },
      onUpdate: {
        type: Function,
        required: true
      },
      editMode: {
        type: Boolean,
        default: false,
      },
    },


  data() {
    return {
      cities: [],
      name: this.company.name,
      address: this.company.address,
      city: this.company.city,
      zipCode: this.company.zipCode,
      country: this.company.country,
      phone: this.company.phone,
      additionalPhone: this.company.additionalPhone,
      email: this.company.email,
      website: this.company.website,
      // the UID found in the company register is saved with this step (it is edited on the next one)
      vatId: this.company.vatId,

      moreDetailsOpen: Boolean(this.company.phone || this.company.additionalPhone || this.company.website),
      submitAttempted: false,
      justSaved: false,
      v$: useValidate(),
    };
  },

  methods: {
    focusFirstInvalidField() {
      this.$nextTick(() => {
        const invalidField = this.$el.parentElement.querySelector('.is-invalid');
        if (invalidField) invalidField.focus();
      });
    },
    setCompany(company){
      this.name = company.name;
      this.address = company.address;
      this.city = company.city;
      this.zipCode = company.zipCode;
      this.country = company.country;
      this.phone = company.phone;
      this.additionalPhone = company.additionalPhone;
      this.email = company.email;
      this.website = company.website;
      this.vatId = company.vatId;
      this.moreDetailsOpen = this.moreDetailsOpen || Boolean(company.phone || company.additionalPhone || company.website);
    },
    handleSubmit() {
      this.submitAttempted = true;
      return this.v$.$validate()
          .then(async (success) => {
            if (success) {
              const saved = await this.onUpdate({
                name: this.name,
                address: this.address,
                city: this.city,
                zipCode: this.zipCode,
                country: this.country,
                phone: this.phone,
                additionalPhone: this.additionalPhone,
                email: this.email,
                website: this.website,
                vatId: this.vatId,
              });
              if (!saved) return;
              if (this.editMode) {
                this.justSaved = true;
                setTimeout(() => { this.justSaved = false; }, SAVED_MESSAGE_DELAY);
              } else {
                this.$emit('next');
              }
            } else {
              if (this.v$.phone.$error || this.v$.additionalPhone.$error || this.v$.website.$error) {
                this.moreDetailsOpen = true;
              }
              this.focusFirstInvalidField();
            }
          });
    },
  },
  validations() {
    return {
      name: { required },
      // the QR-bill needs the creditor's address
      address: { required },
      zipCode: { required },
      city: { required },
      email: { email },
      website: { url },
      phone: { validatePhoneNumber },
      additionalPhone: { validatePhoneNumber },
    }
  }
});
</script>
