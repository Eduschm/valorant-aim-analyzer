'use client'

import { useEffect, useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Cpu, Target, Swords, Activity } from 'lucide-react'

type AnalysisType = 'perfect' | 'overshoot' | 'undershoot' | 'spray'

interface TargetItem {
  id: number
  x: number // percentage 15-85
  y: number // percentage 20-75
  size: number
  status: 'active' | 'hit' | 'missed'
}

const MODES: AnalysisType[] = ['perfect', 'overshoot', 'undershoot', 'spray']
const WEAPONS = ['Vandal', 'Phantom', 'Operator', 'Sheriff']

export function AimVisualizer() {
  const [mode, setMode] = useState<AnalysisType>('perfect')
  const [targets, setTargets] = useState<TargetItem[]>([])
  const [crosshairPos, setCrosshairPos] = useState({ x: 50, y: 50 })
  const [laserLine, setLaserLine] = useState<{ x1: number; y1: number; x2: number; y2: number } | null>(null)
  const [diagnosticText, setDiagnosticText] = useState('SYSTEM INIT: Telemetry scan active.')
  const [diagnosticCode, setDiagnosticCode] = useState('OK_AIM_STEADY')
  const [stats, setStats] = useState({ shots: 0, headshots: 0, score: 0 })
  const [floatingTexts, setFloatingTexts] = useState<{ id: number; text: string; x: number; y: number; color: string }[]>([])
  const [activeWeapon, setActiveWeapon] = useState('Vandal')

  const containerRef = useRef<HTMLDivElement>(null)
  const targetIdRef = useRef(0)
  const textIdRef = useRef(0)

  const spawnTarget = (weaponName: string) => {
    targetIdRef.current += 1
    const newTarget: TargetItem = {
      id: targetIdRef.current,
      x: 25 + Math.random() * 50,
      y: 25 + Math.random() * 40,
      size: weaponName === 'Operator' ? 30 : 22,
      status: 'active',
    }
    setTargets([newTarget])
    return newTarget
  }

  // Automatic simulation engine loop
  useEffect(() => {
    let timeoutId: NodeJS.Timeout
    let active = true
    let shotIndex = 0

    const runLoop = async () => {
      if (!active) return

      // Cycle modes every 3 shots
      const currentMode = MODES[Math.floor(shotIndex / 3) % MODES.length]
      setMode(currentMode)

      // Randomly cycle weapon styles
      const currentWeapon = WEAPONS[Math.floor(shotIndex / 4) % WEAPONS.length]
      setActiveWeapon(currentWeapon)

      const t = spawnTarget(currentWeapon)

      // 1. Wait a bit at target spawn
      await new Promise(r => { timeoutId = setTimeout(r, 450) })
      if (!active) return

      // 2. Compute aim crosshair position based on active mode
      let targetAimX = t.x
      let targetAimY = t.y

      if (currentMode === 'overshoot') {
        targetAimX = t.x + (Math.random() > 0.5 ? 3.5 : -3.5)
        targetAimY = t.y - (2.5 + Math.random() * 2) // aiming too high
      } else if (currentMode === 'undershoot') {
        targetAimX = t.x + (Math.random() > 0.5 ? 2.5 : -2.5)
        targetAimY = t.y + (2.5 + Math.random() * 2) // aiming too low
      } else if (currentMode === 'spray') {
        targetAimX = t.x + (4.5 + Math.random() * 5)
        targetAimY = t.y + (1.5 + Math.random() * 3)
      }

      // Smooth move crosshair to target aim location
      setCrosshairPos({ x: targetAimX, y: targetAimY })
      setStats(s => ({ ...s, shots: s.shots + 1 }))

      // 3. Shoot laser line
      setLaserLine({ x1: 50, y1: 50, x2: targetAimX, y2: targetAimY })
      await new Promise(r => { timeoutId = setTimeout(r, 120) })
      if (!active) return
      setLaserLine(null)

      // 4. Classify outcome
      let label = ''
      let colorClass = ''
      if (currentMode === 'perfect') {
        label = 'Perfect Headshot! [100%]'
        colorClass = 'text-emerald-400 font-bold'
        setStats(s => ({ ...s, headshots: s.headshots + 1, score: s.score + 100 }))
        setTargets(curr => curr.map(item => item.id === t.id ? { ...item, status: 'hit' } : item))
        setDiagnosticCode('AIM_PERFECT')
        setDiagnosticText(`COACH: Headshot with ${currentWeapon}. Perfect alignment.`)
      } else if (currentMode === 'overshoot') {
        label = 'Overshoot (+12px)'
        colorClass = 'text-red-400 font-semibold'
        setTargets(curr => curr.map(item => item.id === t.id ? { ...item, status: 'missed' } : item))
        setDiagnosticCode('AIM_ERR_OVERSHOOT')
        setDiagnosticText(`COACH: Target overshot with ${currentWeapon}. Lower sensitivity.`)
      } else if (currentMode === 'undershoot') {
        label = 'Undershoot (-16px)'
        colorClass = 'text-orange-400 font-semibold'
        setTargets(curr => curr.map(item => item.id === t.id ? { ...item, status: 'missed' } : item))
        setDiagnosticCode('AIM_ERR_UNDERSHOOT')
        setDiagnosticText(`COACH: Target undershot. Swiping is too short.`)
      } else {
        label = 'Recoil Deviation'
        colorClass = 'text-purple-400 font-semibold'
        setTargets(curr => curr.map(item => item.id === t.id ? { ...item, status: 'missed' } : item))
        setDiagnosticCode('AIM_ERR_SPRAY')
        setDiagnosticText(`COACH: Control spray bloom. Burst fire for accuracy.`)
      }

      textIdRef.current += 1
      const textId = textIdRef.current
      setFloatingTexts(curr => [...curr, { id: textId, text: label, x: targetAimX, y: targetAimY - 6, color: colorClass }])

      // Clean floating text
      setTimeout(() => {
        setFloatingTexts(curr => curr.filter(item => item.id !== textId))
      }, 1400)

      // Reset crosshair to center
      await new Promise(r => { timeoutId = setTimeout(r, 700) })
      if (!active) return
      setCrosshairPos({ x: 50, y: 50 })

      // Next spawn cycle delay
      await new Promise(r => { timeoutId = setTimeout(r, 550) })
      
      shotIndex++
      if (active) runLoop()
    }

    runLoop()

    return () => {
      active = false
      clearTimeout(timeoutId)
    }
  }, [])

  return (
    <div className="flex flex-col h-full rounded-xl border border-[#1F2130] bg-[#0A0D1A] overflow-hidden shadow-2xl relative">
      {/* Simulation title bar */}
      <div className="flex items-center justify-between border-b border-[#1F2130] bg-[#0E1225] px-4.5 py-3 font-mono">
        <div className="flex items-center gap-2">
          <span className="flex h-1.5 w-1.5 rounded-full bg-val-accent animate-pulse" />
          <span className="text-[10px] uppercase font-bold tracking-widest text-[#F0F1F5] flex items-center gap-1.5">
            <Cpu className="w-3.5 h-3.5 text-val-accent animate-spin-slow" /> YOLO CV Aim Diagnostics
          </span>
        </div>
        <div className="flex items-center gap-2 text-[9px] text-[#7A8496]">
          <span className="border border-val-accent/20 bg-val-accent/5 text-val-accent px-2 py-0.5 rounded uppercase font-bold">
            Live Feed
          </span>
        </div>
      </div>

      {/* Simulator canvas */}
      <div
        ref={containerRef}
        className="relative h-64 md:h-72 w-full bg-radial-glow overflow-hidden cursor-default select-none"
        style={{
          backgroundImage:
            'radial-gradient(circle, rgba(67, 97, 238, 0.04) 1px, transparent 1px)',
          backgroundSize: '18px 18px',
        }}
      >
        {/* Active tracking classification indicator badge */}
        <div className="absolute top-3 left-3 z-30 font-mono text-[9px] uppercase tracking-wider">
          <span className={`px-2 py-0.5 border rounded-full font-bold ${
            mode === 'perfect' 
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400'
              : mode === 'overshoot'
              ? 'border-val-danger/30 bg-val-danger/10 text-val-danger'
              : mode === 'undershoot'
              ? 'border-orange-500/30 bg-orange-500/10 text-orange-400'
              : 'border-purple-500/30 bg-purple-500/10 text-purple-400'
          }`}>
            Status: {mode}
          </span>
          <span className="ml-2 px-2 py-0.5 border border-[#1F2130] bg-[#11131E] text-[#7A8496] rounded-full">
            Weapon: {activeWeapon}
          </span>
        </div>

        {/* Target Dummies */}
        <AnimatePresence>
          {targets.map(t => (
            t.status === 'active' ? (
              <div
                key={t.id}
                style={{ left: `${t.x}%`, top: `${t.y}%` }}
                className="absolute -translate-x-1/2 -translate-y-1/2 select-none z-10 animate-target-pop"
              >
                {/* Target dummy Head */}
                <div
                  className="rounded-full bg-red-600/35 border-2 border-red-500 flex items-center justify-center relative shadow-[0_0_15px_rgba(239,68,68,0.4)]"
                  style={{ width: `${t.size}px`, height: `${t.size}px` }}
                >
                  <div className="w-1 h-1 rounded-full bg-white animate-pulse" />
                </div>
                {/* Target dummy Body */}
                <div
                  className="border border-[#2A2D40] bg-[#11131E]/80 rounded-t-xl mx-auto mt-0.5 opacity-60 flex justify-center pt-1"
                  style={{ width: `${t.size * 1.5}px`, height: '40px' }}
                />
              </div>
            ) : t.status === 'hit' ? (
              // Hit glow animation
              <div
                key={t.id}
                style={{ left: `${t.x}%`, top: `${t.y}%` }}
                className="absolute -translate-x-1/2 -translate-y-1/2 pointer-events-none z-10"
              >
                <div className="w-8 h-8 rounded-full border-2 border-emerald-400 bg-emerald-500/10 animate-hit-glow" />
              </div>
            ) : null
          ))}
        </AnimatePresence>

        {/* Laser shooting line */}
        {laserLine && (
          <svg className="absolute inset-0 w-full h-full pointer-events-none z-20">
            <line
              x1={`${laserLine.x1}%`}
              y1={`${laserLine.y1}%`}
              x2={`${laserLine.x2}%`}
              y2={`${laserLine.y2}%`}
              stroke={activeWeapon === 'Operator' ? '#ff4655' : activeWeapon === 'Phantom' ? '#d980fa' : '#4361EE'}
              className="animate-laser-fade"
              strokeLinecap="round"
            />
          </svg>
        )}

        {/* Crosshair indicator */}
        <motion.div
          animate={{ left: `${crosshairPos.x}%`, top: `${crosshairPos.y}%` }}
          transition={{ type: 'spring', stiffness: 220, damping: 25 }}
          className="absolute -translate-x-1/2 -translate-y-1/2 pointer-events-none z-20 flex items-center justify-center"
        >
          {/* Valorant crosshair lines */}
          <div className="relative w-5 h-5 flex items-center justify-center">
            <div className="absolute w-[1.5px] h-[6px] bg-emerald-400 top-0" style={{ transform: 'translateY(-2px)' }} />
            <div className="absolute w-[1.5px] h-[6px] bg-emerald-400 bottom-0" style={{ transform: 'translateY(2px)' }} />
            <div className="absolute h-[1.5px] w-[6px] bg-emerald-400 left-0" style={{ transform: 'translateX(-2px)' }} />
            <div className="absolute h-[1.5px] w-[6px] bg-emerald-400 right-0" style={{ transform: 'translateX(2px)' }} />
            <div className="w-1 h-1 rounded-full bg-emerald-400 opacity-95" />
          </div>
        </motion.div>

        {/* Floating feedback texts */}
        {floatingTexts.map(f => (
          <motion.div
            key={f.id}
            initial={{ opacity: 0, y: 0 }}
            animate={{ opacity: 1, y: -20 }}
            exit={{ opacity: 0 }}
            style={{ left: `${f.x}%`, top: `${f.y}%` }}
            className={`absolute -translate-x-1/2 text-[9px] font-mono px-1.5 py-0.5 rounded bg-[#070B18]/90 border border-white/10 shadow-lg z-30 ${f.color}`}
          >
            {f.text}
          </motion.div>
        ))}

        {/* Diagnostic HUD Overlay */}
        <div className="absolute bottom-3 left-4 right-4 pointer-events-none flex justify-between items-end font-mono text-[9px] text-[#7A8496] z-10 bg-gradient-to-t from-[#0A0D1A]/95 to-transparent p-2 rounded">
          <div className="flex flex-col gap-0.5">
            <span className="text-[#42495A] uppercase font-bold text-[8px] tracking-wider">Classification telemetry</span>
            <span className={diagnosticCode.includes('ERR') ? 'text-val-danger font-semibold' : 'text-emerald-400 font-semibold'}>
              {diagnosticCode}
            </span>
          </div>
          <div className="text-right max-w-[65%]">
            <span className="text-[#F0F1F5] truncate block font-semibold">{diagnosticText}</span>
          </div>
        </div>
      </div>

      {/* Telemetry Stats Display Row */}
      <div className="grid grid-cols-3 divide-x divide-[#1F2130] border-t border-[#1F2130] bg-[#0C1024]/40 text-center font-mono py-3.5">
        <div>
          <span className="block text-[8px] uppercase tracking-wider text-[#42495A]">Diagnostic Score</span>
          <span className="text-sm font-bold text-[#F0F1F5] mt-0.5 block">{stats.score}</span>
        </div>
        <div>
          <span className="block text-[8px] uppercase tracking-wider text-[#42495A]">Hit Accuracy</span>
          <span className="text-sm font-bold text-emerald-400 mt-0.5 block">
            {stats.shots > 0 ? ((stats.headshots / stats.shots) * 100).toFixed(0) : '0'}% HS
          </span>
        </div>
        <div>
          <span className="block text-[8px] uppercase tracking-wider text-[#42495A]">Shots Modeled</span>
          <span className="text-sm font-bold text-[#7A8496] mt-0.5 block">{stats.shots} hits</span>
        </div>
      </div>
    </div>
  )
}
