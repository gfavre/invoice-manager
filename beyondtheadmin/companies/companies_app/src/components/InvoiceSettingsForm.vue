<template>
  <nav class="toolbar" :aria-label="$t('Preview')">
    <div class="btn-group" role="group">
      <button
        type="button"
        class="btn"
        :class="{ active: activeSection === 'form' }"
        :aria-pressed="activeSection === 'form'"
        :aria-label="$t('Form only')"
        @click="setActiveSection('form')"
      >
        <i class="bi bi-pencil-fill"></i>
      </button>
      <button
        type="button"
        class="btn"
        v-if="canSplit"
        :class="{ active: activeSection === 'both' }"
        :aria-pressed="activeSection === 'both'"
        :aria-label="$t('Form and preview')"
        @click="setActiveSection('both')"
      >
        <i class="bi bi-layout-split"></i>
      </button>
      <button
        type="button"
        class="btn"
        :class="{ active: activeSection === 'preview' }"
        :aria-pressed="activeSection === 'preview'"
        :aria-label="$t('Preview only')"
        @click="setActiveSection('preview')"
      >
        <i class="bi bi-eye-fill"></i>
      </button>
    </div>
  </nav>

  <div class="form-container" ref="container" :class="activeSection" :style="gridStyle">
    <div v-show="activeSection === 'form' || activeSection === 'both'" class="invoice-form" ref="form">
      <FileInput v-model="logo" @input="handleLogoInput" :label="$t('Logo')"></FileInput>
      <p v-if="logoFileName"><i class="bi bi-file-earmark-image"></i> {{ logoFileName }}</p>

      <div id="div_id_contrast_color" class="form-group">
        <FormKit type="color"
                 :label="$t('Contrast color')"
                 validation="required"
                 v-model="contrastColor"></FormKit>
      </div>

      <div id="div_id_invoice_note" class="form-group">
        <label for="id_invoice_note">{{ $t("Notes") }}</label>
        <Editor v-model="invoiceNote"
                api-key="nf16mminr724hh5tj7jgizwldbt3wy1rhmriy9trfwefr4wq"
                :init="tinyMCEConfig"/>
        <small id="hint_id_invoice_note" class="form-text text-muted">
          {{ $t("Displayed between banking details and signature") }}
        </small>
      </div>

      <div id="div_id_thanks" class="form-group">
        <label for="id_thanks">{{ $t("Thanks") }}</label>
        <Editor v-model="thanksMessage"
                api-key="nf16mminr724hh5tj7jgizwldbt3wy1rhmriy9trfwefr4wq"
                :init="tinyMCEConfig"/>

        <small id="hint_id_thanks" class="form-text text-muted">
          {{ $t("thanksMessageHelptext") }}
        </small>
      </div>

      <div id="div_id_signature_text" class="form-group">
        <label for="id_signature_text">{{ $t("Signature (text)") }}</label>
        <input type="text" name="signature_text" maxlength="100" id="id_signature_text"
               class="textinput textInput form-control"
               v-model="signatureText">
      </div>

      <div id="div_id_signature_image" class="form-group">
        <FileInput v-model="signatureImage"
                   @input="handleSignatureImageInput"
                   :label="$t('Signature (image)')"></FileInput>
        <p v-if="signatureFileName"><i class="bi bi-file-earmark-image"></i> {{ signatureFileName }}</p>
      </div>



    </div>
    <div class="handle" ref="handle" @mousedown="startResizing" @click="toggleSection" :style="{cursor: handleCursor}">
      <i class="bi bi-arrow-left-right"></i>
    </div>
    <div v-show="activeSection === 'preview' || activeSection === 'both'" class="invoice-preview" ref="preview">
      <div class="a4-content" id="a4-content">
        <InvoicePreview :company="company"
                      :contrast-color="contrastColor" :invoice-note="invoiceNote"
                      :thanks-message="thanksMessage" :logo="logoUrl"
                      :signature-text="signatureText" :signature-image="signatureImageUrl"
        />
      </div>
    </div>
  </div>

  <div class="buttonHolder" v-if="editMode">
    <span class="save-status" role="status" v-if="justSaved">{{ $t("Saved") }}</span>
    <input type="button" :value="$t('Save')" class="btn btn btn-primary white"
           @click="handleSubmit(DIRECTION.STAY)"/>
  </div>
  <div class="buttonHolder" v-else>
    <input type="button" name="prev-3" :value="$t('Previous')" class="btn btn btn-secondary white"
           @click="handleSubmit(DIRECTION.BACK)"
    />
    <input type="submit" :value="$t('Next')" class="btn btn btn-primary white"
           @click="handleSubmit(DIRECTION.FORWARD)"
    />
  </div>

</template>

<script>
import Editor from '@tinymce/tinymce-vue'
import InvoicePreview from "@/components/InvoicePreview.vue";
import {useI18n} from 'vue-i18n'
import FileInput from './FileInput.vue';
import {DIRECTION, SAVED_MESSAGE_DELAY} from "../constants";

