[out:json][timeout:60];
(
  way["highway"~"^(primary|secondary|tertiary|unclassified|residential|track|trunk)$"](-38.22,-62.02,-37.98,-61.68);
  way["railway"="rail"](-38.22,-62.02,-37.98,-61.68);
  way["waterway"](-38.22,-62.02,-37.98,-61.68);
  way["bridge"](-38.22,-62.02,-37.98,-61.68);
  node["railway"="level_crossing"](-38.22,-62.02,-37.98,-61.68);
  way["landuse"](-38.22,-62.02,-37.98,-61.68);
  way["natural"](-38.22,-62.02,-37.98,-61.68);
  node["place"](-38.22,-62.02,-37.98,-61.68);
  way["building"](-38.22,-62.02,-37.98,-61.68);
);
out geom;
