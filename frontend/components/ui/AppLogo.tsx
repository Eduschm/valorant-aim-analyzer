'use client'

import Link from 'next/link'

export function AppLogo({ className = '', size = 'md' }: { className?: string; size?: 'sm' | 'md' | 'lg' }) {
  const outerSize = size === 'sm' ? 'h-7 w-7' : size === 'lg' ? 'h-10 w-10' : 'h-8.5 w-8.5'
  const svgSize = size === 'sm' ? 'h-4 w-4' : size === 'lg' ? 'h-6 w-6' : 'h-5 w-5'
  const textSize = size === 'sm' ? 'text-sm' : size === 'lg' ? 'text-xl' : 'text-base'

  return (
    <Link href="/" className={`flex items-center gap-2.5 group ${className}`}>
      <span className={`relative flex ${outerSize} items-center justify-center clip-corner-sm bg-gradient-to-br from-val-accent via-[#6E3CFF] to-val-accent-dark shadow-accent-glow-sm transition-all duration-300 group-hover:scale-105 group-hover:shadow-[0_0_15px_rgba(67,97,238,0.45)]`}>
        {/* Glow backdrop layer */}
        <span className="absolute inset-0 bg-white/5 opacity-0 group-hover:opacity-100 transition-opacity" />
        <span className="absolute inset-0 bg-val-accent/40 blur-md opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
        
        {/* Dynamic crosshair spinning SVG */}
        <svg className={`relative z-10 ${svgSize} text-white fill-none animate-spin-slow`} viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
          <circle cx="12" cy="12" r="9" className="stroke-white/20" />
          <circle cx="12" cy="12" r="9" className="stroke-white" strokeDasharray="18 42" />
          <line x1="12" y1="2" x2="12" y2="5" />
          <line x1="12" y1="19" x2="12" y2="22" />
          <line x1="2" y1="12" x2="5" y2="12" />
          <line x1="19" y1="12" x2="22" y2="12" />
          <circle cx="12" cy="12" r="1.5" className="fill-white" />
        </svg>
      </span>
      <span className={`font-display ${textSize} font-bold tracking-widest uppercase`}>
        <span className="text-val-accent transition-colors group-hover:text-white">AimLab</span>
        <span className="text-[#F0F1F5] font-light transition-all group-hover:text-val-cyan group-hover:drop-shadow-[0_0_8px_rgba(0,240,255,0.8)]">VAL</span>
      </span>
    </Link>
  )
}
