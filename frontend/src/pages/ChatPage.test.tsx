import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ChatPage } from './ChatPage'
import type { ChatAskResponse } from '../types/chat'

const askQuestionMock = vi.hoisted(() => vi.fn())
const submitFeedbackMock = vi.hoisted(() => vi.fn())

vi.mock('../api/chatApi', () => ({
  askQuestion: askQuestionMock,
}))

vi.mock('../api/feedbackApi', () => ({
  submitFeedback: submitFeedbackMock,
}))

const chatResponse: ChatAskResponse = {
  question_log_id: 'log-1',
  question: 'Когда страховщик может отказать в выплате?',
  answer:
    'На основе загруженных документов найдены следующие нормы.\n\nКраткий вывод:\nСтраховщик может отказать в случаях, предусмотренных законом.',
  retrieval_results_count: 2,
  sources: [
    {
      document_id: 'doc-1',
      document_title: 'ГКРК Глава 40',
      chunk_id: 'chunk-839',
      article_number: '839',
      article_title:
        'Основания освобождения страховщика от осуществления страховой выплаты',
      chapter_title: 'Глава 40. Страхование',
      preview:
        'Страховщик вправе полностью или частично отказать страхователю в страховой выплате...',
      final_score: 15.5286,
      chat_rank_score: 105.5286,
      rank_position: 1,
      matched_by: ['vector'],
    },
    {
      document_id: 'doc-2',
      document_title: 'ОГПОВТС',
      chunk_id: 'chunk-29',
      article_number: '29',
      article_title:
        'Основания освобождения страховщика от осуществления страховой выплаты',
      chapter_title:
        'Глава 5. Определение страхового случая, размера причиненного вреда и страховой выплаты',
      preview:
        'Страховщик вправе полностью или частично отказать в страховой выплате...',
      final_score: 15.2312,
      chat_rank_score: 105.2312,
      rank_position: 2,
      matched_by: ['vector'],
    },
  ],
}

describe('ChatPage', () => {
  beforeEach(() => {
    askQuestionMock.mockReset()
    submitFeedbackMock.mockReset()
  })

  it('renders chat form with default question', () => {
    render(<ChatPage />)

    expect(
      screen.getByRole('heading', { name: /ask a legal question/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/question/i)).toHaveValue(
      'Когда страховщик может отказать в выплате?',
    )

    expect(
      screen.getByRole('button', { name: /ask question/i }),
    ).toBeInTheDocument()
  })

  it('submits question and renders answer with source cards', async () => {
    const user = userEvent.setup()
    askQuestionMock.mockResolvedValueOnce(chatResponse)

    render(<ChatPage />)

    await user.click(screen.getByRole('button', { name: /ask question/i }))

    expect(askQuestionMock).toHaveBeenCalledWith({
      question: 'Когда страховщик может отказать в выплате?',
      limit: 5,
    })

    expect(
      await screen.findByText(/на основе загруженных документов/i),
    ).toBeInTheDocument()

    expect(screen.getByText(/2 sources/i)).toBeInTheDocument()

    expect(
      screen.getByText(/article 839: основания освобождения страховщика/i),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/article 29: основания освобождения страховщика/i),
    ).toBeInTheDocument()

    expect(screen.getByText(/rank #1/i)).toBeInTheDocument()
    expect(screen.getByText(/rank #2/i)).toBeInTheDocument()
    expect(screen.getByText(/final: 15\.53/i)).toBeInTheDocument()
    expect(screen.getByText(/chat: 105\.53/i)).toBeInTheDocument()
  })

  it('renders citation reference strip with links to source cards', async () => {
    const user = userEvent.setup()
    askQuestionMock.mockResolvedValueOnce(chatResponse)

    render(<ChatPage />)

    await user.click(screen.getByRole('button', { name: /ask question/i }))

    const citationStrip = await screen.findByLabelText(/sources used in answer/i)

    expect(within(citationStrip).getByText(/sources used/i)).toBeInTheDocument()
    expect(
      within(citationStrip).getByText(/2 cited sources/i),
    ).toBeInTheDocument()

    const citationLinks = within(citationStrip).getAllByRole('link')

    expect(citationLinks).toHaveLength(2)

    expect(citationLinks[0]).toHaveAttribute('href', '#source-1')
    expect(citationLinks[0]).toHaveTextContent(/\[1\]/)
    expect(citationLinks[0]).toHaveTextContent(/article 839/i)
    expect(citationLinks[0]).toHaveTextContent(/гкрк глава 40/i)

    expect(citationLinks[1]).toHaveAttribute('href', '#source-2')
    expect(citationLinks[1]).toHaveTextContent(/\[2\]/)
    expect(citationLinks[1]).toHaveTextContent(/article 29/i)
    expect(citationLinks[1]).toHaveTextContent(/огповтс/i)
  })

  it('uses selected source limit when asking question', async () => {
    const user = userEvent.setup()
    askQuestionMock.mockResolvedValueOnce(chatResponse)

    render(<ChatPage />)

    await user.selectOptions(screen.getByLabelText(/sources limit/i), '8')
    await user.click(screen.getByRole('button', { name: /ask question/i }))

    expect(askQuestionMock).toHaveBeenCalledWith({
      question: 'Когда страховщик может отказать в выплате?',
      limit: 8,
    })
  })

  it('shows error when question is empty', async () => {
    const user = userEvent.setup()

    render(<ChatPage />)

    const questionInput = screen.getByLabelText(/question/i)

    await user.clear(questionInput)
    await user.click(screen.getByRole('button', { name: /ask question/i }))

    expect(screen.getByText(/question must not be empty/i)).toBeInTheDocument()
    expect(askQuestionMock).not.toHaveBeenCalled()
  })

  it('shows error when askQuestion fails', async () => {
    const user = userEvent.setup()
    askQuestionMock.mockRejectedValueOnce(new Error('network failed'))

    render(<ChatPage />)

    await user.click(screen.getByRole('button', { name: /ask question/i }))

    expect(
      await screen.findByText(/could not ask question/i),
    ).toBeInTheDocument()
  })

  it('submits feedback for returned question log', async () => {
    const user = userEvent.setup()
    askQuestionMock.mockResolvedValueOnce(chatResponse)
    submitFeedbackMock.mockResolvedValueOnce({
      id: 'feedback-1',
      question_log_id: 'log-1',
      user_id: 'user-1',
      rating: 5,
      comment: 'Answer was useful and sources were visible.',
      created_at: '2026-04-26T17:14:43.826941Z',
    })

    render(<ChatPage />)

    await user.click(screen.getByRole('button', { name: /ask question/i }))

    expect(
      await screen.findByRole('heading', { name: /rate this answer/i }),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /submit feedback/i }))

    expect(submitFeedbackMock).toHaveBeenCalledWith({
      question_log_id: 'log-1',
      rating: 5,
      comment: 'Answer was useful and sources were visible.',
    })

    expect(
      await screen.findByText(/feedback submitted successfully/i),
    ).toBeInTheDocument()
  })
})