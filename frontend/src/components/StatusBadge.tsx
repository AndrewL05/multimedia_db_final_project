import type { Status } from '../types'

export const STATUS_LABEL: Record<Status, string> = {
  exact: 'Exact',
  near: 'Near',
  unverified: 'Unverified',
}

export const STATUS_MEANING: Record<Status, string> = {
  exact: 'Every relationship in your query is labelled in this photo, between the same objects.',
  near: 'Some of your query is labelled in this photo, but not all of it.',
  unverified: 'The search ran out of time before this photo could be checked. It may or may not match.',
}

/** Chart symbols: filled mark, open mark, dashed mark */
function Symbol({ status }: { status: Status }) {
  return (
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden className="shrink-0">
      {status === 'exact' && <circle cx="7" cy="7" r="5.5" fill="#a3206f" />}
      {status === 'near' && <circle cx="7" cy="7" r="4.75" fill="none" stroke="#a3206f" strokeWidth="1.75" />}
      {status === 'unverified' && (
        <circle cx="7" cy="7" r="4.75" fill="none" stroke="#11242c" strokeWidth="1.75" strokeDasharray="2.6 2" />
      )}
    </svg>
  )
}

export function StatusBadge({ status, className = '' }: { status: Status; className?: string }) {
  return (
    <span
      className={`inline-flex h-7 items-center gap-1.5 rounded-full bg-white px-2.5 text-sm font-semibold text-ink shadow-raised ${className}`}
    >
      <Symbol status={status} />
      {STATUS_LABEL[status]}
    </span>
  )
}
