<script setup lang="ts">
import { Bluetooth, CircleAlert, Plus, Settings2, Speaker, Volume2, VolumeX } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { getConfig, saveConfig } from '@/api/config'
import { reconnectDevice, removeDevice, setDeviceEnabled, setManagement, wakeDevice } from '@/api/devices'
import { setMute, setVolume } from '@/api/playback'
import type { Device } from '@/api/types'
import { SbDialog } from '@/kit'
import { useBridgeStore } from '@/stores/bridge'
import { useJobsStore } from '@/stores/jobs'
import SpeakerSetup from '@/components/bluetooth/SpeakerSetup.vue'

const bridge = useBridgeStore()
const jobs = useJobsStore()
const speakers = computed(() => bridge.devices.filter((device) => device.bluetooth))
const ready = computed(() => speakers.value.filter((device) => device.bluetooth?.connected && device.audio.has_sink))
const adding = ref(false)
const settings = ref(false)
const remove = ref<Device | null>(null)
const busy = ref('')
const error = ref('')
const settingError = ref('')
const settingBusy = ref(false)
const server = ref('')
const appliedSettings = ref(false)

function actionLabel(device: Device) {
  if (device.bluetooth?.reconnecting) return 'Connecting…'
  if (!device.bluetooth?.management_enabled || !device.enabled || device.bluetooth?.standby) return 'Connect'
  if (device.bluetooth.connected) return 'Disconnect'
  return 'Connect'
}

function status(device: Device) {
  if (!device.enabled || !device.bluetooth?.management_enabled || device.bluetooth?.standby) return 'Disconnected'
  if (device.bluetooth?.reconnecting) return 'Connecting'
  if (!device.bluetooth?.connected) return 'Unavailable'
  return device.audio.has_sink ? 'Ready' : 'Setting up audio'
}

async function act(device: Device, task: () => Promise<unknown>) {
  busy.value = device.id
  error.value = ''
  try {
    await task()
    await bridge.refresh()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    busy.value = ''
  }
}

function connect(device: Device) {
  return act(device, async () => {
    if (!device.enabled) return setDeviceEnabled(device.id, true)
    if (!device.bluetooth?.management_enabled) return setManagement(device.id, true)
    if (device.bluetooth.standby) return wakeDevice(device.id)
    if (device.bluetooth.connected) return setManagement(device.id, false)
    const result = await jobs.waitFor(await reconnectDevice(device.id))
    if (result.status !== 'succeeded' || !(result.result as { connected?: boolean } | null)?.connected) {
      throw new Error(result.error?.detail || 'The speaker did not respond. Check that it is powered on and nearby.')
    }
  })
}

async function openSettings() {
  settings.value = true
  settingBusy.value = true
  settingError.value = ''
  appliedSettings.value = false
  try {
    server.value = (await getConfig()).SENDSPIN_SERVER || 'auto'
  } catch (cause) {
    settingError.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    settingBusy.value = false
  }
}

async function updateSettings() {
  settingBusy.value = true
  settingError.value = ''
  appliedSettings.value = false
  try {
    const current = await getConfig()
    await saveConfig({ ...current, SENDSPIN_SERVER: server.value.trim() || 'auto' })
    appliedSettings.value = true
  } catch (cause) {
    settingError.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    settingBusy.value = false
  }
}

function confirmRemove() {
  const speaker = remove.value
  if (!speaker) return
  void act(speaker, async () => {
    await removeDevice(speaker.id)
    remove.value = null
  })
}
</script>

