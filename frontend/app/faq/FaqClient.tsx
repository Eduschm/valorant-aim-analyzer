'use client'

import { useState } from 'react'
import { Search } from 'lucide-react'
import Link from 'next/link'
import { FaqAccordion, FAQ_ITEMS } from '@/components/marketing/FaqAccordion'

// Derived from the shared FAQ data so the filter list can never drift out of
// sync with the tags actually present in faq-data.ts.
const CATEGORIES = ['All', ...Array.from(new Set(FAQ_ITEMS.map((item) => item.tag)))]

export function FaqClient() {
  const [search, setSearch] = useState('')
  const [activeCategory, setActiveCategory] = useState('All')

  const filteredItems = FAQ_ITEMS.filter((item) => {
    const matchesSearch = item.q.toLowerCase().includes(search.toLowerCase()) || item.a.toLowerCase().includes(search.toLowerCase())
    const matchesCategory = activeCategory === 'All' || item.tag === activeCategory
    return matchesSearch && matchesCategory
  })

  return (
    <>
      <p className="mb-2 text-xs uppercase tracking-[0.3em] text-val-accent">FAQ</p>
      <h1 className="font-display text-4xl font-bold tracking-tight md:text-5xl">
        Frequently asked questions
      </h1>
      <p className="mt-4 max-w-xl text-lg leading-relaxed text-[#7A8496]">
        Everything people ask before their first analysis. Still stuck? Read the{' '}
        <Link href="/guide" className="text-val-accent hover:underline">guide</Link>.
      </p>

      {/* Search and Filters */}
      <div className="mt-8 space-y-4">
        <div className="relative">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-[#7A8496]" />
          <input
            type="text"
            placeholder="Search questions..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-[#111318] border border-[#1F2130] rounded-lg pl-11 pr-4 py-3 text-sm text-[#F0F1F5] placeholder-[#42495A] focus:outline-none focus:border-val-accent transition font-mono"
          />
        </div>
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map(cat => (
            <button
              key={cat}
              onClick={() => setActiveCategory(cat)}
              className={`px-3 py-1.5 text-[10px] uppercase tracking-widest font-bold rounded-full transition ${
                activeCategory === cat 
                  ? 'bg-val-cyan/10 border border-val-cyan/30 text-val-cyan'
                  : 'bg-[#0A0D1A] border border-[#1F2130] text-[#7A8496] hover:border-[#42495A] hover:text-[#F0F1F5]'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-8">
        {filteredItems.length > 0 ? (
          <FaqAccordion items={filteredItems} />
        ) : (
          <div className="text-center py-10 text-sm text-[#7A8496] border border-[#1F2130] rounded-xl glass">
            No questions found matching your criteria.
          </div>
        )}
      </div>
    </>
  )
}
