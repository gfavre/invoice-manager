<template>
  <div class="form-row">
    <div class="col-4 col-md-3">
      <div id="div_id_zip_code" class="form-group">
        <label for="id_zip_code" class="requiredField">{{ zipCodeLabel }}<span class="asteriskField">*</span></label>
        <div class="input-group">
          <input type="text" name="zip_code" maxlength="10" required="required" inputmode="numeric"
                 class="textinput textInput form-control" id="id_zip_code"
                 :class="{ 'is-invalid': zipCodeInvalid }"
                 @input="onZipCodeInput" v-model="localZipCode">
          <span class="invalid-feedback" v-if="zipCodeInvalid">{{ requiredMessage }}</span>
          <ul class="dropdown-menu  shadow" :class="{show: isCitiesDropdownVisible}" ref="dropdown">
            <li v-for="city in cities" :key="city">
              <button type="button" class="dropdown-item" @click="onCitySelected(city)">{{ city }}</button>
            </li>
          </ul>
        </div>
      </div>
    </div>
    <div class="col-8 col-md-9">
      <div id="div_id_city" class="form-group">
        <label for="id_city" class="requiredField">{{ cityLabel }}<span class="asteriskField">*</span></label>
        <input type="text" name="city" maxlength="255" required="required" class="textinput textInput form-control" id="id_city"
               :class="{ 'is-invalid': cityInvalid }"
               v-model="localCity">
        <span class="invalid-feedback" v-if="cityInvalid">{{ requiredMessage }}</span>
      </div>
    </div>
  </div>
</template>

<script>
import {cityFromZip} from "swiss-zipcodes";

export default {
  name: "CityAutoComplete.vue",
  props: {
    zipCode: String,
    city: String,
    zipCodeLabel: {
      type: String,
      required: true,
    },
    cityLabel:  {
      type: String,
      required: true,
    },
    zipCodeInvalid: {
      type: Boolean,
      default: false,
    },
    cityInvalid: {
      type: Boolean,
      default: false,
    },
    requiredMessage: {
      type: String,
      default: "",
    },
  },
  computed: {
    isCitiesDropdownVisible() {
      return this.cities.length > 0;
    },
  },
  data() {
    return {
      localCity: this.city,
      localZipCode: this.zipCode,
      cities: [],
    };
  },

  methods: {
    onCitySelected(city) {
      this.localCity = city;
      this.cities = [];
    },
    onZipCodeInput() {
      if (this.localCity !== '') {
        return;
      }

      if (this.localZipCode.length < 3) {
        return;
      }
      this.cities = cityFromZip(this.localZipCode);
      if (this.cities.length === 1) {
        this.localCity = this.cities[0];
        this.cities = [];
      }
    },
    onWindowClick(event) {
      if (this.$refs.dropdown && !this.$refs.dropdown.contains(event.target)) {
        this.cities = [];
      }
    },
  },
  watch: {
    localCity(val) {
      this.$emit('update:city', val);
    },
    localZipCode(val) {
      this.$emit('update:zipCode', val);
    },
    city(newParentCity){
      this.localCity = newParentCity;
    },
    zipCode(newParentZipCode){
      this.localZipCode = newParentZipCode;
    }

  },
  mounted() {
    window.addEventListener('click', this.onWindowClick);
  },
  beforeUnmount() {
    window.removeEventListener('click', this.onWindowClick);
  },
}
</script>

<style scoped>

</style>
