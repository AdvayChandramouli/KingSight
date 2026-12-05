import { useState } from 'react'
import { heroPhotograph, placePhotographs } from '@/features/landing/media/ledger'
import { PhotoCaption } from './PhotoCaption'
import { PlaceStage } from './PlaceStage'
import { SaleColumn } from './SaleColumn'

export function Hero() {
  const [plateId, setPlateId] = useState(heroPhotograph.id)
  const photo = placePhotographs.find((plate) => plate.id === plateId) ?? heroPhotograph

  return (
    <section aria-labelledby="hero-title" className="lg:min-h-[calc(100dvh-5rem)]">
      <figure className="grid lg:min-h-[calc(100dvh-5rem)] lg:grid-cols-[minmax(0,1fr)_clamp(36rem,38vw,42rem)] lg:grid-rows-[minmax(22rem,1fr)_auto]">
        <PlaceStage photo={photo} onSelect={setPlateId} />
        <SaleColumn />
        <figcaption className="lg:col-start-1 lg:row-start-2">
          <PhotoCaption photo={photo} />
        </figcaption>
      </figure>
    </section>
  )
}
