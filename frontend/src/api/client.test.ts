import { describe, expect, it } from 'vitest'
import { formatApiError } from './client'

describe('formatApiError', () => {
  it('formatiert Provider-Fehler klar', () => {
    const message = formatApiError({
      detail: { code: 'provider_not_configured', message: 'Kein Provider' },
    })
    expect(message).toContain('Kein Provider')
    expect(message).toContain('provider_not_configured')
  })

  it('fällt auf generische Meldung zurück', () => {
    expect(formatApiError({})).toContain('Unbekannter Fehler')
  })
})