import { Info } from 'lucide-react'
import type { IncompleteReason } from '../types'

const REASON: Record<IncompleteReason, string> = {
  time_budget: 'the time limit for one search',
  step_budget: 'the limit on matching steps for a photo',
  candidate_cap: 'the limit on how many near matches are scored',
}

export function IncompleteNotice({ reasons, unexamined }: { reasons: IncompleteReason[]; unexamined: number }) {
  if (reasons.length === 0) return null
  return (
    <div role="status" className="flex gap-3 rounded-lg bg-buff px-4 py-3 text-sm text-buff-ink">
      <Info size={18} className="mt-0.5 shrink-0" aria-hidden />
      <p className="leading-relaxed">
        <strong className="font-semibold">Results are incomplete.</strong> The search stopped at{' '}
        {reasons.map((r) => REASON[r]).join(' and ')}.{' '}
        {unexamined > 0 && (
          <>
            At least {unexamined.toLocaleString()} {unexamined === 1 ? 'photo was' : 'photos were'} not checked, so counts
            are “at least” figures.{' '}
          </>
        )}
        Photos marked Unverified may still match.
      </p>
    </div>
  )
}
