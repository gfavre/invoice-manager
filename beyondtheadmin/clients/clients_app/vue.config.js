const { defineConfig } = require('@vue/cli-service')
const path = require('path');
const HtmlWebpackPlugin = require('html-webpack-plugin')

module.exports = defineConfig({
  filenameHashing: false,
  configureWebpack: {
    resolve: {
      alias: {
        // code shared by the Vue apps (countries, …)
        '@shared': path.join( __dirname, '../../_shared' ),
      }
    },
  },

  chainWebpack: config => {
    config.plugins.delete('html')
  },

  indexPath: path.resolve(__dirname, '../templates/', 'clients_app', 'index.html'),
  outputDir: path.resolve(__dirname, '../static/', 'clients_app'),
  publicPath: process.env.VUE_APP_STATIC_URL,

  transpileDependencies: true,

  pluginOptions: {
    i18n: {
      locale: 'fr',
      fallbackLocale: 'en',
      localeDir: 'locales',
      enableLegacy: false,
      runtimeOnly: false,
      compositionOnly: false,
      fullInstall: true
    }
  }
})
