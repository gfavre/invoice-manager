<template>
  <div class="form-row">
    <div class="col-md">
      <div id="div_id_enable_vat" class="form-check">
        <input class="form-check-input" type="checkbox" id="vatCheckbox" v-model="vatEnabled">
        <label for="vatCheckbox">{{ $t("Enable VAT calculation") }}</label>
      </div>
    </div>
    <div class="col-md" v-if="vatEnabled">
      <div id="div_id_vat_rate" class="form-group">
        <label for="id_vat_rate" class="">{{ $t('VAT rate') }}</label>
        <div class="input-group">
          <input type="text" id="id_vat_rate" class="form-control"
                 v-model="vatRatePercent" @input="validateFloatValue">
          <div class="input-group-append">
            <span class="input-group-text">%</span>
          </div>
        </div>
      </div>
    </div>
    <div class="col-md" v-else></div>
  </div>
  <div id="div_id_vat_id" class="form-group">
    <label for="id_vat_id">{{ $t("VAT ID") }}</label>
    <input type="text" name="vatId" maxlength="20" id="id_vat_id" class="textinput textInput form-control"
           placeholder="CHE-123.456.789"
           v-model="vatId"/>
    <small id="emailHelp" class="form-text text-muted">
      {{ $t("vatNumberHelptext") }}
    </small>

  </div>
  <hr>
  <h4>{{ $t("Payment defaults") }}</h4>
  <p>{{ $t("paymentDefaultsText") }}</p>
  <div class="form-row">
    <div class="col-md ">
      <div id="div_id_default_hourly_rate" class="form-group">
        <label for="id_default_hourly_rate" class=" requiredField">
          {{ $t('Default hourly rate') }}<span class="asteriskField">*</span>
        </label>
        <div class="input-group">
          <input type="number" name="default_hourly_rate" step="0.01"
                 class="numberinput form-control" required="" id="id_default_hourly_rate"
                 v-model.number="hourlyRate"
          >
        </div>
      </div>
    </div>
    <div class="col-md">
      <div id="div_id_payment_delay_days" class="form-group">
        <label for="id_payment_delay_days" class="requiredField">
          {{ $t('Payment delay') }}<span class="asteriskField">*</span>
        </label>
        <input type="number" name="payment_delay_days" class="numberinput form-control"
               required="" id="id_payment_delay_days"
               v-model="paymentDelay"
        >
        <small id="hint_id_payment_delay_days" class="form-text text-muted">
          {{ $t('Default delay in days to due date') }}
        </small>
      </div>
    </div>
  </div>
  <hr>

  <h4>{{ $t("Banking informations") }}</h4>
  <div class="form-row">
    <div class="col-md-6">
      <div id="div_id_iban" class="form-group">
        <label for="id_iban">IBAN<span class="asteriskField">*</span></label>
        <input type="text" name="iban" maxlength="42" id="id_iban"
               class="textinput textInput form-control mono"
               placeholder="CH12 1234 5678 9012 3456 7"
               required="required" autocomplete="off" spellcheck="false"
               aria-describedby="hint_id_iban"
               v-model="iban" :class="classIbanValid" @blur="ibanTouched = true"
        >
        <span class="invalid-feedback" v-if="ibanMessage">{{ ibanMessage }}</span>
        <span class="valid-feedback" v-if="ibanValid === true && bankName">{{ $t("Valid IBAN") }} · {{ bankName }}</span>
        <small id="hint_id_iban" class="form-text text-muted">
          {{ $t("Often displayed on the back of your bank card, or in your ebanking") }}
        </small>
      </div>
    </div>
    <div class="col-md-6">
      <div id="div_id_name_for_bank" class="form-group">
        <label for="id_name_for_bank">
          {{ $t("Bank account's owner name") }}<span class="asteriskField">*</span>
        </label>
        <input type="text" name="nameForBank" maxlength="255" id="id_name_for_bank"
               class="textinput textInput form-control"
               required="required"
               v-model="nameForBank" ref="nameForBankField"
               :class="{ 'is-invalid': v$.nameForBank.$error }"
        >
        <span class="invalid-feedback" v-if="v$.nameForBank.$error">{{ $t("This field is required") }}</span>

      </div>
    </div>
  </div>

  <div class="form-row">
    <div class="col-9">
      <div id="div_id_bank" class="form-group">
        <label for="id_bank">{{ $t("Bank") }}</label>
        <textarea name="bank" cols="40" rows="3" id="id_bank" class="textarea form-control"
                  v-model="bank"
        ></textarea>
      </div>
    </div>
    <div class="col">
      <div id="div_id_bic" class="form-group">
        <label for="id_bic">BIC</label>
        <input type="text" name="swift" maxlength="11" id="id_bic" class="textinput textInput form-control"
               v-model="swift"
        >
      </div>
    </div>
  </div>

  <div class="form-row">
    <div class="col-md">
      <div id="div_id_show_bank_details" class="form-check">
        <input class="form-check-input" type="checkbox" id="showBankDetailsCheckbox" v-model="showBankDetails">
        <label for="showBankDetailsCheckbox">{{ $t("Show bank details on invoice") }}</label>
      </div>
      <small class="form-text text-muted">
        {{ $t("The QR-bill payment slip always includes them regardless of this setting") }}
      </small>
    </div>
  </div>

  <div class="buttonHolder" v-if="editMode">
    <span class="save-status" role="status" v-if="justSaved">{{ $t("Saved") }}</span>
    <input type="button" :value="$t('Save')" class="btn btn btn-primary white"
           @click="handleSubmit(DIRECTION.STAY)">
  </div>
  <template v-else>
    <div class="buttonHolder">
      <input type="button" name="prev-2" :value="$t('Previous')" class="btn btn btn-secondary white"
             @click="handleSubmit(DIRECTION.BACK)"
      >
      <input type="button" name="next-2" :value="$t('Next')" class="btn btn btn-primary white"
             @click="handleSubmit(DIRECTION.FORWARD)"
      >
    </div>
    <!-- the look of invoices and the emails have sensible defaults: one can start invoicing now -->
    <div class="finish-later">
      <p>{{ $t("finishLaterHelp") }}</p>
      <button type="button" class="btn btn-link" @click="handleSubmit(DIRECTION.FINISH)">
        {{ $t("Save and create my first invoice") }}
      </button>
    </div>
  </template>
