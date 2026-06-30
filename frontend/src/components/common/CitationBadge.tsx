type CitationBadgeProps = {
  label: string
  title?: string
}

export function CitationBadge({ label, title }: CitationBadgeProps) {
  return (
    <span className="citation-badge" title={title}>
      {label}
    </span>
  )
}