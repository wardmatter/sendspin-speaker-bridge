<script setup lang="ts">
import { Bluetooth, Check, LoaderCircle, Radio, Speaker } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { SbDialog } from '@/kit'
import { useBluetoothStore } from '@/stores/bluetooth'
import { useBridgeStore } from '@/stores/bridge'
import type { ScanDevice } from '@/api/types'

const open = defineModel<boolean>({ required: true })
const bridge = useBridgeStore()
const bt = useBluetoothStore()
const adapter = ref('')
const selected = ref<ScanDevice | null>(null)
const name = ref('')
const scanned = ref(false)
const saving = ref(false)
const finished = ref(false)
const error = ref('')
const adapters = computed(() => bridge.adapters.filter((item) => item.powered !== false))
const busy = computed(() => bt.scanning || bt.pairing || saving.value)
const configured = computed(() => new Set(bridge.devices.map((speaker) => speaker.bluetooth?.mac)))
const results = computed(() => scanned.value
  ? bt.scanResults.filter((item) => item.audio_capable && !configured.value.has(item.mac))
  : [])

watch(open, (value) => {
  if (!value) return
  selected.value = null
  name.value = ''
  scanned.value = false
  finished.value = false
  error.value = ''
  void bridge.refreshAdapters()
})

watch(adapters, (items) => {
  if (!items.some((item) => item.id === adapter.value)) adapter.value = items[0]?.id ?? ''
}, { immediate: true })

async function scan() {
  scanned.value = false
  selected.value = null
  error.value = ''
  await bt.startScan(adapter.value, true)
  scanned.value = true
}

function owner(item: ScanDevice) {
  return adapters.value.find((source) => source.mac?.toUpperCase() === item.adapter?.toUpperCase())?.id
    ?? adapter.value
}

async function pair(item: ScanDevice) {
  error.value = ''
  const paired = await bt.pairDevice(item.mac, { adapter: owner(item) })
  if (!paired) {
    if (bt.pairError) {
      error.value = /not available|not found|unreachable/i.test(bt.pairError)
        ? 'The speaker stopped responding before pairing began. Put it back in pairing mode, then select it again.'
        : bt.pairError
    }
    return
  }
  selected.value = item
  name.value = item.name || item.mac
}

async function add() {
  if (!selected.value || !name.value.trim()) return
  saving.value = true
  error.value = ''
  try {
    await bt.addToBridge(selected.value.mac, name.value.trim(), owner(selected.value), {
      advertisedName: selected.value.name,
    })
    await bridge.refresh()
    finished.value = true
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <SbDialog v-model="open" :title="finished ? 'Speaker added' : 'Add a speaker'" :closable="!busy" :persistent="busy">
    <div class="setup-content">
      <template v-if="finished">
        <div class="setup-icon"><Check :size="30" /></div>
        <h3>{{ name }} is on your bridge</h3>
        <p>Its card will show when the Bluetooth connection is ready.</p>
        <button type="button" class="speaker-action primary full" @click="open = false">Done</button>
      </template>
      <template v-else-if="selected">
        <div class="setup-icon"><Check :size="28" /></div>
        <h3>Give your speaker a name</h3>
        <p>Bluetooth pairing is complete. This name appears on your bridge and in Sendspin.</p>
        <form class="setup-form" @submit.prevent="add">
          <label for="new-speaker-name">Speaker name</label>
          <input id="new-speaker-name" v-model="name" maxlength="100" autocomplete="off" required />
          <button type="submit" class="speaker-action primary full" :disabled="busy || !name.trim()">
            {{ saving ? 'Adding speaker…' : 'Add speaker' }}
          </button>
        </form>
      </template>
      <template v-else>
        <div class="setup-icon"><Bluetooth :size="30" /></div>
        <h3>{{ scanned ? 'Choose your speaker' : 'Put your speaker in pairing mode' }}</h3>
        <p v-if="!scanned">Press the Bluetooth button on the speaker until its pairing light flashes or it plays a pairing sound.</p>
        <p v-else-if="results.length">Select the name shown on your speaker or in its Bluetooth settings.</p>
        <p v-else-if="!bt.scanError && !bt.scanning">No new speakers appeared. Check that the speaker is still in pairing mode.</p>
        <label v-if="adapters.length > 1" class="setup-form">
          Bluetooth adapter
          <select v-model="adapter" :disabled="busy" @change="scanned = false">
            <option v-for="item in adapters" :key="item.id" :value="item.id">{{ item.name || item.id }} · {{ item.id }}</option>
          </select>
        </label>
        <p v-else-if="!adapters.length">No Bluetooth adapter is available.</p>
        <div v-if="bt.scanning || bt.pairing" class="setup-progress" role="status">
          <LoaderCircle :size="20" class="motion-safe:animate-spin" />
          {{ bt.scanning ? 'Searching nearby…' : 'Pairing with your speaker…' }}
          <button type="button" class="speaker-action" :disabled="bt.cancelling"
            @click="bt.scanning ? bt.cancelScan() : bt.cancelPairing()">
            {{ bt.cancelling ? 'Cancelling…' : 'Cancel' }}
          </button>
        </div>
        <ul v-else-if="results.length" class="speaker-results">
          <li v-for="item in results" :key="item.mac">
            <button type="button" class="result-button" @click="pair(item)">
              <Speaker :size="23" />
              <span><strong>{{ item.name || item.mac }}</strong><small>{{ item.mac }}</small></span>
              <span class="result-pair">Pair</span>
            </button>
          </li>
        </ul>
        <button v-if="!busy" type="button" class="speaker-action full" :class="{ primary: !results.length }"
          :disabled="!adapter" @click="scan">
          <Radio :size="17" />{{ scanned ? 'Search again' : 'Find speakers' }}
        </button>
      </template>
      <p v-if="error || bt.scanError && !selected && scanned" role="alert" class="speaker-error">{{ error || bt.scanError }}</p>
    </div>
  </SbDialog>
</template>
