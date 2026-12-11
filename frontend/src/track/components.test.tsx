import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { Car, Track } from '../race/load'
import { CarDot } from './CarDot'
import { CarKey } from './CarKey'
import { Projection } from './projection'
import { TrackMap } from './TrackMap'

const track: Track = {
  rotation: 0,
  bounds: [0, 0, 100, 50],
  circuit: [
    [0, 0],
    [100, 0],
    [100, 50],
  ],
  pitLane: [
    [0, 10],
    [100, 10],
  ],
}

const car: Car = {
  number: 16,
  acronym: 'LEC',
  name: 'Charles LECLERC',
  team: 'Ferrari',
  colour: '#E80020',
  ink: 'white',
  t: new Float64Array([0]),
  x: new Float64Array([0]),
  y: new Float64Array([0]),
}

describe('TrackMap', () => {
  const projection = new Projection(track.rotation, track.bounds)

  it('draws the circuit as a closed path and the pit lane as an open one', () => {
    const { container } = render(<TrackMap track={track} projection={projection} />)
    const circuit = container.querySelector('path.circuit')
    const pitLane = container.querySelector('path.pit-lane')
    expect(circuit?.getAttribute('d')).toMatch(/^M0\.0 0\.0 .* Z$/)
    expect(pitLane?.getAttribute('d')).not.toMatch(/Z$/)
  })

  it('leaves out the pit lane when the race has none', () => {
    const { container } = render(
      <TrackMap track={{ ...track, pitLane: null }} projection={projection} />,
    )
    expect(container.querySelectorAll('path')).toHaveLength(1)
  })

  it('fits the viewBox to the track', () => {
    render(<TrackMap track={track} projection={projection} />)
    expect(screen.getByRole('img', { name: 'Track map' })).toHaveAttribute(
      'viewBox',
      projection.viewBox(400),
    )
  })

  it('draws its children on top of the track', () => {
    const { container } = render(
      <TrackMap track={track} projection={projection}>
        <CarDot car={car} x={0} y={0} />
      </TrackMap>,
    )
    const svg = container.querySelector('svg')
    expect(svg?.lastElementChild).toHaveClass('car')
  })
})

describe('CarDot', () => {
  function renderDot() {
    return render(
      <svg>
        <CarDot car={car} x={12.34} y={-5} />
      </svg>,
    )
  }

  it('shows the number in the ink colour on the team colour', () => {
    const { container } = renderDot()
    expect(container.querySelector('circle')).toHaveAttribute('fill', '#E80020')
    expect(screen.getByText('16')).toHaveAttribute('fill', 'white')
  })

  it('sits at the position it is given', () => {
    const { container } = renderDot()
    expect(container.querySelector('g.car')).toHaveAttribute('transform', 'translate(12.3 -5.0)')
  })

  it('names the driver on hover', () => {
    const { container } = renderDot()
    expect(container.querySelector('title')).toHaveTextContent('LEC: Charles LECLERC, Ferrari')
  })
})

describe('CarKey', () => {
  const ver: Car = {
    ...car,
    number: 1,
    acronym: 'VER',
    name: 'MAX VERSTAPPEN',
    team: 'Red Bull Racing',
    colour: '#3671C6',
    ink: 'white',
  }
  const nor: Car = {
    ...car,
    number: 4,
    acronym: 'NOR',
    name: 'Lando NORRIS',
    team: 'McLaren',
    colour: '#FF8000',
    ink: 'black',
  }

  it('lists every car by number, whatever order the race file has them in', () => {
    render(<CarKey cars={[car, nor, ver]} />)
    const numbers = screen
      .getAllByRole('listitem')
      .map((row) => row.querySelector('.swatch')?.textContent)
    expect(numbers).toEqual(['1', '4', '16'])
  })

  it("leaves the race file's order alone", () => {
    const cars = [car, nor, ver]
    render(<CarKey cars={cars} />)
    expect(cars).toEqual([car, nor, ver])
  })

  it("shows each driver's code after their number", () => {
    render(<CarKey cars={[nor]} />)
    expect(screen.getByRole('listitem')).toHaveTextContent(/^4 NOR/)
  })

  it('draws the number in the ink colour on the team colour, like the dot on the map', () => {
    render(<CarKey cars={[nor]} />)
    const swatch = screen.getByText('4')
    expect(swatch).toHaveStyle('background-color: #FF8000')
    // toHaveStyle doesn't turn the name 'black' into rgb(), so check the style itself
    expect(swatch.style.color).toBe('black')
  })

  it('names the list, and shows the full name and team on hover', () => {
    render(<CarKey cars={[nor]} />)
    const list = screen.getByRole('list', { name: 'Cars' })
    // spelled out for Safari, so the implicit role isn't enough
    expect(list).toHaveAttribute('role', 'list')
    const row = within(list).getByRole('listitem')
    expect(row.querySelector('[title]')).toHaveAttribute('title', 'Lando NORRIS, McLaren')
  })

  it('gives screen readers one sentence per car, not the visible text and the tooltip too', () => {
    render(<CarKey cars={[nor]} />)
    expect(screen.getByText('4 NOR: Lando NORRIS, McLaren')).toHaveClass('visually-hidden')
    expect(screen.getByRole('listitem').querySelector('[title]')).toHaveAttribute(
      'aria-hidden',
      'true',
    )
  })
})
