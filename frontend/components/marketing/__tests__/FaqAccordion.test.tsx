import { describe, it, expect, afterEach } from 'vitest'
import { render, screen, fireEvent, cleanup, waitFor } from '@testing-library/react'
import { FaqAccordion } from '@/components/marketing/FaqAccordion'

describe('FaqAccordion', () => {
  afterEach(cleanup)

  it('renders a list of items', () => {
    const items = [
      { q: 'Q1', a: 'A1', tag: 'GEN' },
      { q: 'Q2', a: 'A2', tag: 'GEN' },
    ]
    render(<FaqAccordion items={items} />)
    expect(screen.getByText('Q1')).toBeInTheDocument()
    expect(screen.getByText('Q2')).toBeInTheDocument()
  })

  it('expands and collapses answers', async () => {
    const items = [
      { q: 'First question?', a: 'First answer.', tag: 'GEN' },
      { q: 'Second question?', a: 'Second answer.', tag: 'GEN' },
    ]
    render(<FaqAccordion items={items} />)
    // First item is open by default; the second answer is hidden until clicked.
    expect(screen.queryByText('Second answer.')).not.toBeInTheDocument()
    fireEvent.click(screen.getByText('Second question?'))
    await waitFor(() => expect(screen.getByText('Second answer.')).toBeInTheDocument())
  })

  it('marks the open row with aria-expanded', () => {
    const items = [{ q: 'Only one?', a: 'Yes.', tag: 'GEN' }]
    render(<FaqAccordion items={items} />)
    expect(screen.getByRole('button', { name: /Only one/i })).toHaveAttribute('aria-expanded', 'true')
  })
})
