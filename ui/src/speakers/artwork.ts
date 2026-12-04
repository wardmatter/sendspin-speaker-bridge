import type { Device } from '@/api/types'
import { artworkColors } from './artwork-colors'
import kallsup from '@/assets/ikea-kallsup.webp'
import kulglassGreen from '@/assets/ikea-kulglass-green.webp'
import kulglassPink from '@/assets/ikea-kulglass-pink.webp'
import home from '@/assets/ikea-home-speakers.webp'
import round from '@/assets/ikea-solskydd.webp'
import round18Black from '@/assets/ikea-solskydd-18-black.webp'
import homeVariants from '@/assets/ikea-home-variants.webp'
import roundVariants from '@/assets/ikea-solskydd-variants.webp'
import vappebyGen3 from '@/assets/ikea-vappeby-gen3.webp'
import portableVariants from '@/assets/ikea-vappeby-variants.webp'

const sheets = {
  kulglassGreen: { url: kulglassGreen, columns: 1, rows: 1 },
  kulglassPink: { url: kulglassPink, columns: 1, rows: 1 },
  kallsup: { url: kallsup, columns: 2, rows: 2 },
  home: { url: home, columns: 2, rows: 2 },
  round: { url: round, columns: 2, rows: 1 },
  round18Black: { url: round18Black, columns: 1, rows: 1 },
  homeVariants: { url: homeVariants, columns: 3, rows: 2 },
  roundVariants: { url: roundVariants, columns: 3, rows: 2 },
  vappebyGen3: { url: vappebyGen3, columns: 1, rows: 1 },
  portableVariants: { url: portableVariants, columns: 2, rows: 2 },
}

function variant(id: string, label: string, sheet: keyof typeof sheets, cell: number, ...hints: RegExp[]) {
  return { id, label, sheet, cell, hints }
}

export const artworkCatalog = {
  kulglass: [
    variant('kulglass-green', 'Dark green', 'kulglassGreen', 0, /\bgreen\b/i),
    variant('kulglass-pink', 'Red-brown / pink', 'kulglassPink', 0, /\b(pink|red|brown)\b/i),
  ],
  kallsup: [
    variant('kallsup-green', 'Yellow-green', 'kallsup', 0, /\b(yellow|green)\b/i),
    variant('kallsup-white', 'White', 'kallsup', 1, /\bwhite\b/i),
    variant('kallsup-pink', 'Pink', 'kallsup', 2, /\bpink\b/i),
  ],
  vappeby: [
    variant('vappeby-gen3-black', '8 × 8 in, gen 3 · Black', 'vappebyGen3', 0, /\bgen\s*3\b|\b8\s*[x×]\s*8\b/i, /\bblack\b/i),
    variant('vappeby-portable-white', 'Waterproof portable · White', 'portableVariants', 0, /\b(portable|waterproof)\b/i, /\bwhite\b/i),
    variant('vappeby-portable-pink', 'Waterproof portable · Pink', 'portableVariants', 1, /\b(portable|waterproof)\b/i, /\bpink\b/i),
    variant('vappeby-lamp-gray', 'Outdoor speaker lamp · Gray', 'portableVariants', 2, /\b(lamp|outdoor)\b/i, /\bgr[ae]y\b/i),
    variant('vappeby-lamp-blue', 'Outdoor speaker lamp · Blue', 'portableVariants', 3, /\b(lamp|outdoor)\b/i, /\bblue\b/i),
  ],
  nattbad: [
    variant('nattbad-yellow', 'Yellow', 'home', 0, /\byellow\b/i),
    variant('nattbad-pink', 'Pink', 'homeVariants', 0, /\bpink\b/i),
    variant('nattbad-black', 'Black', 'homeVariants', 1, /\bblack\b/i),
  ],
  blomprakt: [
    variant('blomprakt-black', 'Black', 'home', 1, /\bblack\b/i),
    variant('blomprakt-beige', 'Beige', 'homeVariants', 4, /\bbeige\b/i),
    variant('blomprakt-red', 'Red / brown', 'homeVariants', 5, /\b(red|brown)\b/i),
  ],
  grejsimojs: [
    variant('grejsimojs-green', 'Mouse · Green', 'home', 2, /\bgreen\b/i),
    variant('grejsimojs-purple', 'Mouse · Purple', 'homeVariants', 2, /\bpurple\b/i),
  ],
  badkruka: [
    variant('badkruka-black', 'Black', 'home', 3, /\bblack\b/i),
    variant('badkruka-pink', 'Pink', 'homeVariants', 3, /\bpink\b/i),
  ],
  solskydd: [
    variant('solskydd-11-black', '11 in · Black', 'round', 1, /\b11\b/, /\bblack\b/i),
    variant('solskydd-11-green', '11 in · Green', 'roundVariants', 2, /\b11\b/, /\bgreen\b/i),
    variant('solskydd-11-white', '11 in · White', 'roundVariants', 3, /\b11\b/, /\bwhite\b/i),
    variant('solskydd-8-orange', '8 in · Orange', 'round', 0, /\b8\b/, /\borange\b/i),
    variant('solskydd-8-black', '8 in · Black', 'roundVariants', 0, /\b8\b/, /\bblack\b/i),
    variant('solskydd-8-white', '8 in · White', 'roundVariants', 1, /\b8\b/, /\bwhite\b/i),
    variant('solskydd-18-black', '18 in · Black', 'round18Black', 0, /\b18\b/, /\bblack\b/i),
    variant('solskydd-18-beige', '18 in · Beige', 'roundVariants', 4, /\b18\b/, /\bbeige\b/i),
    variant('solskydd-18-white', '18 in · White', 'roundVariants', 5, /\b18\b/, /\bwhite\b/i),
  ],
}

