import { fileOf, useCar } from '../../cars/car';

/** A picture out of the car's files, or nothing where the owner's pictures are missing. */
export function Picture({ file, alt = '', lazy = false }: { file: string; alt?: string; lazy?: boolean }) {
  const car = useCar();
  if (!car.has.photos) return null;
  return <img src={fileOf(car, file)} alt={alt} loading={lazy ? 'lazy' : undefined} />;
}
