// The addresses of the website. Each is about one car, such as /1983-gt-coupe/plans/engine/cylinder-head.

import { Suspense } from 'react';
import { createBrowserRouter } from 'react-router';
import { loadFamily } from '../data/family';
import { AboutCar } from './AboutCar';
import { Cars } from './Cars';
import { Failed } from './Failed';
import { Loading } from './Loading';
import { Lost } from './Lost';

const car = () => import('../pages/car');

export const router = createBrowserRouter(
  [
    {
      path: '/',
      element: (
        <Suspense>
          <Cars />
        </Suspense>
      ),
    },
    {
      path: '/:car',
      element: <AboutCar />,
      // The bar along the top needs it on every page.
      loader: async () => {
        await loadFamily();
        return null;
      },
      shouldRevalidate: () => false,
      hydrateFallbackElement: <Loading />,
      errorElement: <Failed />,
      children: [
        {
          lazy: async () => ({ Component: (await car()).CarPage }),
          children: [
            { index: true, lazy: async () => ({ Component: (await car()).WholeCar }) },
            { path: 'plans/:plan?/:unit?', lazy: async () => ({ Component: (await car()).FloorPlans }) },
            { path: 'diagnose/seen/:finding', lazy: async () => ({ Component: (await car()).Diagnose }) },
            { path: 'diagnose/:problem?', lazy: async () => ({ Component: (await car()).Diagnose }) },
            { path: 'run/:view?', lazy: async () => ({ Component: (await car()).Run }) },
            { path: 'models', lazy: async () => ({ Component: (await import('../pages/car/showroom/Showroom')).Showroom }) },
            { path: 'versus', lazy: async () => ({ Component: (await import('../pages/car/versus/Versus')).Versus }) },
            { path: 'yours', lazy: async () => ({ Component: (await car()).Yours }) },
            { path: 'compare/:thing?', lazy: async () => ({ Component: (await car()).Compare }) },
            { path: 'microphones/:place?', lazy: async () => ({ Component: (await car()).Microphones }) },
          ],
        },
        { path: 'engine/*', lazy: async () => ({ Component: (await import('../pages/engine')).EnginePage }) },
        { path: 'inside', lazy: async () => ({ Component: (await import('../pages/inside')).InsidePage }) },
        { path: 'books/:book?/:page?/:figure?', lazy: async () => ({ Component: (await import('../pages/books')).BooksPage }) },
        { path: 'data/:answer?', lazy: async () => ({ Component: (await import('../pages/data')).DataPage }) },
        { path: 'mine', lazy: async () => ({ Component: (await import('../pages/mine')).MinePage }) },
        { path: 'tune/:section?', lazy: async () => ({ Component: (await import('../pages/tune')).TunePage }) },
      ],
    },
    { path: '*', element: <Lost /> },
  ],
  { basename: import.meta.env.BASE_URL },
);
