import { describe, it, expect, afterEach } from 'vitest'
import { render, screen, cleanup } from '@testing-library/react'
import { AppLogo } from '@/components/ui/AppLogo'

describe('AppLogo', () => {
  afterEach(cleanup)

  it('renders without throwing for the sm size', () => {
    render(<AppLogo size="sm" />)
    expect(screen.getByText('AimLab')).toBeInTheDocument()
  })

  it('renders without throwing for the md size', () => {
    render(<AppLogo size="md" />)
    expect(screen.getByText('AimLab')).toBeInTheDocument()
  })

  it('renders without throwing for the lg size', () => {
    render(<AppLogo size="lg" />)
    expect(screen.getByText('AimLab')).toBeInTheDocument()
  })

  it('renders the spin animation class on the crosshair svg', () => {
    const { container } = render(<AppLogo size="md" />)
    const svg = container.querySelector('svg')
    expect(svg).not.toBeNull()
    expect(svg?.getAttribute('class')).toContain('animate-spin-slow')
  })

  it('does not use the invalid h-8.5 Tailwind class at any size (regression guard)', () => {
    const sizes: Array<'sm' | 'md' | 'lg'> = ['sm', 'md', 'lg']
    for (const size of sizes) {
      const { container, unmount } = render(<AppLogo size={size} />)
      const outerSpan = container.querySelector('a > span')
      expect(outerSpan).not.toBeNull()
      expect(outerSpan?.getAttribute('class')).not.toContain('h-8.5')
      unmount()
    }
  })
})
