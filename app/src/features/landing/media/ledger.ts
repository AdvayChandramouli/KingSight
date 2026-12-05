/**
 * Seattle plates for the landing. Color grade stays in CSS.
 * These files are compressed downloads, not a baked grade.
 * Access date for every source below: 2026-12-04.
 */

export type PhotoPlate = {
  id: string
  label: string
  src: string
  alt: string
  caption: string
  credit: string
  license: string
  sourceUrl: string
  geography: string
  /** Crop a portrait frame into the landscape stage. */
  objectPosition: string
}

/** Night waterfront, rainy street, and fog. The first plate is the hero. */
export const placePhotographs: PhotoPlate[] = [
  {
    id: 'elliott-bay-night',
    label: 'Waterfront',
    src: '/photography/elliott-bay-night.jpg',
    alt: 'Downtown Seattle at night across dark water, with lit towers under a low cloud ceiling.',
    caption:
      'Downtown Seattle from the water at night. Geographic context for King County sales recorded May 2014–May 2015, not a current listing photo.',
    credit: 'Josh Hild. “Moody Seattle skyline at night from the waterfront,” Pexels. Accessed 2026-12-04.',
    license: 'Pexels License',
    sourceUrl: 'https://www.pexels.com/photo/moody-seattle-skyline-at-night-from-waterfront-30792465/',
    geography: 'Elliott Bay, Seattle, King County, Washington',
    objectPosition: 'center 22%',
  },
  {
    id: 'downtown-rain',
    label: 'Rain',
    src: '/photography/downtown-rain.jpg',
    alt: 'A wet downtown Seattle street at dusk, with a bus, taillights, and towers disappearing into fog.',
    caption:
      'A rainy evening in downtown Seattle. Street context for King County sales recorded May 2014–May 2015, not a current listing photo.',
    credit: 'Josh Hild. “Moody rainy evening in downtown Seattle,” Pexels. Accessed 2026-12-04.',
    license: 'Pexels License',
    sourceUrl: 'https://www.pexels.com/photo/moody-rainy-evening-in-downtown-seattle-30899221/',
    geography: 'Downtown Seattle, King County, Washington',
    objectPosition: 'center 42%',
  },
  {
    id: 'downtown-fog',
    label: 'Fog',
    src: '/photography/downtown-fog.jpg',
    alt: 'Glass towers in downtown Seattle rising into blue fog, seen from the street.',
    caption:
      'Downtown towers in fog. Geographic context for King County sales recorded May 2014–May 2015, not a current listing photo.',
    credit: 'Josh Hild. “Moody skyscrapers in fog, Seattle,” Pexels. Accessed 2026-12-04.',
    license: 'Pexels License',
    sourceUrl: 'https://www.pexels.com/photo/moody-skyscrapers-in-foggy-seattle-skyline-30899220/',
    geography: 'Downtown Seattle, King County, Washington',
    objectPosition: 'center 30%',
  },
]

export const heroPhotograph = placePhotographs[0]!

/** Street fabric for the lower band. Not a second skyline. */
export const fabricPhotograph = placePhotographs[1]!