</template>

<script>
import Decimal from 'decimal.js';
import {required} from '@vuelidate/validators'
import useValidate from "@vuelidate/core";
import {DIRECTION, SAVED_MESSAGE_DELAY} from "../constants";

// shortest IBAN in use (Norway); Swiss and Liechtenstein IBANs have 21 characters
const IBAN_MIN_LENGTH = 15;
// wait for the user to pause typing before asking the server
const IBAN_LOOKUP_DELAY = 400;

const compactIban = (value) => (value || '').replace(/\s/g, '').toUpperCase();

export default {
  name: "BankingForm",
  props: {
    company: {
      type: Object,
      required: true,
    },
    ibanUrl: {
      type: String,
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
  emits: ["prev", "next", "stash", "finish"],
  data() {
    return {
      vatId: this.company.vatId,
      vatEnabled: this.company.vatEnabled,
      vatRate: this.company.vatRate,
      vatRatePercent: this.company.vatRate * 100,

      paymentDelay: this.company.paymentDelay,
      hourlyRate: this.company.hourlyRate,

      iban: this.company.iban,
      nameForBank: this.company.nameForBank ? this.company.nameForBank : this.company.name,
      bank: this.company.bank,
      swift: this.company.swift,
      showBankDetails: this.company.showBankDetails,

      // true / false once the server checked it, undefined while unknown
      ibanValid: undefined,
      ibanTouched: false,
      ibanLookupTimer: null,
      ibanLookupSequence: 0,
      submitAttempted: false,
      justSaved: false,
      DIRECTION,
      v$: useValidate(),
    };
  },
  computed: {
    ibanTooShort() {
      const length = compactIban(this.iban).length;
      return length > 0 && length < IBAN_MIN_LENGTH;
    },
    showIbanErrors() {
      return this.ibanTouched || this.submitAttempted;
    },
    ibanMessage() {
      if (this.ibanValid === false) return this.$t("The IBAN seems invalid");
      if (!this.showIbanErrors) return "";
      if (!compactIban(this.iban)) return this.$t("This field is required");
      if (this.ibanTooShort) return this.$t("The IBAN is too short");
      return "";
    },
    classIbanValid() {
      if (this.ibanMessage) return 'is-invalid';
      if (this.ibanValid === true) return 'is-valid';
      return '';
    },
    bankName() {
      return (this.bank || '').split('\n')[0];
    },
  },
  methods: {
    focusFirstInvalidField() {
      this.$nextTick(() => {
        const invalidField = this.$el.parentElement.querySelector('.is-invalid');
        if (invalidField) invalidField.focus();
      });
    },
    scheduleIbanLookup() {
      clearTimeout(this.ibanLookupTimer);
      this.ibanValid = undefined;
      if (compactIban(this.iban).length < IBAN_MIN_LENGTH) return;
      this.ibanLookupTimer = setTimeout(this.ibanLookup, IBAN_LOOKUP_DELAY);
    },
    async ibanLookup() {
      if (!this.ibanUrl) {
        console.error('ibanUrl is not defined')
        return;
      }
      // only the answer to the latest request counts (typing sends several)
      const sequence = ++this.ibanLookupSequence;
      let result;
      try {
        const response = await fetch(`${this.ibanUrl}?q=${encodeURIComponent(compactIban(this.iban))}`);
        if (!response.ok) return;  // the check is unavailable: neither valid nor invalid
        result = await response.json();
      } catch (error) {
        return;
      }
      if (sequence !== this.ibanLookupSequence) return;
      this.ibanValid = result.valid === true ? true : (result.valid === false ? false : undefined);
      if (this.ibanValid && result.bank) {
        this.bank = `${result.bank.name}
${result.bank.address}
${result.bank.zip_code} ${result.bank.city}`;
        this.swift = result.bank.swift;
      } else if (this.ibanValid === false) {
        this.bank = '';
        this.swift = '';
      }
    },
    fields() {
      return {
        vatId: this.vatId,
        vatEnabled: this.vatEnabled,
        vatRate: this.vatRate,

        paymentDelay: this.paymentDelay,
        hourlyRate: this.hourlyRate,

        iban: this.iban,
        nameForBank: this.nameForBank,
        bank: this.bank,
        swift: this.swift,
        showBankDetails: this.showBankDetails,
      };
    },
    async handleSubmit(direction) {
      this.submitAttempted = true;
      const valid = await this.v$.$validate() && !this.ibanMessage;
      const backward = direction === DIRECTION.BACK;
      if (!valid) {
        if (backward) {
          // going back never gets stuck on a wrong IBAN: the values wait here, unsaved
          this.$emit('stash', this.fields());
          this.$emit('prev');
          return;
        }
        this.focusFirstInvalidField();
        return;
      }
      const saved = await this.onUpdate(this.fields());
      if (!saved) return;
      if (direction === DIRECTION.STAY) {
        this.justSaved = true;
        setTimeout(() => { this.justSaved = false; }, SAVED_MESSAGE_DELAY);
      } else if (direction === DIRECTION.FINISH) {
        this.$emit('finish');
      } else if (backward) {
        this.$emit('prev');
      } else {
        this.$emit('next');
      }
    },
    setCompany(company) {
      /* Data used by this component has been updated on the app.vue, we need to update our data. This occurs when
      the user selected a company from the search dropdown results. In this case data is received via a webservice
      */
      this.vatId = this.vatId ? this.vatId : company.vatId;

      this.bank = this.bank ? this.bank : company.bank;
      this.swift = this.swift ? this.swift : company.swift;
      this.iban = this.iban ? this.iban : company.iban;
      if (!this.nameForBank) {
        this.nameForBank = company.nameForBank ? company.nameForBank : company.name;
      }
    },
    validateFloatValue() {
      // Remove any non-digit or non-decimal characters
      let value = this.vatRatePercent.replace(/[^0-9.]/g, '');

      // Only allow one decimal point
      const decimalIndex = value.indexOf('.');
      if (decimalIndex !== -1) {
        value = value.slice(0, decimalIndex + 1) + value.slice(decimalIndex + 1).replace(/\./g, '');
      }
      this.vatRatePercent = value;
      return value;
    }

  },

  validations() {
    return {
      iban: {required},
      nameForBank: {required},
    }
  },
  mounted() {
    // a saved or stashed IBAN is checked again, so a wrong one is marked straight away
    if (this.iban) this.scheduleIbanLookup();
  },
  beforeUnmount() {
    clearTimeout(this.ibanLookupTimer);
  },
  watch: {
    iban: function () {
      this.scheduleIbanLookup();
    },
    vatRatePercent: function (value) {
      // Convert the value to a float and use toFixed(2) to limit decimal places to 4
      const decimalValue = new Decimal(value / 100);
      this.vatRate = decimalValue.toFixed(4);
    }
  }

}
</script>

<style scoped>
h4 {
  font-size: 1.3rem;
}
</style>
