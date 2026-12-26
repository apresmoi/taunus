// The words of an Argentine workshop, so that a question in either language finds what stands in the other.

import { plain } from '../reader/words';

/** English, and what it is called in Spanish. The first of these is the book's own word. */
const WORDS: [english: string, ...spanish: string[]][] = [
  // The engine
  ['engine', 'motor'],
  ['cylinder head', 'tapa de cilindros', 'culata', 'tapa'],
  ['cylinder head gasket', 'junta de la tapa de cilindros', 'junta de tapa', 'junta tapa de cilindros'],
  ['gasket', 'junta'],
  ['oil seal', 'reten', 'reten de aceite'],
  ['camshaft', 'arbol de levas'],
  ['auxiliary shaft', 'arbol auxiliar', 'eje auxiliar'],
  ['crankshaft', 'cigueñal'],
  ['connecting rod', 'biela'],
  ['piston ring', 'aro', 'aro de piston', 'segmento'],
  ['gudgeon pin', 'perno de piston'],
  ['bearing', 'cojinete', 'rodamiento', 'ruleman'],
  ['main bearing', 'cojinete de bancada', 'bancada'],
  ['flywheel', 'volante motor'],
  ['ring gear', 'corona'],
  ['oil sump', 'carter'],
  ['oil pump', 'bomba de aceite'],
  ['oil filter', 'filtro de aceite'],
  ['oil pressure', 'presion de aceite'],
  ['timing belt', 'correa de la distribucion', 'correa de distribucion', 'correa dentada'],
  ['valve timing', 'puesta a punto de la distribucion', 'reglaje', 'reglaje de valvulas'],
  ['valve clearance', 'luz de valvulas', 'luz de las valvulas', 'juego de valvulas'],
  ['valve', 'valvula'],
  ['intake valve', 'valvula de admision'],
  ['exhaust valve', 'valvula de escape'],
  ['valve seat', 'asiento de valvula'],
  ['valve guide', 'guia de valvula'],
  ['valve cover', 'tapa de balancines', 'tapa de valvulas'],
  ['rocker arm', 'balancin'],
  ['hydraulic lash adjuster', 'compensador hidraulico', 'botador', 'botador hidraulico'],
  ['compression', 'compresion'],
  ['inlet manifold', 'multiple de admision'],
  ['exhaust manifold', 'multiple de escape'],
  ['exhaust', 'escape'],
  ['engine mount', 'soporte del motor', 'soporte de motor', 'taco de motor'],
  ['core plug', 'tapon'],
  ['cylinder block', 'block de cilindros', 'block'],
  ['water pump', 'bomba de agua'],
  ['thermostat', 'termostato'],
  ['radiator', 'radiador'],
  ['coolant', 'agua', 'refrigerante'],
  ['temperature sender', 'bulbo de temperatura'],
  // Petrol and air
  ['fuel pump', 'bomba de nafta', 'bomba de combustible'],
  ['fuel', 'nafta', 'combustible'],
  ['carburettor', 'carburador'],
  ['choke', 'cebador'],
  ['idle', 'marcha lenta', 'marcha minima', 'ralenti', 'regulando'],
  ['idle speed', 'velocidad de marcha lenta', 'minimo del motor'],
  ['mixture', 'mezcla'],
  ['float', 'flotante', 'flotador'],
  ['accelerator pump', 'bomba de pique', 'bomba de aceleracion'],
  ['throttle', 'mariposa'],
  ['air filter', 'filtro de aire'],
  // Ignition and electrics
  ['spark plug', 'bujia'],
  ['ignition', 'encendido', 'ignicion'],
  ['ignition timing', 'puesta en fase del encendido', 'puesta a punto', 'puesta a punto del encendido'],
  ['ignition coil', 'bobina de ignicion', 'bobina de encendido', 'bobina'],
  ['contact point', 'platino'],
  ['distributor', 'distribuidor'],
  ['distributor cap', 'tapa del distribuidor', 'tapa de distribuidor'],
  ['advance', 'avance'],
  ['firing order', 'orden de encendido'],
  ['alternator', 'alternador'],
  ['diode', 'diodo'],
  ['brush', 'escobilla', 'carbon'],
  ['battery', 'bateria'],
  ['starter', 'motor de arranque', 'arranque', 'burro de arranque'],
  ['wiring', 'cableado', 'cable'],
  ['lights', 'luces'],
  // Gearbox and axle
  ['gearbox', 'caja de cambios', 'caja de velocidades', 'caja'],
  ['gearbox oil', 'aceite de caja', 'aceite de la caja', 'lubricante de caja'],
  ['clutch', 'embrague'],
  ['gear lever', 'palanca de cambios', 'palanca selectora'],
  ['synchronizer', 'sincronizador'],
  ['propshaft', 'arbol de transmision', 'eje de transmision', 'cardan'],
  ['universal joint', 'cruceta', 'junta universal'],
  ['centre support', 'soporte central'],
  ['differential', 'diferencial'],
  ['rear axle', 'eje trasero', 'puente trasero'],
  ['axle shaft', 'semieje', 'palier'],
  ['pinion', 'piñon'],
  // Steering, wheels and brakes
  ['steering', 'direccion'],
  ['steering wheel', 'volante de direccion', 'volante de la direccion', 'volante'],
  ['steering column', 'columna de direccion'],
  ['steering rack', 'cremallera'],
  ['track rod', 'barra de mando', 'barra de direccion', 'barra de acoplamiento'],
  ['track rod end', 'extremo de direccion'],
  ['ball joint', 'rotula'],
  ['toe', 'convergencia'],
  ['camber', 'comba'],
  ['wheel alignment', 'alineacion', 'alineacion de direccion'],
  ['brake', 'freno'],
  ['brake pad', 'pastilla de freno', 'pastilla'],
  ['brake disc', 'disco de freno', 'disco'],
  ['caliper', 'mordaza', 'calibre'],
  ['brake drum', 'campana', 'campana de freno', 'tambor'],
  ['brake lining', 'cinta de freno', 'cinta'],
  ['brake shoe', 'zapata'],
  ['handbrake', 'freno de mano', 'freno de estacionamiento'],
  ['master cylinder', 'cilindro maestro', 'bomba de freno'],
  ['servo', 'servofreno', 'servo freno'],
  ['brake fluid', 'liquido de freno', 'liquido de frenos'],
  ['wheel cylinder', 'cilindro de rueda'],
  ['hose', 'manguera', 'flexible'],
  ['pipe', 'tuberia', 'caño', 'cañeria'],
  ['wheel', 'rueda'],
  ['wheel nut', 'tuerca de rueda', 'tuerca de la rueda', 'tuerca de las ruedas'],
  // Small parts
  ['nut', 'tuerca'],
  ['bolt', 'bulon', 'tornillo', 'perno'],
  ['spring', 'resorte'],
  ['washer', 'arandela'],
  ['shim', 'suplemento', 'espaciador'],
  // What is measured
  ['torque', 'torque', 'par de apriete', 'apriete', 'par'],
  ['clearance', 'juego', 'luz', 'huelgo'],
  ['end play', 'juego longitudinal'],
  ['thickness', 'espesor'],
  ['diameter', 'diametro'],
  ['pressure', 'presion'],
  ['vacuum', 'vacio', 'depresion'],
  ['capacity', 'capacidad', 'cantidad'],
  ['temperature', 'temperatura'],
  ['oil', 'aceite', 'lubricante'],
  ['wear', 'desgaste'],
  ['minimum', 'minimo'],
  ['maximum', 'maximo'],
  ['runout', 'alabeo', 'descentrado'],
  ['front', 'delantero', 'delantera'],
  ['rear', 'trasero', 'trasera'],
  // What is done or noticed
  ['remove', 'desmontaje', 'desmontar', 'sacar'],
  ['install', 'montaje', 'instalacion', 'montar', 'colocar'],
  ['adjust', 'ajuste', 'regulacion', 'regular', 'ajustar'],
  ['check', 'verificacion', 'verificar', 'comprobacion', 'comprobar', 'prueba'],
  ['noise', 'ruido'],
  ['smoke', 'humo'],
  ['leak', 'perdida', 'fuga'],
];

