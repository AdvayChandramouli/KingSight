import type { PhotoPlate } from '@/features/landing/media/ledger'
import { shortPhotoCredit } from './photoCredit'

function licenseDetail(photo: PhotoPlate): string {
  const dot = photo.credit.indexOf('.')
  if (dot === -1) return ''
  return photo.credit.slice(dot + 1).trim()
}

export function PhotoCaption({ photo }: { photo: PhotoPlate }) {
  const detail = licenseDetail(photo)
  return (
    <div className="bg-canvas px-4 py-3 sm:px-5">
      <p className="text-[0.8125rem] leading-relaxed text-ink">{photo.caption}</p>
      {detail && <p className="mt-1 text-[0.8125rem] leading-relaxed text-ink-muted">{detail}</p>}
      <p className="mt-1 text-[0.8125rem] leading-relaxed text-ink-muted">
        {photo.geography}. {shortPhotoCredit(photo)}
        {' · '}
        <a href={photo.sourceUrl} target="_blank" rel="noreferrer" className="font-medium text-ink underline">
          Source
          <span className="sr-only"> (opens in a new tab)</span>
        </a>
      </p>
    </div>
  )
}
