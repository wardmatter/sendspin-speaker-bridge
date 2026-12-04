import { nextTick } from 'vue'
import { describe, it, expect, vi } from 'vitest'

describe('useTheme inside Home Assistant', () => {
  it('follows the browser in Automatic mode and preserves manual overrides', async () => {
    const doc = document.implementation.createHTMLDocument('ha')
    doc.documentElement.style.setProperty('--primary-background-color', '#111111')
    doc.documentElement.style.setProperty('--primary-color', '#ff9800')
    Object.defineProperty(window, 'parent', { configurable: true, value: { document: doc } })
    let preferenceChanged = () => {}
    const browser = {
      matches: false,
      addEventListener: (_: string, listener: () => void) => { preferenceChanged = listener },
    }
    vi.stubGlobal('matchMedia', () => browser)
    const setItem = vi.fn()
    vi.stubGlobal('localStorage', { getItem: () => null, setItem })
    const { useTheme } = await import('@/composables/useTheme')
    const theme = useTheme()
    await nextTick()
    const root = document.documentElement
    expect(theme.mode.value).toBe('auto')
    expect(root.style.getPropertyValue('--sb-primary')).toBe('#ff9800')
    expect(root.hasAttribute('data-embedded')).toBe(true)
    expect(root.classList.contains('dark')).toBe(false)
    for (const token of ['--sb-focus-ring', '--sb-warning-text', '--sb-primary-fill', '--sb-primary-text'])
      expect(root.style.getPropertyValue(token), token).toBe('')

    browser.matches = true
    preferenceChanged()
    expect(root.classList.contains('dark')).toBe(true)
    theme.mode.value = 'light'
    await nextTick()
    expect(root.classList.contains('dark')).toBe(false)
    expect(setItem).toHaveBeenLastCalledWith('sendspin-ui:theme-mode', 'light')
    theme.mode.value = 'dark'
    browser.matches = false
    await nextTick()
    expect(root.classList.contains('dark')).toBe(true)
    theme.mode.value = 'auto'
    await nextTick()
    expect(root.classList.contains('dark')).toBe(false)
  })
})