type Series = keyof typeof artworkCatalog
type Speaker = Pick<Device, 'name' | 'bluetooth'>
type Artwork = ReturnType<typeof variant>

export function seriesFromName(name?: string | null): Series | undefined {
  const words: string[] = name?.toLowerCase().match(/[a-z]+/g) ?? []
  return (Object.keys(artworkCatalog) as Series[]).find((series) => words.includes(series))
}

export function artworkSeries(speaker: Speaker): Series | undefined {
  const saved = speaker.bluetooth?.artwork_series
  return seriesFromName(speaker.bluetooth?.advertised_name)
    || (saved && Object.hasOwn(artworkCatalog, saved) ? saved as Series : undefined)
    || seriesFromName(speaker.name)
}

export function artworkOptions(speaker: Speaker): Artwork[] {
  const series = artworkSeries(speaker)
  return series ? artworkCatalog[series] : []
}

export function matchingArtwork(speaker: Speaker, selection = speaker.bluetooth?.artwork_variant) {
  const options = artworkOptions(speaker)
  const explicit = options.find((option) => option.id === selection)
  if (explicit) return explicit
  const name = [speaker.bluetooth?.advertised_name, speaker.name].filter(Boolean).join(' ').replace(/[_-]/g, ' ')
  let match = options[0]
  let score = 0
  for (const option of options) {
    const points = option.hints.reduce((total, hint, index) =>
      total + (hint.test(name) ? option.hints.length - index : 0), 0)
    if (points > score) {
      match = option
      score = points
    }
  }
  return match
}

export function artworkCardStyle(artwork?: Artwork) {
  const tones = artwork && artworkColors[artwork.id]
  if (!tones) return undefined
  const [light, lightText, dark] = tones
  return { '--artwork-light': light, '--artwork-light-text': lightText, '--artwork-dark': dark }
}

export function artworkStyle(artwork?: Artwork) {
  if (!artwork) return undefined
  const { url, columns, rows } = sheets[artwork.sheet]
  const column = artwork.cell % columns
  const row = Math.floor(artwork.cell / columns)
  const x = columns > 1 ? 100 * column / (columns - 1) : 50
  const y = rows > 1 ? 100 * row / (rows - 1) : 50
  return {
    backgroundImage: `url("${url}")`,
    backgroundSize: `${columns * 100}% ${rows * 100}%`,
    backgroundPosition: `${x}% ${y}%`,
  }
}