<template>
  <div class="speaker-shell">
    <header class="speaker-top">
      <div class="speaker-brand"><span><Bluetooth :size="18" /></span>Speaker Bridge</div>
      <button type="button" class="speaker-action icon-action" aria-label="Bridge settings" @click="openSettings">
        <Settings2 :size="20" />
      </button>
    </header>
    <main class="speaker-main">
      <section class="speaker-intro">
        <div>
          <h1>Speakers</h1>
          <p v-if="speakers.length">{{ ready.length }} of {{ speakers.length }} ready</p>
          <p v-else>Play Sendspin audio on your Bluetooth speakers.</p>
        </div>
        <button type="button" class="speaker-action primary" @click="adding = true"><Plus :size="20" />Add a speaker</button>
      </section>
      <p v-if="error && !remove" role="alert" class="speaker-error">{{ error }}</p>
      <section v-if="bridge.loading" class="speaker-empty" role="status">Loading speakers…</section>
      <section v-else-if="!speakers.length" class="speaker-empty">
        <div class="setup-icon"><Speaker :size="38" /></div>
        <h2>No speakers yet</h2>
        <p>Add a nearby Bluetooth speaker to get started.</p>
      </section>
      <section v-else aria-label="Your speakers" class="speaker-grid">
        <article v-for="device in speakers" :key="device.id" class="speaker-card">
          <div class="card-top">
            <span class="card-icon"><Speaker :size="28" /></span>
            <span class="speaker-status" :class="{ 'is-ready': status(device) === 'Ready' }">
              <i aria-hidden="true"></i>{{ status(device) }}
            </span>
          </div>
          <h2>{{ device.name || 'Bluetooth speaker' }}</h2>
          <p>{{ device.room.name || device.bluetooth?.adapter.name || device.bluetooth?.adapter.hci || 'Bluetooth' }}</p>
          <div v-if="device.audio.has_sink && device.bluetooth?.connected" class="speaker-volume">
            <button type="button" class="speaker-action icon-action" :aria-label="device.audio.muted ? 'Unmute' : 'Mute'"
              :disabled="busy === device.id" @click="act(device, () => setMute(device.id, !device.audio.muted))">
              <VolumeX v-if="device.audio.muted" :size="20" /><Volume2 v-else :size="20" />
            </button>
            <input type="range" min="0" max="100" :value="device.audio.volume"
              :aria-label="`Volume for ${device.name || 'speaker'}`"
              @change="act(device, () => setVolume(device.id, Number(($event.target as HTMLInputElement).value)))" />
          </div>
          <div class="speaker-card-actions">
            <button type="button" class="speaker-action" :disabled="busy === device.id || device.bluetooth?.reconnecting"
              @click="connect(device)">{{ actionLabel(device) }}</button>
            <button type="button" class="speaker-action text-action" :disabled="busy === device.id"
              @click="error = ''; remove = device">Remove</button>
          </div>
        </article>
      </section>
    </main>
    <SpeakerSetup v-model="adding" />
    <SbDialog v-model="settings" title="Bridge settings">
      <form class="setup-content setup-form" @submit.prevent="updateSettings">
        <label for="speaker-server">Sendspin server</label>
        <input id="speaker-server" v-model="server" :disabled="settingBusy" placeholder="auto" autocomplete="off" />
        <p>Use <strong>auto</strong> for local discovery, or enter the server hostname or IP address.</p>
        <button type="submit" class="speaker-action primary full" :disabled="settingBusy">Save settings</button>
        <p v-if="settingError" role="alert" class="speaker-error">{{ settingError }}</p>
        <p v-if="appliedSettings" role="status">Saved.</p>
      </form>
    </SbDialog>
    <SbDialog :model-value="!!remove" :closable="!busy" :persistent="!!busy" title="Remove speaker?"
      @update:model-value="(value) => { if (!value) remove = null }">
      <div class="setup-content">
        <CircleAlert :size="26" />
        <p>Remove {{ remove?.name || 'this speaker' }} from the bridge and forget its Bluetooth pairing on this host.</p>
        <button type="button" class="speaker-action danger full" :disabled="!!busy" @click="confirmRemove">Remove speaker</button>
        <p v-if="error" role="alert" class="speaker-error">{{ error }}</p>
      </div>
    </SbDialog>
  </div>
</template>
