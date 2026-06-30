import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { DocumentsPage } from './DocumentsPage'
import type { DocumentListItem } from '../types/document'

const listDocumentsMock = vi.hoisted(() => vi.fn())

vi.mock('../api/documentsApi', () => ({
  listDocuments: listDocumentsMock,
}))

const activeDocuments: DocumentListItem[] = [
  {
    id: 'doc-1',
    title: 'ОГПОВТС',
    file_name: 'ОГПОВТС.docx',
    source_type: 'uploaded_docx',
    version_date: '2025-11-24',
    status: 'active',
    uploaded_at: '2026-04-25T21:49:54.256858Z',
    created_at: '2026-04-25T21:49:54.256858Z',
    updated_at: '2026-04-25T22:23:33.432684Z',
    chunks_count: 57,
  },
  {
    id: 'doc-2',
    title: 'ГКРК Глава 40',
    file_name: 'ГКРК Глава 40.docx',
    source_type: 'uploaded_docx',
    version_date: '2025-11-24',
    status: 'active',
    uploaded_at: '2026-04-25T21:39:34.245147Z',
    created_at: '2026-04-25T21:39:34.245147Z',
    updated_at: '2026-04-25T22:23:22.763889Z',
    chunks_count: 54,
  },
]

describe('DocumentsPage', () => {
  beforeEach(() => {
    listDocumentsMock.mockReset()
  })

  it('shows loading state before documents are loaded', () => {
    listDocumentsMock.mockReturnValue(new Promise(() => {}))

    render(<DocumentsPage />)

    expect(screen.getByText(/loading documents/i)).toBeInTheDocument()
  })

  it('renders active documents returned by the API', async () => {
    listDocumentsMock.mockResolvedValueOnce(activeDocuments)

    render(<DocumentsPage />)

    expect(await screen.findByText('ОГПОВТС')).toBeInTheDocument()
    expect(screen.getByText('ГКРК Глава 40')).toBeInTheDocument()
    expect(screen.getByText(/2 documents available/i)).toBeInTheDocument()

    expect(screen.getByText('ОГПОВТС.docx')).toBeInTheDocument()
    expect(screen.getByText('ГКРК Глава 40.docx')).toBeInTheDocument()

    expect(screen.getByText('57')).toBeInTheDocument()
    expect(screen.getByText('54')).toBeInTheDocument()
  })

  it('shows empty state when API returns no documents', async () => {
    listDocumentsMock.mockResolvedValueOnce([])

    render(<DocumentsPage />)

    expect(
      await screen.findByRole('heading', { name: /no active documents/i }),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/there are no active documents available/i),
    ).toBeInTheDocument()
  })

  it('shows error state when documents cannot be loaded', async () => {
    listDocumentsMock.mockRejectedValueOnce(new Error('network failed'))

    render(<DocumentsPage />)

    expect(
      await screen.findByText(/could not load documents/i),
    ).toBeInTheDocument()
  })

  it('reloads documents when Refresh is clicked', async () => {
    const user = userEvent.setup()

    listDocumentsMock
      .mockResolvedValueOnce([activeDocuments[0]])
      .mockResolvedValueOnce(activeDocuments)

    render(<DocumentsPage />)

    expect(await screen.findByText('ОГПОВТС')).toBeInTheDocument()
    expect(screen.queryByText('ГКРК Глава 40')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /refresh/i }))

    expect(await screen.findByText('ГКРК Глава 40')).toBeInTheDocument()
    expect(listDocumentsMock).toHaveBeenCalledTimes(2)
  })
})