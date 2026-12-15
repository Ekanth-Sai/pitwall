import { render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ErrorBoundary } from './ErrorBoundary'

function Broken({ thrown }: { readonly thrown: unknown }): never {
  throw thrown
}

describe('ErrorBoundary', () => {
  beforeEach(() => {
    // React logs every error a boundary catches, which would bury the test output
    vi.spyOn(console, 'error').mockImplementation(() => undefined)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('shows its children while nothing throws', () => {
    render(
      <ErrorBoundary>
        <p>the race</p>
      </ErrorBoundary>,
    )

    expect(screen.getByText('the race')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('shows the message when a child throws', () => {
    render(
      <ErrorBoundary>
        <Broken thrown={new RangeError('empty bounds')} />
      </ErrorBoundary>,
    )

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Something went wrong showing the race (empty bounds). Reload the page to try again.',
    )
  })

  it('copes with a thrown value that is not an Error', () => {
    render(
      <ErrorBoundary>
        <Broken thrown="no track" />
      </ErrorBoundary>,
    )

    expect(screen.getByRole('alert')).toHaveTextContent('showing the race (no track).')
  })
})
