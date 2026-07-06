import type { Metadata } from 'next'
import { SiteHeader } from '@/components/layout/SiteHeader'
import { SiteFooter } from '@/components/layout/SiteFooter'
import { FaqClient } from './FaqClient'

export const metadata: Metadata = {
  title: 'FAQ — AimLab VAL',
  description:
    'Frequently asked questions about AimLab VAL: is it allowed by Riot, how accurate is it, is your data safe, what it costs, and which regions are supported.',
}

export default function FaqPage() {
  return (
    <div className="relative min-h-screen overflow-hidden bg-[#070B18]">
      <div className="pointer-events-none absolute inset-0 bg-radial-glow" />
      <SiteHeader />

      <main className="relative mx-auto max-w-3xl px-6 pt-32 pb-24">
        <FaqClient />
      </main>

      <SiteFooter />
    </div>
  )
}
