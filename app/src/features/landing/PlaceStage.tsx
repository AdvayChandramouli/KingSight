import { placePhotographs, type PhotoPlate } from '@/features/landing/media/ledger'
import { shortPhotoCredit } from './photoCredit'

type Props = {
  photo: PhotoPlate
  onSelect: (id: string) => void
}

const plateButton =
  'inline-flex min-h-11 items-center justify-center rounded-sm border border-ink/15 bg-canvas px-3.5 text-sm font-medium text-ink transition-colors duration-150 ease-out-expo hover:bg-basswood aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-canvas'

export function PlaceStage({ photo, onSelect }: Props) {
  return (
    <div id="landing-stage" className="flex min-h-0 flex-col bg-fir lg:col-start-1 lg:row-start-1 lg:h-full">
      <div className="relative h-64 sm:h-80 lg:h-full lg:min-h-[22rem]">
        <img
          src={photo.src}
          alt={photo.alt}
          fetchPriority="high"
          decoding="async"
          style={{ objectPosition: photo.objectPosition }}
          className="ks-plate absolute inset-0 h-full w-full object-cover"
        />
      </div>
      <fieldset className="m-0 flex min-w-0 flex-wrap gap-2 border-0 bg-canvas px-4 py-3">
        <legend className="sr-only">Seattle photographs</legend>
        {placePhotographs.map((plate) => (
          <button
            key={plate.id}
            type="button"
            className={plateButton}
            aria-pressed={plate.id === photo.id}
            onClick={() => onSelect(plate.id)}
          >
            {plate.label}
          </button>
        ))}
      </fieldset>
      <p aria-hidden className="bg-canvas px-4 pb-2 text-[0.8125rem] leading-snug text-ink-muted lg:hidden">
        {shortPhotoCredit(photo)}
      </p>
    </div>
  )
}
