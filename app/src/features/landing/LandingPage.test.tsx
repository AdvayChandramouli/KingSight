import { fireEvent, screen, within } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MockKingSightClient } from '@/mocks/MockKingSightClient'
import { LandingPage } from '@/pages/LandingPage'
import { renderWithApp } from '@/test/render'

const originalMatchMedia = window.matchMedia

afterEach(() => {
  window.matchMedia = originalMatchMedia
})

describe('LandingPage', () => {
  it('has one h1, the explorer CTA, and the historical label above the fold', () => {
    renderWithApp(<LandingPage />)
    const h1s = screen.getAllByRole('heading', { level: 1 })
    expect(h1s).toHaveLength(1)
    expect(h1s[0]).toHaveTextContent('Two readings of one sale.')

    const hero = h1s[0]!.closest('section')!
    const explore = within(hero).getByRole('link', { name: /explore properties/i })
    const photo = within(hero).getByRole('img', { name: /Downtown Seattle at night/ })
    const license = within(hero).getByText(/Accessed 2026-12-04/)
    expect(photo.compareDocumentPosition(h1s[0]!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(h1s[0]!.compareDocumentPosition(explore) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(explore.compareDocumentPosition(license) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(within(hero).getByText('Josh Hild · Pexels License')).toBeInTheDocument()
    expect(within(hero).getByText('King County · May 2014–May 2015')).toBeInTheDocument()
    expect(explore).toHaveAttribute('href', '/explore')
    expect(within(hero).getByRole('link', { name: 'How it works' })).toHaveAttribute('href', '#how-it-works')
    expect(within(hero).getByText('Historical estimates · 2014–2015 sales')).toBeInTheDocument()
    expect(within(hero).getByText('The graph reading also uses homes connected to this one.')).toBeInTheDocument()
    expect(within(hero).getByRole('button', { name: 'Waterfront' })).toHaveAttribute('aria-pressed', 'true')
    expect(within(hero).queryByRole('button', { name: 'Show connections' })).not.toBeInTheDocument()
    expect(document.getElementById('how-it-works')).not.toBeNull()
  })

  it('shows the preview estimate for KC-1042 and links to it', async () => {
    renderWithApp(<LandingPage />)
    expect(screen.getByRole('link', { name: /open this property/i })).toHaveAttribute(
      'href',
      '/explore?property=KC-1042',
    )
    expect(await screen.findByRole('heading', { name: 'Property KC-1042', level: 2 }, { timeout: 3000 })).toBeInTheDocument()
    expect(await screen.findByText('ZIP 98115')).toBeInTheDocument()
    expect(screen.getByText('Estimated historical value')).toBeInTheDocument()
    expect(screen.getByText('Recorded sale')).toBeInTheDocument()
    expect(await screen.findAllByText(/^\$[\d,]+$/, {}, { timeout: 3000 })).not.toHaveLength(0)
    expect(screen.getByText('Illustrative preview · demo data')).toBeInTheDocument()
    expect(screen.getByRole('img', { name: /Downtown Seattle at night/i })).toBeInTheDocument()
    expect(document.querySelector('.maplibregl-map, .maplibregl-canvas')).toBeNull()
    expect(screen.queryByText('OpenStreetMap')).not.toBeInTheDocument()
  })

  it('does not fetch neighbors for the preview map', async () => {
    const spy = vi.spyOn(MockKingSightClient.prototype, 'getNeighbors')
    renderWithApp(<LandingPage />)
    expect(await screen.findByRole('heading', { name: 'Property KC-1042', level: 2 }, { timeout: 3000 })).toBeInTheDocument()
    expect(await screen.findByText(/Valued in the 2015 market/, {}, { timeout: 3000 })).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
    spy.mockRestore()
  })

  it('switches photographs without a neighbor request', async () => {
    const spy = vi.spyOn(MockKingSightClient.prototype, 'getNeighbors')
    renderWithApp(<LandingPage />)
    expect(await screen.findByRole('heading', { name: 'Property KC-1042', level: 2 }, { timeout: 3000 })).toBeInTheDocument()

    const hero = screen.getByRole('heading', { level: 1 }).closest('section')!
    const rain = within(hero).getByRole('button', { name: 'Rain' })
    fireEvent.click(rain)
    expect(rain).toHaveAttribute('aria-pressed', 'true')
    expect(within(hero).getByRole('img', { name: /wet downtown Seattle street/i })).toBeInTheDocument()
    expect(within(hero).getByText(/A rainy evening in downtown Seattle/)).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
    spy.mockRestore()
  })

  it('labels contribution direction with text and signs', async () => {
    renderWithApp(<LandingPage />)
    const panel = (await screen.findAllByText(/^(raised|lowered)$/, {}, { timeout: 3000 }))[0]!
    const row = panel.closest('li')!
    expect(within(row).getByText(/^[+−]/)).toBeInTheDocument()
  })

  it('draws the home diagram inside the how-it-works column', () => {
    renderWithApp(<LandingPage />)
    const section = document.getElementById('how-it-works')!
    const figure = section.querySelector('figure')!
    const diagram = figure.querySelector('svg')
    const caption = figure.querySelector('figcaption')
    expect(diagram).not.toBeNull()
    expect(diagram).toHaveAttribute('viewBox', '0 0 520 440')
    expect(caption).toHaveTextContent('A pin for one sale on a planning model. Not a map, and not a street address.')
    expect(figure.contains(caption)).toBe(true)
    expect(figure.querySelector('[class*="min-h-full"]')).toBeNull()
  })

  it('credits the dataset and states the appraisal disclaimer', () => {
    renderWithApp(<LandingPage />)
    const footer = screen.getByRole('contentinfo')
    expect(within(footer).getByRole('link', { name: /kaggle/i })).toHaveAttribute(
      'href',
      'https://www.kaggle.com/datasets/harlfoxem/housesalesprediction',
    )
    expect(within(footer).getByText('Estimates are not professional appraisals.')).toBeInTheDocument()
    const west = screen.getByRole('img', { name: /wet downtown Seattle street/ })
    const figure = west.closest('figure')
    const caption = figure?.querySelector('figcaption')
    expect(figure?.className).toContain('grid')
    expect(caption).not.toBeNull()
    expect(footer.contains(caption!)).toBe(false)
    expect(caption!.compareDocumentPosition(footer) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('does not describe a loaded sale when the preview fails', async () => {
    const spy = vi.spyOn(MockKingSightClient.prototype, 'getProperty').mockRejectedValue(new Error('offline'))
    renderWithApp(<LandingPage />)
    const hero = screen.getByRole('heading', { level: 1 }).closest('section')!
    expect(await within(hero).findByText(/The preview couldn’t be loaded/)).toBeInTheDocument()
    expect(within(hero).queryByText(/homes connected to this one/)).not.toBeInTheDocument()
    expect(within(hero).queryByText('Illustrative preview · demo data')).not.toBeInTheDocument()
    expect(within(hero).queryByRole('heading', { name: /^Property/ })).not.toBeInTheDocument()
    expect(within(hero).getByRole('link', { name: /explore properties/i })).toBeInTheDocument()

    const contributions = document.getElementById('contributions-title')!.closest('section')!
    expect(within(contributions).queryByRole('heading', { name: /^Property/ })).not.toBeInTheDocument()
    expect(within(contributions).getByText(/there isn’t an estimate to explain/)).toBeInTheDocument()
    expect(within(contributions).getByRole('link', { name: /explore properties/i })).toBeInTheDocument()
    spy.mockRestore()
  })
})
