import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { useRouter } from 'next/navigation'
import SettingsPage from '../page'
import { useAuthStore } from '@/lib/store'
import * as api from '@/lib/api'

vi.mock('next/navigation', () => ({
  useRouter: vi.fn(() => ({ push: vi.fn() })),
}))

vi.mock('@/lib/storage', () => ({ clearAnalyses: vi.fn() }))

vi.mock('@/components/ui/PageTransition', () => ({
  PageTransition: ({ children, className }: any) => <div className={className}>{children}</div>,
}))

vi.mock('@/components/ui/motion', () => ({
  Reveal: ({ children, className }: any) => <div className={className}>{children}</div>,
}))

// Reset auth store between tests
beforeEach(() => {
  useAuthStore.setState({ user: null, isAuthenticated: false, isLoading: false })
  vi.restoreAllMocks()
})

describe('SettingsPage — Riot ID form', () => {

  it('renders empty input when no Riot ID is linked', () => {
    render(<SettingsPage />)
    const input = screen.getByPlaceholderText('PlayerName#NA1') as HTMLInputElement
    expect(input.value).toBe('')
  })

  it('shows linked Riot ID and Update button when user has riotId', () => {
    useAuthStore.setState({
      user: { id: '1', email: 'a@b.com', riotId: 'TenZ#NA1', gameName: 'TenZ', tagLine: 'NA1' },
      isAuthenticated: true,
      isLoading: false,
    })
    render(<SettingsPage />)
    expect(screen.getByText('TenZ#NA1')).toBeDefined()
    expect(screen.getByRole('button', { name: 'Update' })).toBeDefined()
  })

  it('shows Link button when no Riot ID is set', () => {
    render(<SettingsPage />)
    expect(screen.getByRole('button', { name: 'Link' })).toBeDefined()
  })

  it('shows format error when input lacks #', async () => {
    render(<SettingsPage />)
    const input = screen.getByPlaceholderText('PlayerName#NA1')
    fireEvent.change(input, { target: { value: 'BadName' } })
    fireEvent.click(screen.getByRole('button', { name: 'Link' }))
    expect(screen.getByTestId('riot-msg').textContent).toBe('Format: Name#TAG')
  })

  it('updates auth store and shows success on valid link', async () => {
    vi.spyOn(api.authApi, 'linkRiotId').mockResolvedValue({ message: 'linked' })
    useAuthStore.setState({
      user: { id: '1', email: 'a@b.com', riotId: '', gameName: '', tagLine: '' },
      isAuthenticated: true,
      isLoading: false,
    })
    render(<SettingsPage />)
    const input = screen.getByPlaceholderText('PlayerName#NA1')
    fireEvent.change(input, { target: { value: 'TenZ#NA1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Link' }))
    await waitFor(() => screen.getByTestId('riot-msg'))
    expect(screen.getByTestId('riot-msg').textContent).toBe('Riot ID linked.')
    expect(useAuthStore.getState().user?.riotId).toBe('TenZ#NA1')
  })

  it('shows error message when API call fails', async () => {
    vi.spyOn(api.authApi, 'linkRiotId').mockRejectedValue(new Error('API 501: not implemented'))
    render(<SettingsPage />)
    const input = screen.getByPlaceholderText('PlayerName#NA1')
    fireEvent.change(input, { target: { value: 'Player#EU1' } })
    fireEvent.click(screen.getByRole('button', { name: 'Link' }))
    await waitFor(() => screen.getByTestId('riot-msg'))
    expect(screen.getByTestId('riot-msg').textContent).toContain('not implemented')
  })

})

describe('SettingsPage — sign out', () => {

  it('calls backend signout and redirects to /', async () => {
    const push = vi.fn()
    ;(useRouter as any).mockReturnValue({ push })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true }))

    render(<SettingsPage />)
    fireEvent.click(screen.getByText('Sign out and clear local data'))
    await waitFor(() => expect(push).toHaveBeenCalledWith('/'))
    vi.unstubAllGlobals()
  })

  it('clears auth store on sign out', async () => {
    useAuthStore.setState({
      user: { id: '1', email: 'a@b.com', riotId: 'TenZ#NA1', gameName: 'TenZ', tagLine: 'NA1' },
      isAuthenticated: true,
      isLoading: false,
    })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true }))
    ;(useRouter as any).mockReturnValue({ push: vi.fn() })

    render(<SettingsPage />)
    fireEvent.click(screen.getByText('Sign out and clear local data'))
    await waitFor(() => expect(useAuthStore.getState().user).toBeNull())
    vi.unstubAllGlobals()
  })

})
