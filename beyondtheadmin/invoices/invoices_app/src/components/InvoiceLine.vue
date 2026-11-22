<template>
  <div class="row invoice-line">
    <div class="col-12 col-xl-4">
      <label :for="'description-' + line.uid" class="form-label">
        {{$t("Description")}}<span class="asteriskField">*</span>
      </label>
      <textarea class="form-control" rows="2"
                :id="'description-' + line.uid"
                v-model="localDescription" required ref="firstLineField"
                :class="{'is-invalid': v$.localDescription.$error}"
                @input="updateLine"
      ></textarea>
      <span class="invalid-feedback" v-if="v$.localDescription.$error">{{ $t("This field is required") }}</span>
    </div>
    <div class="col-6 col-md">
      <label :for="'quantity-' + line.uid" class="form-label">
        {{$t("Quantity")}}<span class="asteriskField">*</span>
      </label>
      <input type="number" class="form-control" step="any"
             :id="'quantity-' + line.uid" v-model.number="localQuantity"
             :class="{'is-invalid': v$.localQuantity.$error}"
             @input="updateLine"
      />
       <span class="invalid-feedback" v-if="v$.localQuantity.required.$invalid">
         {{ $t("This field is required") }}
       </span>
       <span class="invalid-feedback" v-if="v$.localQuantity.minValue.$invalid">
         {{ $t("Should be > 0") }}
       </span>
    </div>
    <div class="col-6 col-md">
      <label :for="'unit-' + line.uid" class="form-label">
        {{$t("Unit")}}<span class="asteriskField">*</span>
      </label>
      <select class="custom-select"
              v-model="localUnit" :id="'unit-' + line.uid"
              :class="{'is-invalid': v$.localUnit.$error}"
              @change="updateLine"
      >
        <option value="h">{{ $t('Hour') }}</option>
        <option value="nb">{{$t("Number")}}</option>
      </select>
      <span class="invalid-feedback" v-if="v$.localUnit.required.$invalid">
        {{ $t("This field is required") }}
      </span>
    </div>
    <div class="col-6 col-md">
      <label :for="'price-' + line.uid" class="form-label">
        {{$t("Unit price")}}<span class="asteriskField">*</span>
      </label>
      <input type="number" class="form-control" step="0.01"
             v-model.number="localPrice" :id="'price-' + line.uid"
              :class="{'is-invalid': v$.localPrice.$error}"
             @input="updateLine"
      />
      <span class="invalid-feedback" v-if="v$.localPrice.required.$invalid">
        {{ $t("This field is required") }}
      </span>
    </div>
    <div class="col-6 col-md">
      <label class="form-label" :for="'total-' + line.uid">
        {{ $t("Total" )}}
      </label>
      <output class="form-text total" :id="'total-' + line.uid">{{ $formatAmount(total) }}</output>
    </div>
    <div class="col-6 col-md">
      <button type="button" class="btn btn-link remove-line" @click="removeLine()">
        <i class="bi bi-trash" aria-hidden="true"></i> {{ $t("Remove") }}
      </button>
    </div>
  </div>
</template>

<script>
import { useI18n } from 'vue-i18n';
import { useVuelidate } from '@vuelidate/core'
import {required, minValue} from '@vuelidate/validators'

export default {
  props: {
    line: {
      type: Object,
      required: false,
    }
  },
  data() {
    return {
      localDescription: this.line?.description || '',
      localQuantity: this.line?.quantity || 0,
      localUnit: this.line?.unit || 'h',
      localPrice: this.line?.price_per_unit || 0,
    };
  },
  computed: {
    total() {
      return Math.round(this.localQuantity * this.localPrice * 100) / 100;
    },
  },
  methods: {
    async removeLine() {
      this.$emit('remove');
    },
    focus() {
      this.$refs.firstLineField.focus();
    },
    updateLine() {
     this.$emit('update-line', {
        id: this.line.id,
        description: this.localDescription,
        quantity: this.localQuantity,
        unit: this.localUnit,
        price_per_unit: this.localPrice,
        uid: this.line.uid,
        total: this.total,
      }
     );
    },
  },
  validations: {
    localDescription: { required },
    localQuantity: { required, minValue: minValue(0.1) },
    localUnit: { required },
    localPrice: { required },
  },
  setup(){
    const { t } = useI18n();
    return {
      t,
      v$: useVuelidate(),
    }
  }
};

</script>
