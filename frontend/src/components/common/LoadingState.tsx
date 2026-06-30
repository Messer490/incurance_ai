type LoadingStateProps = {
  message?: string
}

export function LoadingState({ message = 'Loading...' }: LoadingStateProps) {
  return (
    <section className="card state-card">
      <div className="spinner" aria-hidden="true" />
      <p className="muted">{message}</p>
    </section>
  )
}