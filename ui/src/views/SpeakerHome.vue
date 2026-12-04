<script setup lang="ts">
import { Bluetooth, CircleAlert, Plus, Settings, Settings2, Speaker, Volume2, VolumeX } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { getConfig, saveConfig } from '@/api/config'
import { reconnectDevice, removeDevice, setDeviceEnabled, setManagement, wakeDevice } from '@/api/devices'
import { setMute, setVolume } from '@/api/playback'
import type { Adapter, BridgeConfig, Device } from '@/api/types'
import { useTheme } from '@/composables/useTheme'
import { SbDialog } from '@/kit'
import { useBridgeStore } from '@/stores/bridge'
import { useJobsStore } from '@/stores/jobs'
import SpeakerSetup from '@/components/bluetooth/SpeakerSetup.vue'
import SpeakerDelayMeasure from '@/components/bluetooth/SpeakerDelayMeasure.vue'
import { artworkCardStyle, artworkOptions, artworkSeries, artworkStyle, matchingArtwork } from '@/speakers/artwork'

const { mode: themeMode } = useTheme()
const bridge = useBridgeStore()
const jobs = useJobsStore()
const speakers = computed(() => bridge.devices.filter((device) => device.bluetooth))
const cards = computed(() => speakers.value.map((device) => ({ device, artwork: matchingArtwork(device) })))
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
const adapterNames = ref<Record<string, string>>({})
const editing = ref<Device | null>(null)
const speakerName = ref('')
const delay = ref<number | ''>(0)
const initialDelay = ref(0)
const speakerError = ref('')
const speakerBusy = ref(false)
const measuring = ref(false)
const measuredDelay = ref<number | null>(null)
const artworkVariant = ref('')
const choices = computed(() => editing.value ? artworkOptions(editing.value) : [])
const preview = computed(() => editing.value ? matchingArtwork(editing.value, artworkVariant.value) : undefined)
const editingConnected = computed(() => {
  const current = editing.value && bridge.deviceById(editing.value.id)
  return !!(current?.bluetooth?.connected && current.audio.has_sink)
})

function adapterKey(adapter: Adapter) {
  return adapter.mac.toUpperCase() || adapter.id
}

function adapterEntryKey(entry: NonNullable<BridgeConfig['BLUETOOTH_ADAPTERS']>[number]) {
  return entry.mac?.toUpperCase() || entry.id || entry.hci
}

function adapterName(device: Device) {
  const current = device.bluetooth?.adapter
  if (!current) return 'Bluetooth'
  const adapter = bridge.adapters.find((entry) => current.mac
    ? entry.mac.toUpperCase() === current.mac.toUpperCase()
    : entry.id === current.hci)
  return adapter?.name || current.name || current.hci || 'Bluetooth'
}

function speakerPlayerIndex(players: NonNullable<BridgeConfig['players']>, device: Device) {
  return players.findIndex((player) => player.id === device.config_id || (
    player.backend.type === 'bluetooth_a2dp' && player.backend.mac.toUpperCase() === device.bluetooth?.mac?.toUpperCase()
  ))
}

async function openSpeakerSettings(device: Device) {
  editing.value = device
  speakerName.value = device.name || ''
  initialDelay.value = Math.round(device.audio.static_delay_ms)
  delay.value = initialDelay.value
  measuredDelay.value = null
  artworkVariant.value = artworkOptions(device).find((option) => option.id === device.bluetooth?.artwork_variant)?.id || ''
  speakerError.value = ''
  speakerBusy.value = true
  try {
    const players = (await getConfig()).players ?? []
    const player = players[speakerPlayerIndex(players, device)]
    if (player?.static_delay_ms != null) {
      initialDelay.value = Math.round(player.static_delay_ms)
      delay.value = initialDelay.value
    }
  } catch (cause) {
    speakerError.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    speakerBusy.value = false
  }
}

function useMeasuredDelay(offset: number) {
  delay.value = offset
  measuredDelay.value = offset
}

