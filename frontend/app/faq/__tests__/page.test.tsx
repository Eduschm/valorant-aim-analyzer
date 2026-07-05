import { describe, it, expect, afterEach } from 'vitest'
import { render, screen, cleanup } from '@testing-library/react'

vi.mock('next/navigation', () => ({ usePathname: () => '/faq' }))

describe('FaqPage', () => {
  afterEach(cleanup)

  it('renders the FAQ heading and questions via FaqClient', async () => {
    const { default: FaqPage } = await import('@/app/faq/page')
    render(<FaqPage />)
    expect(screen.getByRole('heading', { name: /Frequently asked questions/i, level: 1 })).toBeInTheDocument()
    expect(screen.getByText(/Is this allowed by Riot/i)).toBeInTheDocument()
    // FaqClient's search + category filter UI should be present exactly once
    // (no duplicated static header/accordion left over from the old page markup).
    expect(screen.getAllByRole('heading', { name: /Frequently asked questions/i, level: 1 })).toHaveLength(1)
    expect(screen.getByPlaceholderText(/search questions/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'BILLING' })).toBeInTheDocument()
  })
})
