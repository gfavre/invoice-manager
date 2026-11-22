<template>
  <select :id="id" class="custom-select" :value="modelValue" @change="$emit('update:modelValue', $event.target.value)">
    <option value="" v-if="!modelValue"></option>
    <option v-for="country in options.top" :key="country.code" :value="country.code">{{ country.name }}</option>
    <option disabled>──────────</option>
    <option v-for="country in options.rest" :key="country.code" :value="country.code">{{ country.name }}</option>
  </select>
</template>

<script>
// Countries named in the interface language (see countries.js), Switzerland and Liechtenstein first.
import {countryOptions} from "./countries";

export default {
  name: "CountrySelect",
  props: {
    modelValue: {type: String, default: ""},
    id: {type: String, required: true},
  },
  emits: ["update:modelValue"],
  computed: {
    options() {
      const locale = this.$i18n.locale;
      return countryOptions(typeof locale === "string" ? locale : locale.value);
    },
  },
};
</script>
