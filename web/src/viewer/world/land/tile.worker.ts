import { countryside } from '../../../sim/scenery';
import { landmarks } from '../buildings';
import { Tile, surface } from '../tile';

function pack(tile: Tile) {
  const geometry = tile.geometry();
  const { center, radius } = geometry.boundingSphere!;
  return {
    groups: geometry.groups,
    fronts: tile.fronts,
    rear: tile.rear,
    parts: tile.parts,
    skip: tile.skip,
    horizon: tile.horizon,
    count: geometry.drawRange.count,
    centre: center.toArray(),
    radius,
    indices: geometry.index!.array,
    attributes: Object.entries(geometry.attributes).map(([name, attribute]) =>
      ({ name, size: attribute.itemSize, values: attribute.array })),
  };
}

export type Parcel = ReturnType<typeof pack>;

self.onmessage = ({ data: { begin, phone } }) => {
  const tile = new Tile(begin, phone);
  const grass = new Tile(begin, phone);
  surface(tile);
  countryside(tile, grass);
  landmarks(tile);
  const parcels = [pack(tile), pack(grass)];
  const transfer = parcels.flatMap(parcel => [parcel.indices.buffer, ...parcel.attributes.map(a => a.values.buffer)]);
  self.postMessage({ begin, parcels }, { transfer });
};