/** Little words, which phrases may be typed without. */
const LITTLE = new Set(['de', 'del', 'la', 'el', 'las', 'los', 'en', 'para', 'the', 'of']);

const toEnglish = phrases(WORDS.flatMap(([english, ...spanish]) => spanish.map((phrase): [string, string] => [phrase, english])));
const toSpanish = phrases(WORDS.map(([english, spanish]): [string, string] => [english, spanish]));

/** The words in English, or null if there is nothing Spanish among them. */
export function inEnglish(words: string[]): string[] | null {
  return translate(words, toEnglish);
}

export function inSpanish(words: string[]): string[] | null {
  return translate(words, toSpanish);
}

/** Phrases as words without the little ones, the longest first. */
function phrases(pairs: [from: string, to: string][]): { from: string[]; to: string[] }[] {
  return pairs
    .map(([from, to]) => ({ from: plain(from).split(' ').filter((word) => !LITTLE.has(word)), to: plain(to).split(' ').filter((word) => !LITTLE.has(word)) }))
    .sort((a, b) => b.from.length - a.from.length);
}

function translate(typed: string[], dictionary: { from: string[]; to: string[] }[]): string[] | null {
  const words = typed.filter((word) => !LITTLE.has(word));
  const result: string[] = [];
  let known = false;
  for (let at = 0; at < words.length; ) {
    const phrase = dictionary.find(({ from }) => from.every((word, index) => isSame(words[at + index], word)));
    result.push(...(phrase ? phrase.to : [words[at]]));
    known ||= Boolean(phrase);
    at += phrase ? phrase.from.length : 1;
  }
  return known ? result : null;
}

/** Also in the plural: "bujias" is "bujia", "retenes" is "reten". */
function isSame(typed: string | undefined, word: string): boolean {
  return typed === word || typed === `${word}s` || typed === `${word}es`;
}
