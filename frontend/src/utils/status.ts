export function getStatusClass(status: string): string {
  return `status-badge status-${status}`
}

export function formatStatus(status: string): string {
  return status.replaceAll('_', ' ').toUpperCase()
}