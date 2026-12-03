import { describe, it, expect } from 'vitest'
import router from '@/router'

describe('speaker navigation', () => {
  it('opens the speaker list at the root', () => {
    const route = router.resolve('/')
    expect(route.name).toBe('home')
    expect(route.matched[0]?.redirect).toBeUndefined()
  })

  it.each(['/sync/syncgroup_x', '/hardware', '/settings', '/groups'])('redirects %s to the speaker list', (path) => {
    const route = router.resolve(path)
    expect(route.matched[0]?.redirect).toBe('/')
  })
})
