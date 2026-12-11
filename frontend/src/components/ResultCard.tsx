import type { ResultRow } from '../types'
import { PhotoFrame } from './PhotoFrame'
import { STATUS_LABEL, StatusBadge } from './StatusBadge'

interface Props {
  result: ResultRow
  scoreLine: string
  onOpen: () => void
}

export function ResultCard({ result, scoreLine, onOpen }: Props) {
  return (
    <li className="rise">
      <button
        type="button"
        data-photo={result.image_id}
        onClick={onOpen}
        aria-label={`Photo ${result.image_id}. ${STATUS_LABEL[result.status]} match. ${scoreLine}. Open details`}
        className="group block w-full rounded-lg text-left"
      >
        <div className="relative aspect-[4/3] overflow-hidden rounded-lg shadow-raised transition-transform duration-200 ease-out group-hover:-translate-y-0.5 group-active:scale-[0.985]">
          <PhotoFrame
            url={result.url}
            available={result.available}
            alt=""
            className="absolute inset-0 h-full w-full"
          />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-1/2 bg-gradient-to-t from-navy-deep/60 to-transparent" />
          <StatusBadge status={result.status} className="absolute bottom-2 left-2" />
        </div>
        <p className="tabular mt-1.5 text-sm text-ink-soft group-hover:text-ink">{scoreLine}</p>
      </button>
    </li>
  )
}
