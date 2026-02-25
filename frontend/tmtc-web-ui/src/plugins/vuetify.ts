// plugins/vuetify.ts - Vuetify configuration

import { createVuetify } from 'vuetify'
import '@mdi/font/css/materialdesignicons.css'
import 'vuetify/styles'

const tmtcDark = {
  dark: true,
  colors: {
    background: '#121212',
    surface: '#1E1E1E',
    'surface-variant': '#2C2C2C',
    'on-surface-variant': '#EEEEEE',
    primary: '#2196F3',
    'primary-darken-1': '#1976D2',
    secondary: '#00BCD4',
    'secondary-darken-1': '#0097A7',
    error: '#FF5252',
    info: '#2196F3',
    success: '#4CAF50',
    warning: '#FB8C00',
  }
}

export default createVuetify({
  theme: {
    defaultTheme: 'tmtcDark',
    themes: {
      tmtcDark
    }
  },
  defaults: {
    VCard: {
      elevation: 2
    },
    VBtn: {
      elevation: 0
    }
  }
})
