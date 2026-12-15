import { Component, type ReactNode } from 'react'

import { errorMessage } from './errorMessage'

interface ErrorBoundaryProps {
  readonly children: ReactNode
}

interface ErrorBoundaryState {
  /** `null` until something below has thrown. */
  readonly message: string | null
}

/**
 * Shows a message in place of its children if drawing them throws, instead of a blank page.
 * It can't see errors from event handlers, timers or animation frames: React only reports the
 * ones thrown while it renders or runs effects. A class, because React has no hook for it
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  override state: ErrorBoundaryState = { message: null }

  static getDerivedStateFromError(error: unknown): ErrorBoundaryState {
    return { message: errorMessage(error) }
  }

  override render(): ReactNode {
    if (this.state.message === null) {
      return this.props.children
    }
    return (
      <p role="alert">
        Something went wrong showing the race ({this.state.message}). Reload the page to try again.
      </p>
    )
  }
}
