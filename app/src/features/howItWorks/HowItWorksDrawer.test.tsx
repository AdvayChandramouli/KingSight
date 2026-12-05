import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { MockKingSightClient } from '@/mocks/MockKingSightClient'
import { MOCK_METADATA } from '@/mocks/metadata'
import { renderWithApp } from '@/test/render'
import { HowItWorksDrawer } from './HowItWorksDrawer'

function Harness() {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>
        How it works
      </button>
      <HowItWorksDrawer open={open} onOpenChange={setOpen} />
    </>
  )
}

describe('HowItWorksDrawer', () => {
  it('explains the period, graph rule, and demo mode, then closes with Escape', async () => {
    const user = userEvent.setup()
    const { client } = renderWithApp(<Harness />)
    const trigger = screen.getByRole('button', { name: 'How it works' })
    await user.click(trigger)

    const dialog = await screen.findByRole('dialog', { name: 'How KingSight works' })
    expect(dialog).toHaveTextContent('May 2014 to May 2015')
    expect(dialog).toHaveTextContent('You’re viewing demo data')
    expect(dialog).toHaveTextContent('A model estimate is not a professional appraisal.')

    const metadata = await client.getMetadata()
    expect(await screen.findByText(metadata.graph.rule_label)).toBeInTheDocument()
    expect(screen.queryByText('How the models were evaluated')).not.toBeInTheDocument()

    await user.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    await waitFor(() => expect(trigger).toHaveFocus())
  })

  it('shows the comparison statement in the evaluation section when comparison data is present', async () => {
    const user = userEvent.setup()
    const metadataWithComparison = {
      ...MOCK_METADATA,
      metrics: [
        {
          model_id: 'xgboost',
          name: 'mae_usd',
          value: 65310,
          unit: 'USD',
          split: 'held-out',
          target_scale: 'usd',
          provenance: 'evaluation',
        },
      ],
      comparison: {
        held_out_count: 2162,
        leader_model_id: 'xgboost' as const,
        statement:
          "On 2,162 held-out sales from May 2014–May 2015, the property-feature model's typical error is $65,310, lower than the neighborhood-graph model's $104,723.",
      },
    }
    const spy = vi
      .spyOn(MockKingSightClient.prototype, 'getMetadata')
      .mockResolvedValue(metadataWithComparison)

    const { unmount } = renderWithApp(<Harness />)
    await user.click(screen.getByRole('button', { name: 'How it works' }))

    const dialog = await screen.findByRole('dialog', { name: 'How KingSight works' })
    expect(dialog).toHaveTextContent(
      "On 2,162 held-out sales from May 2014–May 2015, the property-feature model's typical error is $65,310, lower than the neighborhood-graph model's $104,723.",
    )

    unmount()
    spy.mockRestore()
  })

  it('does not show a comparison statement when comparison data is null', async () => {
    const user = userEvent.setup()
    const metadataWithMetricsOnly = {
      ...MOCK_METADATA,
      metrics: [
        {
          model_id: 'xgboost',
          name: 'mae_usd',
          value: 65310,
          unit: 'USD',
          split: 'held-out',
          target_scale: 'usd',
          provenance: 'evaluation',
        },
      ],
      comparison: null,
    }
    const spy = vi
      .spyOn(MockKingSightClient.prototype, 'getMetadata')
      .mockResolvedValue(metadataWithMetricsOnly)

    const { unmount } = renderWithApp(<Harness />)
    await user.click(screen.getByRole('button', { name: 'How it works' }))

    const dialog = await screen.findByRole('dialog', { name: 'How KingSight works' })
    expect(dialog).toHaveTextContent('How the models were evaluated')
    expect(screen.queryByText(/held-out sales/)).not.toBeInTheDocument()

    unmount()
    spy.mockRestore()
  })
})
