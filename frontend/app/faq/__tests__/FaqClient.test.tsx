import { describe, it, expect, afterEach } from 'vitest'
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react'
import { FaqClient } from '@/app/faq/FaqClient'

describe('FaqClient', () => {
  afterEach(cleanup)

  it('renders all FAQ questions by default', () => {
    render(<FaqClient />)
    expect(screen.getByText(/Is this allowed by Riot/i)).toBeInTheDocument()
    expect(screen.getByText(/How accurate is the analysis/i)).toBeInTheDocument()
    expect(screen.getByText(/What does it cost/i)).toBeInTheDocument()
  })

  it('filters visible questions by search query', async () => {
    render(<FaqClient />)
    const searchInput = screen.getByPlaceholderText(/search questions/i)

    fireEvent.change(searchInput, { target: { value: 'headshot' } })

    await waitFor(() => {
      expect(screen.getByText(/How accurate is the analysis/i)).toBeInTheDocument()
    })
    expect(screen.queryByText(/Is this allowed by Riot/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/What does it cost/i)).not.toBeInTheDocument()
  })

  it('shows a no-results message when the search matches nothing', async () => {
    render(<FaqClient />)
    const searchInput = screen.getByPlaceholderText(/search questions/i)

    fireEvent.change(searchInput, { target: { value: 'zzzzzznomatch' } })

    await waitFor(() => {
      expect(screen.getByText(/No questions found matching your criteria/i)).toBeInTheDocument()
    })
  })

  it('narrows results to the selected category', async () => {
    render(<FaqClient />)

    fireEvent.click(screen.getByRole('button', { name: 'BILLING' }))

    await waitFor(() => {
      expect(screen.getByText(/What does it cost/i)).toBeInTheDocument()
    })
    expect(screen.queryByText(/Is this allowed by Riot/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/How accurate is the analysis/i)).not.toBeInTheDocument()
  })

  it('returns to showing every question when "All" is reselected', async () => {
    render(<FaqClient />)

    fireEvent.click(screen.getByRole('button', { name: 'BILLING' }))
    await waitFor(() => {
      expect(screen.queryByText(/Is this allowed by Riot/i)).not.toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: 'All' }))
    await waitFor(() => {
      expect(screen.getByText(/Is this allowed by Riot/i)).toBeInTheDocument()
    })
  })
})
