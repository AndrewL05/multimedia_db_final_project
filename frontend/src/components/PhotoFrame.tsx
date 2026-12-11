import { ImageOff } from 'lucide-react'
import { useState } from 'react'

interface Props {
  url: string | null
  available: number
  alt: string
  className?: string
  fit?: 'cover' | 'contain'
}

/** A photo that fills its parent. Shows a placeholder when the image is missing or fails. */
export function PhotoFrame({ url, available, alt, className = '', fit = 'cover' }: Props) {
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading')
  const missing = !url || !available || state === 'failed'

  return (
    <div className={`relative overflow-hidden bg-shallow ${className}`}>
      {missing ? (
        <div className="absolute inset-0 grid place-items-center p-3 text-center text-sm text-ink-soft">
          <span className="flex flex-col items-center gap-1.5">
            <ImageOff size={22} strokeWidth={1.5} aria-hidden />
            Photo not available
          </span>
        </div>
      ) : (
        <>
          {state === 'loading' && <div className="sweep absolute inset-0 overflow-hidden bg-shallow" aria-hidden />}
          <img
            src={url}
            alt={alt}
            loading="lazy"
            decoding="async"
            referrerPolicy="no-referrer"
            onLoad={() => setState('ready')}
            onError={() => setState('failed')}
            className={`absolute inset-0 h-full w-full transition-opacity duration-300 ${
              fit === 'cover' ? 'object-cover' : 'object-contain'
            } ${state === 'ready' ? 'opacity-100' : 'opacity-0'}`}
          />
        </>
      )}
    </div>
  )
}
