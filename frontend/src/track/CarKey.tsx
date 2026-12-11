import { memo } from 'react'

import type { Car } from '../race/load'

interface CarKeyProps {
  readonly cars: readonly Car[]
}

/**
 * Every car in the race, by number: its dot (number on the team colour) and the driver's code,
 * so the map makes sense without hovering. Screen readers hear the full name and team too.
 * Memoised: the race view redraws every frame, but the key only changes with the race.
 */
export const CarKey = memo(function CarKey({ cars }: CarKeyProps) {
  // not toSorted: Firefox 114, which the build supports, doesn't have it
  const byNumber = [...cars].sort((a, b) => a.number - b.number)
  return (
    // role: Safari stops calling a list a list when its bullets are styled away
    <ul className="car-key" aria-label="Cars" role="list">
      {byNumber.map((car) => (
        <li key={car.number}>
          {/* hidden from screen readers, which get the one sentence below instead */}
          <span aria-hidden="true" title={`${car.name}, ${car.team}`}>
            <span className="swatch" style={{ backgroundColor: car.colour, color: car.ink }}>
              {car.number}
            </span>{' '}
            {car.acronym}
          </span>
          <span className="visually-hidden">
            {`${String(car.number)} ${car.acronym}: `}
            {`${car.name}, ${car.team}`}
          </span>
        </li>
      ))}
    </ul>
  )
})
