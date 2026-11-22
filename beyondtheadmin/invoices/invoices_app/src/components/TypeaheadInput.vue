<template>
  <div class="typeahead-wrap" :class="containerClass">
    <div class="input-wrap">
      <input :id="inputId" type="text" class="form-control typeahead" autocomplete="off"
             role="combobox" aria-autocomplete="list" :aria-expanded="isDropdownOpen"
             :aria-controls="listId" :aria-activedescendant="activeOptionId"
             :aria-invalid="invalid || undefined" v-model="searchQuery"
             @input="searchItems" @focus="searchItems" @keydown="onKeydown"
             @blur="closeDropdown" />
      <i class="bi bi-search tp-icon search-icon" aria-hidden="true"></i>
      <button v-if="searchQuery" type="button" class="btn btn-link tp-icon clear-icon"
              :aria-label="$t('Clear selection')" @click="clearSearchQuery">×</button>
    </div>
    <ul v-if="isDropdownOpen" :id="listId" class="dropdown-menu show w-100" role="listbox">
      <li v-for="(item, index) in matchingItems" :id="optionId(index)" :key="item.id"
          role="option" :aria-selected="index === highlightedIndex" class="dropdown-item"
          :class="{ 'bg-light': index === highlightedIndex }"
          @mousedown.prevent @click="selectItem(item)">{{ item.name }}</li>
      <li v-if="!matchingItems.length" class="dropdown-item-text text-muted" role="presentation">
        {{ $t('No results found') }}
      </li>
    </ul>
  </div>
</template>

<script>
export default {
  inheritAttrs: false,
  props: {
    items: {type: Array, required: true},
    value: {type: String, default: ''},
    inputId: {type: String, required: true},
    isGrouped: {type: Boolean, default: false},
  },
  emits: ['select'],
  data() {
    return {searchQuery: this.value, isDropdownOpen: false, highlightedIndex: 0};
  },
  computed: {
    matchingItems() {
      const query = this.searchQuery.trim().toLocaleLowerCase();
      return this.items.filter(item => item.name.toLocaleLowerCase().includes(query));
    },
    invalid() {
      return String(this.$attrs.class || '').includes('is-invalid');
    },
    containerClass() {
      return [this.$attrs.class, {'grouped': this.isGrouped}];
    },
    listId() { return this.inputId + '-options'; },
    activeOptionId() {
      return this.isDropdownOpen && this.matchingItems[this.highlightedIndex]
        ? this.optionId(this.highlightedIndex) : undefined;
    },
  },
  methods: {
    optionId(index) { return this.inputId + '-option-' + index; },
    closeDropdown() { this.isDropdownOpen = false; },
    clearSearchQuery() {
      this.searchQuery = '';
      this.closeDropdown();
      this.$emit('select', null);
    },
    searchItems() {
      this.isDropdownOpen = true;
      this.highlightedIndex = 0;
      // Text that has not been selected must not retain a previous client ID.
      if (this.searchQuery !== this.value) this.$emit('select', null);
    },
    selectItem(item) {
      if (!item) return;
      this.searchQuery = item.name;
      this.closeDropdown();
      this.$emit('select', item);
    },
    onKeydown(event) {
      switch (event.key) {
        case 'ArrowDown':
          event.preventDefault();
          if (!this.isDropdownOpen) this.searchItems();
          else this.highlightedIndex = Math.min(this.highlightedIndex + 1, this.matchingItems.length - 1);
          break;
        case 'ArrowUp':
          event.preventDefault();
          this.highlightedIndex = Math.max(0, this.highlightedIndex - 1);
          break;
        case 'Enter':
          if (this.isDropdownOpen) {
            event.preventDefault();
            this.selectItem(this.matchingItems[this.highlightedIndex]);
          }
          break;
        case 'Tab':
        case 'Escape':
          this.closeDropdown();
          break;
      }
    },
  },
  watch: {
    value(newValue) { this.searchQuery = newValue; },
  },
};
</script>
<style scoped>
.typeahead-wrap { position: relative; }
.dropdown-menu { max-height: 15rem; overflow-y: auto; }
.dropdown-item { white-space: normal; }

.grouped {
  flex: 1 1 auto;
}
.grouped .form-control{
  border-top-right-radius: 0;
  border-bottom-right-radius: 0;
}
.bi {
  display: inline-block;
  font-size: 1rem;
  font-weight: 400;
  line-height: 1;
  text-align: center;
  white-space: nowrap;
  vertical-align: middle;
  user-select: none;
}
.dropdown-item {
  cursor: pointer;
}
.input-wrap {
  position: relative;
  width: 100%;
  box-sizing: unset;
}
.typeahead {
  padding-left: 35px;
}
.tp-icon {
  stroke: currentColor;
  fill: currentColor;
  stroke-width: 0;
  display: inline-block;
  box-sizing: content-box;
  font-size: 0.9rem;
  padding: 0 12px;
  width: auto;
  height: auto;
  color: #4a5363;
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
}
.search-icon {
  left: 0;
}
.clear-icon {
  min-height: 0;
  font-size: 1.25rem;
  color: #4a5363;
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
  cursor: pointer;
  right: 0;
}
.typeahead-wrap.is-invalid .form-control {
  border-color: var(--red);
  background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' fill='none' stroke='%23e74a3b' viewBox='0 0 12 12'%3e%3ccircle cx='6' cy='6' r='4.5'/%3e%3cpath stroke-linejoin='round' d='M5.8 3.6h.4L6 6.5z'/%3e%3ccircle cx='6' cy='8.2' r='.6' fill='%23e74a3b' stroke='none'/%3e%3c/svg%3e");
  background-repeat: no-repeat;
  background-position: right calc(0.375em + 0.1875rem) center;
  background-size: calc(0.75em + 0.375rem) calc(0.75em + 0.375rem);
  padding-right: calc(1.5em + 0.75rem)!important;
}

.typeahead-wrap.is-invalid .clear-icon {
  right: 1.25rem;
}

</style>
