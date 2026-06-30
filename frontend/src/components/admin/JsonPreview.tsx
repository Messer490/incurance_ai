type JsonPreviewProps = {
  value: unknown
}

function formatJson(value: unknown): string {
  return JSON.stringify(value, null, 2)
}

export function JsonPreview({ value }: JsonPreviewProps) {
  return <pre className="json-preview">{formatJson(value)}</pre>
}