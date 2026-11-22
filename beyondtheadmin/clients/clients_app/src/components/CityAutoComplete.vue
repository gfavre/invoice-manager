<template>
  <div class="col-4 col-md-3">
    <div class="form-group">
      <label :for="`id_${idPrefix}zip_code`">{{ zipcodeLabel }}</label>
      <div class="input-group">
        <input type="text" name="zip_code" maxlength="10"
               class="textinput textInput form-control" :id="`id_${idPrefix}zip_code`" inputmode="numeric"
               @input="onZipcodeInput" v-model="localZipcode">
        <ul class="dropdown-menu  shadow" :class="{show: isCitiesDropdownVisible}" ref="dropdown">
          <li v-for="city in cities" :key="city">
            <button type="button" class="dropdown-item" @click="onCitySelected(city)">{{ city }}</button>
          </li>
        </ul>
      </div>
    </div>
  </div>
  <div class="col-8 col-md-9">
    <div class="form-group">
      <label :for="`id_${idPrefix}city`">{{ cityLabel }}</label>
      <input type="text" name="city" maxlength="255" class="textinput textInput form-control" :id="`id_${idPrefix}city`"
             v-model="localCity">
    </div>
  </div>
</template>

<script>
import {cityFromZip} from "swiss-zipcodes";

export default {
  name: "CityAutoComplete.vue",
  props: {
    // the person and company forms are both in the page: their ids must differ
    idPrefix: {
      type: String,
      default: "",
    },
    zipcode: String,
    city: String,
    zipcodeLabel: {
      type: String,
      required: true,
    },
    cityLabel:  {
      type: String,
      required: true,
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
      localZipcode: this.zipcode,
      cities: [],
    };
  },

  methods: {
    onCitySelected(city) {
      this.localCity = city;
      this.cities = [];
    },
    onZipcodeInput() {
      if (this.localCity !== '') {
        return;
      }

      if (this.localZipcode.length < 3) {
        return;
      }
      this.cities = cityFromZip(this.localZipcode);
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
    localZipcode(val) {
      this.$emit('update:zipcode', val);
    },
    city(newParentCity){
      this.localCity = newParentCity;
    },
    zipcode(newParentZipcode){
      this.localZipcode = newParentZipcode;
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
