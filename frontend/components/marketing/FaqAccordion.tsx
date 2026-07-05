'use client'

import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ChevronDown } from 'lucide-react'
import { FAQ_ITEMS, type FaqItem } from './faq-data'

export { FAQ_ITEMS, type FaqItem }

function FaqRow({ item, open, onToggle }: { item: FaqItem; open: boolean; onToggle: () => void }) {
  return (
    <div className={`glass overflow-hidden rounded-xl transition-all duration-300 ${open ? 'border-val-cyan/40 shadow-[0_0_15px_rgba(0,240,255,0.1)]' : ''}`}>
      <button
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left"
      >
        <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:gap-3">
          <span className={`text-[9px] font-bold tracking-widest uppercase border px-2 py-0.5 rounded-full ${open ? 'border-val-cyan/30 text-val-cyan bg-val-cyan/5' : 'border-[#1F2130] text-[#7A8496]'}`}>{item.tag}</span>
          <span className={`font-semibold transition-colors ${open ? 'text-white' : 'text-[#F0F1F5]'}`}>{item.q}</span>
        </div>
        <ChevronDown
          className={`h-4 w-4 flex-shrink-0 transition-transform duration-300 ${
            open ? 'rotate-180 text-val-cyan' : 'text-val-accent'
          }`}
        />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
          >
            <p className="px-6 pb-5 text-sm leading-relaxed text-[#7A8496]">{item.a}</p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export function FaqAccordion({ items = FAQ_ITEMS }: { items?: FaqItem[] }) {
  const [openIdx, setOpenIdx] = useState<number | null>(0)
  return (
    <div className="space-y-3">
      {items.map((item, i) => (
        <FaqRow
          key={item.q}
          item={item}
          open={openIdx === i}
          onToggle={() => setOpenIdx(openIdx === i ? null : i)}
        />
      ))}
    </div>
  )
}
