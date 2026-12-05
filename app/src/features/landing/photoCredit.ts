import type { PhotoPlate } from '@/features/landing/media/ledger'

/** Author and license code. The long attribution stays with the caption. */
export function shortPhotoCredit(photo: PhotoPlate): string {
  const author = photo.credit.split('.')[0]?.trim() || photo.credit
  return photo.license ? `${author} · ${photo.license}` : author
}
