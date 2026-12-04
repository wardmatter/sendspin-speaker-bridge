import { config } from '@vue/test-utils'

// Menus, dialogs and drawers teleport to <body>; render them in place so a
// component test can find what it opened.
config.global.stubs = { ...config.global.stubs, teleport: true }

// Russian is a lazy chunk in the app; tests that switch the shared instance to it expect it loaded.
import { beforeAll } from 'vitest'
import { loadLocale } from '@/i18n'
beforeAll(async () => {
  await loadLocale('ru')
})
