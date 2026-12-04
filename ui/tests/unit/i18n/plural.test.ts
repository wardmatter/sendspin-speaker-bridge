import { describe, it, expect } from 'vitest'
import { frenchPlural, russianPlural } from '@/i18n/plural'

describe('french plural rule', () => {
  it('counts 0 and 1 as singular and 2+ as plural', () => {
    expect(frenchPlural(0, 2)).toBe(0)
    expect(frenchPlural(1, 2)).toBe(0)
    expect(frenchPlural(2, 2)).toBe(1)
    expect(frenchPlural(0, 1)).toBe(0)
  })
})

describe('russian plural rule', () => {
  it('selects singular, few, and many forms', () => {
    const form = (count: number) => russianPlural(count, 3)
    expect([1, 21, 101].map(form)).toEqual([0, 0, 0])
    expect([2, 4, 22, 24].map(form)).toEqual([1, 1, 1, 1])
    expect([0, 5, 11, 12, 14, 25].map(form)).toEqual([2, 2, 2, 2, 2, 2])
  })
})
