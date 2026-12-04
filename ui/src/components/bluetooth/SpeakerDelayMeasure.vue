<script setup lang="ts">
import { Mic } from 'lucide-vue-next'
import { ref } from 'vue'
import { getHostMicrophones, measureSpeakerDelay } from '@/api/calibration'

const props = defineProps<{ deviceId: string; connected: boolean; disabled: boolean }>()
const emit = defineEmits<{ measuring: [value: boolean]; useDelay: [offset: number] }>()
const open = ref(false)
const loading = ref(false)
const running = ref(false)
const microphones = ref<Awaited<ReturnType<typeof getHostMicrophones>>>([])
const microphone = ref('')
const result = ref<number | null>(null)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    microphones.value = await getHostMicrophones()
    if (!microphones.value.some((input) => input.id === microphone.value)) {
      microphone.value = microphones.value[0]?.id ?? ''
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

function toggle() {
  open.value = !open.value
  if (open.value) void load()
}

async function measure() {
  if (running.value || !microphone.value || !props.connected) return
  running.value = true
  emit('measuring', true)
  result.value = null
  error.value = ''
  try {
    const response = await measureSpeakerDelay(props.deviceId, microphone.value)
    result.value = Math.round(response.delay_ms)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    running.value = false
    emit('measuring', false)
  }
}
</script>

<template>
  <div class="delay-measurement">
    <button type="button" class="speaker-action" :aria-expanded="open" :disabled="disabled || running" @click="toggle">
      <Mic :size="17" /> Measure with microphone
    </button>
    <div v-if="open" class="setup-form">
      <p>Place a microphone connected to the bridge host near this speaker. Pause any music and set the speaker to a comfortable volume.</p>
      <label v-if="microphones.length" for="delay-microphone">Microphone</label>
      <select v-if="microphones.length" id="delay-microphone" v-model="microphone" :disabled="running || loading">
        <option v-for="input in microphones" :key="input.id" :value="input.id">{{ input.label }}</option>
      </select>
      <p v-else-if="loading" role="status">Looking for microphones…</p>
      <p v-else-if="!error">No host microphone found. Connect a USB microphone and refresh.</p>
      <p v-if="!connected">Connect this speaker to measure its delay.</p>
      <div class="measurement-actions">
        <button v-if="microphones.length" type="button" class="speaker-action" :disabled="disabled || loading || running || !connected"
          @click="measure">{{ running ? 'Measuring…' : 'Play test clicks' }}</button>
        <button type="button" class="speaker-action text-action" :disabled="disabled || loading || running"
          @click="load">Refresh microphones</button>
      </div>
      <p v-if="running" role="status">Listening for test clicks for about 7 seconds.</p>
      <p v-if="error" class="speaker-error" role="alert">{{ error }}</p>
      <div v-if="result !== null" class="measurement-actions">
        <p role="status"><strong>{{ result }} ms</strong> output-to-sound delay</p>
        <button type="button" class="speaker-action" :disabled="disabled" @click="emit('useDelay', result)">Use as offset</button>
      </div>
    </div>
  </div>
</template>
