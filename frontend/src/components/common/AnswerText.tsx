type AnswerTextProps = {
  text: string | null | undefined
  compact?: boolean
}

export function AnswerText({ text, compact = false }: AnswerTextProps) {
  if (!text) {
    return (
      <div className={`answer-text ${compact ? 'compact' : ''}`}>
        <p>No answer saved.</p>
      </div>
    )
  }

  return (
    <div className={`answer-text ${compact ? 'compact' : ''}`}>
      {text.split('\n').map((line, index) => (
        <p key={`${index}-${line.slice(0, 24)}`}>{line || '\u00A0'}</p>
      ))}
    </div>
  )
}