// below this width the form and the A4 preview cannot sit side by side
const SPLIT_VIEW_QUERY = '(min-width: 1200px)';
const splitViewQuery = () => (typeof window.matchMedia === 'function' ? window.matchMedia(SPLIT_VIEW_QUERY) : null);

export default {
  name: "InvoiceSettingsForm",
  components: {InvoicePreview, Editor, FileInput},
  props: {
    company: {
      type: Object,
      required: true,
    },
    updateLogoUrl: {
      type: String,
      required: true
    },
    updateSignatureImageUrl: {
      type: String,
      required: true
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

  emits: ["prev", "next", "error", "busy"],

  data: function () {
    return {
      logo: '',
      contrastColor: this.company.contrastColor || '#000000',
      invoiceNote: this.company.invoiceNote,
      thanksMessage: this.company.thanksMessage,
      signatureText: this.company.signatureText,
      signatureImage: '',

      activeSection: splitViewQuery()?.matches ? "both" : "form",
      canSplit: Boolean(splitViewQuery()?.matches),
      splitViewQuery: null,
      justSaved: false,
      DIRECTION,
      isResizing: false,
      startX: 0,
      containerWidth: 0,
      formWidth: 0,
      previewWidth: 0,
    }
  },
  computed: {
    logoUrl() {
      if (!this.logo || !this.logo[0] || !this.logo[0].type) {
        return this.company.logo;
      }
      return URL.createObjectURL(this.logo[0]);
    },
    logoFileName(){
      if (!this.logo || !this.logo[0] || !this.logo[0].type) {
        return this.$filename(this.company.logo);
      }
      return this.logo[0].name;
    },
    signatureImageUrl() {
      if (!this.signatureImage || !this.signatureImage[0] || !this.signatureImage[0].type) {
        return this.company.signatureImage;
      }
      return URL.createObjectURL(this.signatureImage[0]);
    },
    signatureFileName(){
      if (!this.signatureImage || !this.signatureImage[0] || !this.signatureImage[0].type) {
        return this.$filename(this.company.signatureImage);
      }
      return this.signatureImage[0].name;
    },

    tinyMCELang() {
      const {locale} = useI18n();
      switch (locale.value) {
        case 'de':
          return 'de';
        case 'fr':
          return 'fr_FR';
        case 'it':
          return 'it';
        default:
          return '';
      }
    },
    tinyMCEConfig() {
      let config = {
        height: '16em',
        menubar: false,
        plugins: [
          'lists', 'link', 'searchreplace'
        ],
        toolbar:
          'undo redo | bold italic underline strikethrough | forecolor |\
          bullist numlist outdent indent | removeformat'
      }
      let language = this.tinyMCELang
      if (language) {
        config.language = language
      }
      return config
    },
    gridStyle() {
      switch (this.activeSection) {
        case 'form':
          return {
            gridTemplateColumns: '1fr 24px 0',
          }
        case 'preview':
          return {
            gridTemplateColumns: '0 24px 1fr',
          }
        default:
          return {
            gridTemplateColumns: 'minmax(22rem, 1fr) 24px 1.6fr',
          }
      }
    },

    handleCursor() {
      return this.activeSection === 'both' ? 'col-resize' : 'pointer';
    },
  },
  mounted() {
    // the window gets narrower (rotated tablet, resized window): leave the split view
    this.splitViewQuery = splitViewQuery();
    this.splitViewQuery?.addEventListener('change', this.onSplitViewChange);
  },
  beforeUnmount() {
    this.splitViewQuery?.removeEventListener('change', this.onSplitViewChange);
  },
  methods: {
    onSplitViewChange(event) {
      this.canSplit = event.matches;
      if (!event.matches && this.activeSection === 'both') {
        this.setActiveSection('form');
      }
    },
    async uploadImage(url, file){
      const fileObj = file[0];
      if (!fileObj) {
        return;
      }
      await this.$http.put(url, fileObj, {
        headers: {
          'Content-Type': fileObj.type,
          'X-File-Name': fileObj.name,
        },
      });
    },
    async uploadLogo() {
      await this.uploadImage(this.updateLogoUrl, this.logo);
    },
    async uploadSignatureImage(){
      await this.uploadImage(this.updateSignatureImageUrl, this.signatureImage);
    },
    handleLogoInput(files) {
      this.logo = files;
    },
    handleSignatureImageInput(files) {
      this.signatureImage = files;
    },

    async handleSubmit(step) {
      const saved = await this.onUpdate({
        contrastColor: this.contrastColor,
        invoiceNote: this.invoiceNote,
        thanksMessage: this.thanksMessage,
        signatureText: this.signatureText,
      });
      if (!saved) return;
      this.$emit('busy', true);
      try {
      if (this.logo) {
        await this.uploadLogo();
      }
      if (this.signatureImage) {
        await this.uploadSignatureImage();
      }
      const backward = step === DIRECTION.BACK;
      if (step === DIRECTION.STAY) {
        this.justSaved = true;
        setTimeout(() => { this.justSaved = false; }, SAVED_MESSAGE_DELAY);
      } else if (backward) {
        this.$emit("prev");
      } else {
        this.$emit("next");
      }
      } catch (error) {
        this.$emit('error', error);
      } finally {
        this.$emit('busy', false);
      }
    },

    setActiveSection(section) {
      this.$refs.form.style = '';
      this.$refs.preview.style = '';
      this.activeSection = section;
    },
    startResizing(e) {
      if (!this.activeSection === 'both') {
        return;
      }
      this.isResizing = true;
      this.startX = e.clientX;
      this.containerWidth = this.$refs.container.offsetWidth;
      this.formWidth = this.$refs.form.offsetWidth;
      this.previewWidth = this.$refs.preview.offsetWidth;

      document.addEventListener("mousemove", this.resize);
      document.addEventListener("mouseup", this.stopResizing);
    },
    resize(e) {
      if (!this.isResizing) {
        return;
      }

      const delta = e.clientX - this.startX;
      const newFormWidth = this.formWidth + delta;
      const newPreviewWidth = this.previewWidth - delta;
      if (newFormWidth < 200 || newPreviewWidth < 200) {
        return;
      }
      this.$refs.form.style.width = `${newFormWidth}px`;
      this.$refs.preview.style.width = `${newPreviewWidth}px`;
    },
    stopResizing() {
      this.isResizing = false;
      this.formWidth = this.$refs.form.offsetWidth;
      this.previewWidth = this.$refs.preview.offsetWidth;
      document.removeEventListener("mousemove", this.resize);
      document.removeEventListener("mouseup", this.stopResizing);
    },
    toggleSection() {
      if (this.activeSection !== 'both') {
        this.setActiveSection('both');
      }
    }
  },
}
</script>


<style >
.tox.tox-tinymce {
  border: 1.5px solid #dcdad2;
  border-radius: 3px;
}

.tox.tox-tinymce .tox-editor-header {
  box-shadow: none !important;
  border-bottom: 1px solid #dcdad2 !important;
}

.tox-tinymce .tox-statusbar__branding {
  display: none;
}


</style>
<style scoped>

.toolbar {
  background-color: #f1f0eb;
  padding: 8px;
  border-radius: 6px;
  margin-bottom: 16px;
}

.toolbar .btn {
  background-color: transparent;
  border: 1.5px solid #142033;
  color: #142033;
  min-height: 44px;
  min-width: 44px;
    align-items: center;
  display: inline-flex;

}

.toolbar .btn.active {
  background-color: #142033;
  color: #fff;
}

.btn-group .bi {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  line-height: 1;
}

.btn-group .btn:not(:last-child) {
  border-top-right-radius: 0;
  border-bottom-right-radius: 0;
}

.btn-group .btn:not(:first-child) {
  margin-left: -1px;
  border-top-left-radius: 0;
  border-bottom-left-radius: 0;
}

.btn.active {
  background-color: #142033;
  color: #fff;
}

.form-container {
  display: grid;
  grid-template-areas: "form handle preview";
  position: relative;
}

.invoice-form {
  grid-area: form;
  overflow: hidden;
  resize: horizontal;
  min-width: 0;
  background-color: #fff;
  cursor: auto;
  padding: 0 1em;
  border-right: 1px solid #e6e4dd;
}

.handle {
  grid-area: handle;
  cursor: col-resize;
  width: 24px;
  height: 100%;
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  display: flex;
  padding-top: 10em;
  font-size: 0.8em;
  align-items: start;
  justify-content: center;
  color: #142033;

  border-left: 1px dashed #dcdad2;
}

.invoice-preview {
  grid-area: preview;
  overflow: hidden;
  resize: horizontal;
  min-width: 0;
  cursor: auto;
  border: 1px solid #e6e4dd;
  border-left: none;
  background-color: #f1f0eb;
}
.a4-content {
  width: 210mm;
  height: 297mm;
  margin: 0 auto;
  border: 1px #d3d3d3 solid;
  border-radius: 5px;
  background: white;
  box-shadow: 0 0 5px rgba(0, 0, 0, 0.1);
  transform: scale(0.8);
}

@media (max-width: 768px) {
  .form-container {
    grid-template-columns: 1fr;
    grid-template-areas:
      "form"
      "preview";
  }
  .invoice-form,
  .invoice-preview {
    resize: none;
  }
  .invoice-form {
    border-right: 0;
    padding: 0;
  }
  .handle {
    display: none;
  }
  /* the A4 page shrinks to the phone width instead of being cut */
  .a4-content {
    transform: none;
    zoom: 0.42;
  }
}
</style>
