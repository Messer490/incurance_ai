type EmptyStateProps = {
  title: string
  message: string
}

export function EmptyState({ title, message }: EmptyStateProps) {
  return (
    <section className="card empty-state state-card">
      <p className="eyebrow">Empty</p>
      <h2>{title}</h2>
      <p className="muted">{message}</p>
    </section>
  )
}