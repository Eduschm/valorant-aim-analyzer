'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { clearAnalyses } from '@/lib/storage'
import { useAuthStore } from '@/lib/store'
import { authApi } from '@/lib/api'
import { PageTransition } from '@/components/ui/PageTransition'
import { Reveal } from '@/components/ui/motion'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export default function SettingsPage() {
  const router = useRouter()
  const { user, setUser, logout } = useAuthStore()

  const [riotId,     setRiotId]     = useState(user?.riotId ?? '')
  const [savingRiot, setSavingRiot] = useState(false)
  const [riotMsg,    setRiotMsg]    = useState('')
  const [devLoading, setDevLoading] = useState(false)
  const [devMsg,     setDevMsg]     = useState('')

  const handleSignOut = async () => {
    try {
      await fetch(`${API_URL}/api/v1/auth/signout`, {
        method: 'POST',
        credentials: 'include',
      })
    } catch {
      // Proceed with local cleanup even if the backend call fails
    }
    logout()
    clearAnalyses()
    router.push('/')
  }

  const handleLinkRiotId = async () => {
    if (!riotId.includes('#')) { setRiotMsg('Format: Name#TAG'); return }
    setSavingRiot(true); setRiotMsg('')
    try {
      await authApi.linkRiotId(riotId)
      if (user) setUser({ ...user, riotId })
      setRiotMsg('Riot ID linked.')
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to connect to API.'
      setRiotMsg(msg.replace(/^API \d+: /, '') || 'Failed — is the API running?')
    } finally {
      setSavingRiot(false)
    }
  }

  const handleDevBypass = async () => {
    setDevLoading(true); setDevMsg('')
    try {
      const res = await fetch(`${API_URL}/api/v1/dev/create-account`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: 'dev@localhost' }),
        credentials: 'include',
      })
      setDevMsg(res.ok ? 'Dev session created.' : 'Failed — start API with DEV_MODE=true')
    } catch { setDevMsg('Cannot reach API at localhost:8000') }
    finally { setDevLoading(false) }
  }

  const linkedRiotId = user?.riotId || ''

  return (
    <PageTransition className="mx-auto max-w-xl space-y-6 p-6 sm:p-8">

      <div>
        <p className="mb-2 text-xs uppercase tracking-[0.3em] text-[#FF4655]">Settings</p>
        <h1 className="font-display text-3xl font-bold tracking-tight">Account</h1>
      </div>

      {/* Account */}
      <Reveal className="glass space-y-4 rounded-xl p-6">
        <p className="text-xs uppercase tracking-widest text-[#42495A]">Account info</p>
        <div>
          <label className="block text-[#42495A] text-xs uppercase tracking-widest mb-2">Email</label>
          <input value={user?.email ?? 'dev@localhost'} disabled
            className="w-full bg-[#0A0B0F] border border-[#1F2130] text-[#42495A] text-sm px-4 py-2.5 disabled:opacity-50" />
          {!user && (
            <p className="text-[#42495A] text-xs mt-1">Auth not yet enabled — email is fixed.</p>
          )}
        </div>
        <div>
          <label className="block text-[#42495A] text-xs uppercase tracking-widest mb-2">
            {linkedRiotId ? 'Riot ID (linked)' : 'Link Riot ID'}
          </label>
          {linkedRiotId && (
            <p className="text-[#7A8496] text-sm font-mono mb-2">{linkedRiotId}</p>
          )}
          <div className="flex gap-2">
            <input
              value={riotId}
              onChange={e => setRiotId(e.target.value)}
              placeholder="PlayerName#NA1"
              className="flex-1 bg-[#0A0B0F] border border-[#1F2130] text-[#F0F1F5] text-sm px-4 py-2.5 focus:outline-none focus:border-[#FF4655] transition placeholder-[#42495A] font-mono"
            />
            <button onClick={handleLinkRiotId} disabled={savingRiot}
              className="clip-corner-sm bg-[#FF4655] text-white text-xs font-semibold px-4 py-2 hover:bg-[#CC3542] transition disabled:opacity-40">
              {savingRiot ? '...' : linkedRiotId ? 'Update' : 'Link'}
            </button>
          </div>
          {riotMsg && (
            <p
              className={`text-xs mt-1 ${riotMsg === 'Riot ID linked.' ? 'text-green-400' : 'text-[#7A8496]'}`}
              data-testid="riot-msg"
            >
              {riotMsg}
            </p>
          )}
        </div>
      </Reveal>

      {/* Usage */}
      <Reveal className="glass space-y-3 rounded-xl p-6" delay={0.05}>
        <div className="flex items-center justify-between">
          <p className="text-xs uppercase tracking-widest text-[#42495A]">Plan</p>
          <span className="text-xs border border-[#1F2130] text-[#7A8496] px-2 py-0.5">Free tier</span>
        </div>
        <p className="text-[#7A8496] text-sm">10 analyses / month · 3 min clip cap</p>
        <button disabled
          className="clip-corner-sm text-xs border border-[#1F2130] text-[#42495A] px-4 py-2 opacity-50 cursor-not-allowed">
          Upgrade, coming soon
        </button>
      </Reveal>

      {/* Dev bypass */}
      <Reveal className="glass space-y-3 rounded-xl p-6" delay={0.1}>
        <p className="text-xs uppercase tracking-widest text-[#42495A]">Developer</p>
        <button onClick={handleDevBypass} disabled={devLoading}
          className="w-full text-left border border-[#1F2130] text-[#7A8496] text-sm py-2.5 px-4 hover:border-[#FF4655]/40 hover:text-[#F0F1F5] transition disabled:opacity-40">
          {devLoading ? 'Creating session...' : 'Create dev session (skip auth)'}
        </button>
        {devMsg && <p className="text-[#7A8496] text-xs">{devMsg}</p>}
        <p className="text-[#42495A] text-xs">Requires API running at localhost:8000 with DEV_MODE=true</p>
      </Reveal>

      {/* Sign out */}
      <Reveal className="glass rounded-xl p-6" delay={0.15}>
        <button onClick={handleSignOut}
          className="text-[#FF4655] text-sm hover:underline">
          Sign out and clear local data
        </button>
      </Reveal>

    </PageTransition>
  )
}
