import { Suspense } from 'react';
import { Outlet, useParams } from 'react-router';
import { cars } from 'virtual:cars';
import { CarContext } from '../cars/car';
import { BookSheet } from '../features/books/BookSheet';
import { Loading } from './Loading';
import { Lost } from './Lost';

/** Everything under the address of a car. */
export function AboutCar() {
  const { car: id } = useParams();
  const car = cars.find((one) => one.id === id);
  if (!car) return <Lost />;
  return (
    <CarContext value={car}>
      <Suspense fallback={<Loading />}>
        <BookSheet>
          <Outlet />
        </BookSheet>
      </Suspense>
    </CarContext>
  );
}