async function saveSpeakerSettings() {
  const device = editing.value
  const name = speakerName.value.trim()
  const offset = delay.value
  if (measuring.value || !device || !name || offset === '' || !Number.isInteger(offset) || offset < 0 || offset > 5000) return
  speakerBusy.value = true
  speakerError.value = ''
  try {
    const config = await getConfig()
    const players = [...(config.players ?? [])]
    const index = speakerPlayerIndex(players, device)
    const player = players[index]
    if (!player) throw new Error('This speaker is no longer configured.')
    players[index] = { ...player, name }
    const series = artworkSeries(device)
    if (series) {
      players[index].artwork_series = series
      players[index].artwork_variant = choices.value.find((option) => option.id === artworkVariant.value)?.id ?? null
    }
    const measured = measuredDelay.value === offset
    if (measured || offset !== initialDelay.value) {
      Object.assign(players[index], {
        static_delay_ms: offset,
        static_delay_source: measured ? 'microphone_calibration' : 'manual',
        static_delay_calibrated_at: measured ? new Date().toISOString() : null,
        static_delay_codec: measured ? device.bluetooth?.codec_name ?? null : null,
      })
    }
    await saveConfig({ ...config, players })
    editing.value = null
    await bridge.refresh()
  } catch (cause) {
    speakerError.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    speakerBusy.value = false
  }
}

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
    const [config] = await Promise.all([getConfig(), bridge.refreshAdapters()])
    server.value = config.SENDSPIN_SERVER || 'auto'
    const saved = config.BLUETOOTH_ADAPTERS ?? []
    adapterNames.value = Object.fromEntries(bridge.adapters.map((adapter) => {
      const existing = saved.find((entry) => adapterEntryKey(entry) === adapterKey(adapter))
      return [adapterKey(adapter), typeof existing?.display_name === 'string' ? existing.display_name : '']
    }))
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
    const entries = [...(current.BLUETOOTH_ADAPTERS ?? [])]
    for (const adapter of bridge.adapters) {
      const key = adapterKey(adapter)
      const name = adapterNames.value[key]?.trim() ?? ''
      const index = entries.findIndex((entry) => adapterEntryKey(entry) === key)
      if (index < 0 && !name) continue
      const entry = { ...entries[index], id: adapter.id, mac: adapter.mac, display_name: name }
      if (index < 0) entries.push(entry)
      else entries[index] = entry
    }
    // Omit players so a settings save leaves concurrent speaker edits alone.
    const { players: _players, ...settings } = current
    await saveConfig({ ...settings, SENDSPIN_SERVER: server.value.trim() || 'auto', BLUETOOTH_ADAPTERS: entries })
    await bridge.refreshAdapters()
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
      <div class="speaker-brand"><span><Bluetooth :size="18" /></span>IKEA Speaker Sendspin Bridge</div>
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
        <article v-for="{ device, artwork } in cards" :key="device.id" class="speaker-card"
          :class="{ 'has-artwork': artwork }" :style="artworkCardStyle(artwork)">
          <div class="card-stage">
            <span class="card-art" :style="artworkStyle(artwork)" aria-hidden="true">
              <Speaker v-if="!artwork" :size="54" :stroke-width="1.3" />
            </span>
            <span class="speaker-status" :class="{ 'is-ready': status(device) === 'Ready' }">
              <i aria-hidden="true"></i>{{ status(device) }}
            </span>
          </div>
          <div class="card-heading">
            <div>
              <h2>{{ device.name || 'Bluetooth speaker' }}</h2>
              <p>{{ adapterName(device) }}</p>
            </div>
            <button type="button" class="speaker-action icon-action"
              :aria-label="`Settings for ${device.name || 'speaker'}`" @click="openSpeakerSettings(device)">
              <Settings :size="20" />
            </button>
          </div>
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
      <div class="setup-content">
        <div class="setup-form">
          <label for="bridge-theme">Appearance</label>
          <select id="bridge-theme" v-model="themeMode">
            <option value="auto">Automatic (browser)</option>
            <option value="dark">Dark</option>
            <option value="light">Light</option>
          </select>
        </div>
        <form class="setup-form" @submit.prevent="updateSettings">
          <label for="speaker-server">Sendspin server</label>
          <input id="speaker-server" v-model="server" :disabled="settingBusy" placeholder="auto" autocomplete="off" />
          <p>Use <strong>auto</strong> for local discovery, or enter the server hostname or IP address.</p>
          <fieldset v-if="bridge.adapters.length" class="adapter-settings">
            <legend>Bluetooth adapters</legend>
            <template v-for="adapter in bridge.adapters" :key="adapterKey(adapter)">
              <label :for="`adapter-name-${adapter.id}`">{{ adapter.id }} · {{ adapter.mac }}</label>
              <input :id="`adapter-name-${adapter.id}`" v-model="adapterNames[adapterKey(adapter)]"
                :disabled="settingBusy" :placeholder="adapter.name" maxlength="64" autocomplete="off" />
            </template>
          </fieldset>
          <button type="submit" class="speaker-action primary full" :disabled="settingBusy">Save settings</button>
          <p v-if="settingError" role="alert" class="speaker-error">{{ settingError }}</p>
          <p v-if="appliedSettings" role="status">Saved.</p>
        </form>
      </div>
    </SbDialog>
    <SbDialog :model-value="!!editing" :closable="!speakerBusy && !measuring" :persistent="speakerBusy || measuring" title="Speaker settings"
      @update:model-value="(value) => { if (!value) editing = null }">
      <form id="speaker-settings-form" class="setup-content setup-form" @submit.prevent="saveSpeakerSettings">
        <label for="edit-speaker-name">Speaker name</label>
        <input id="edit-speaker-name" v-model="speakerName" :disabled="speakerBusy || measuring" maxlength="100"
          autocomplete="off" required />
        <template v-if="choices.length > 1">
          <label for="speaker-artwork">Speaker artwork</label>
          <div class="speaker-artwork-picker" :style="artworkCardStyle(preview)">
            <span class="card-art" :style="artworkStyle(preview)" aria-hidden="true"></span>
            <select id="speaker-artwork" v-model="artworkVariant" :disabled="speakerBusy || measuring">
              <option value="">Automatic match</option>
              <option v-for="choice in choices" :key="choice.id" :value="choice.id">{{ choice.label }}</option>
            </select>
          </div>
        </template>
        <label for="speaker-offset">Delay offset (ms)</label>
        <input id="speaker-offset" v-model.number="delay" type="number" min="0" max="5000" step="1"
          :disabled="speakerBusy || measuring" required @input="measuredDelay = null" />
        <SpeakerDelayMeasure v-if="editing" :key="editing.id" :device-id="editing.id" :connected="editingConnected"
          :disabled="speakerBusy" @measuring="measuring = $event" @use-delay="useMeasuredDelay" />
        <p v-if="speakerError" role="alert" class="speaker-error">{{ speakerError }}</p>
      </form>
      <template #footer>
        <button type="submit" form="speaker-settings-form" class="speaker-action primary full"
          :disabled="speakerBusy || measuring">Save speaker</button>
      </template>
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
