import type { Example } from '../examples'
import { EXAMPLES } from '../examples'
import { useExampleThumbs } from '../useExampleThumbs'
import { Chain } from './Chain'
import { STATUS_LABEL, STATUS_MEANING, StatusBadge } from './StatusBadge'

export function EmptyState({ onExample }: { onExample: (e: Example) => void }) {
  const thumbs = useExampleThumbs()
  return (
    <section aria-labelledby="start-title" className="rise">
      <h2 id="start-title" className="max-w-xl text-2xl font-semibold leading-snug">
        Search photos by how things relate, not just what they contain
      </h2>
      <p className="mt-2 max-w-xl text-base leading-relaxed text-ink-soft">
        A person <em>beside</em> a car is not a person <em>in</em> a car. Try an example, or build your own query
        <span className="lg:hidden"> below</span>
        <span className="hidden lg:inline"> on the left</span>.
      </p>

      <ul className="mt-5 grid max-w-3xl gap-2 sm:grid-cols-2">
        {EXAMPLES.map((ex) => (
          <li key={ex.text}>
            <button
              type="button"
              onClick={() => onExample(ex)}
              aria-label={ex.text}
              className="flex min-h-[4.5rem] w-full items-center gap-3 rounded-lg border border-shallow-edge bg-white px-4 py-3 text-left shadow-raised transition-[transform,border-color] hover:-translate-y-0.5 hover:border-mark active:translate-y-0 active:scale-[0.99]"
            >
              <span
                aria-hidden
                className="relative h-14 w-[4.5rem] shrink-0 overflow-hidden rounded-md bg-shallow"
              >
                {thumbs[ex.text] ? (
                  <img
                    src={thumbs[ex.text] as string}
                    alt=""
                    loading="lazy"
                    referrerPolicy="no-referrer"
                    className="h-full w-full object-cover"
                  />
                ) : thumbs[ex.text] === undefined ? (
                  <span className="sweep absolute inset-0 overflow-hidden" />
                ) : null}
              </span>
              <span className="min-w-0 flex-1">
                <Chain rows={ex.rows} />
              </span>
            </button>
          </li>
        ))}
      </ul>

      <div className="mt-8 max-w-3xl rounded-xl border border-shallow-edge bg-white/70 p-4 sm:p-5">
        <h3 className="text-lg font-semibold">Reading the results</h3>
        <dl className="mt-3 space-y-3">
          {(['exact', 'near', 'unverified'] as const).map((s) => (
            <div key={s} className="grid gap-1 sm:grid-cols-[8rem_1fr] sm:items-center sm:gap-4">
              <dt>
                <StatusBadge status={s} className="!shadow-none ring-1 ring-shallow-edge" />
                <span className="sr-only">{STATUS_LABEL[s]}</span>
              </dt>
              <dd className="text-sm leading-relaxed text-ink-soft">{STATUS_MEANING[s]}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-sm leading-relaxed text-ink-soft">
          Exact matches always come first. Changing the ranking measure reorders the near matches, so you can see how the
          three measures disagree.
        </p>
      </div>
    </section>
  )
}
