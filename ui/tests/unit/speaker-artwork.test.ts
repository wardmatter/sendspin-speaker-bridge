import { describe, expect, it } from 'vitest'
import type { Device } from '@/api/types'
import { artworkOptions, matchingArtwork } from '@/speakers/artwork'

function speaker(name: string, bluetooth = {}): Pick<Device, 'name' | 'bluetooth'> {
  return { name, bluetooth: bluetooth as NonNullable<Device['bluetooth']> }
}

describe('IKEA speaker artwork', () => {
  it('uses the advertised series after a speaker is renamed', () => {
    const device = speaker('Living room', { advertised_name: 'IKEA SOLSKYDD_18 White' })
    expect(matchingArtwork(device)?.id).toBe('solskydd-18-white')
    expect(artworkOptions(device)).toHaveLength(9)
  })

  it('only accepts artwork from the matched series', () => {
    const device = speaker('NATTBAD', { artwork_variant: 'solskydd-8-black' })
    expect(matchingArtwork(device)?.id).toBe('nattbad-yellow')
    expect(matchingArtwork(device, 'nattbad-pink')?.id).toBe('nattbad-pink')
  })

  it('keeps the stored series after a custom name changes', () => {
    const device = speaker('Reading lamp', { artwork_series: 'blomprakt', artwork_variant: 'blomprakt-beige' })
    expect(matchingArtwork(device)?.id).toBe('blomprakt-beige')
  })

  it('keeps unmatched Bluetooth speakers on the generic artwork', () => {
    expect(artworkOptions(speaker('WUYIWU A77'))).toEqual([])
  })
})
