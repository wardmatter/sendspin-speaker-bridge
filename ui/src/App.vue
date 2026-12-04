<script setup lang="ts">
import { computed, provide, watchEffect } from 'vue'
import { RouterView } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { KIT_LABELS_KEY, kitLabelsFrom } from '@/kit/labels'
import '@/speakers.css'

const { t, locale } = useI18n()
useTheme()
provide(KIT_LABELS_KEY, computed(() => kitLabelsFrom(t)))
watchEffect(() => {
  document.documentElement.lang = locale.value
  document.title = 'IKEA Speaker Sendspin Bridge'
})
</script>

<template>
  <RouterView />
</template>
