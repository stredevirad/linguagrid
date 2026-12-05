// Last line of defence: if a component crashes while drawing, show a plain-English message and a reload button
// instead of a blank page (and never a stack trace). The details go to the browser console for the developer.
import { Component, type ErrorInfo, type ReactNode } from 'react'

export default class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('LinguaGrid UI error:', error, info.componentStack)
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div role="alert" className="mx-auto mt-10 max-w-md rounded-xl border border-red-300 bg-red-50 p-5 text-red-900">
        <p className="font-bold">Something went wrong on this screen.</p>
        <p className="mt-1 text-sm">Your saved translations are safe. Reload the page to continue.</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="mt-3 min-h-10 rounded-lg bg-red-700 px-4 font-semibold text-white"
        >
          Reload
        </button>
      </div>
    )
  }
}
