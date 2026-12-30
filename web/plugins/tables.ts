// The survey of the road (src/sim/land/*.json) is needed by the page, by the thread that runs the car and by the one that
// builds the land. In the website it is a file of its own, so that a browser fetches it once and not within all three.

import type { Plugin } from 'vite';

const TABLE = /\/src\/sim\/land\/\w+\.json$/;
const MARK = '\0table:';

/** `where` they are needed: a thread may wait for one, but a page has to go on meanwhile. */
export function tables(where: 'page' | 'thread'): Plugin {
  return {
    name: 'taunus:tables',
    apply: 'build',
    enforce: 'pre',
    async resolveId(source, importer) {
      if (!source.endsWith('.json')) return;
      const file = await this.resolve(source, importer, { skipSelf: true });
      // Under a name that doesn't end like that of the file, or Vite would read it as one
      return file && TABLE.test(file.id) ? MARK + file.id.slice(0, -'.json'.length) : undefined;
    },
    load(id) {
      if (!id.startsWith(MARK)) return;
      const address = `import address from ${JSON.stringify(`${id.slice(MARK.length)}.json?url`)};`;
      if (where === 'page') return `${address} export default await fetch(address).then((answer) => answer.json());`;
      return `${address}
        const request = new XMLHttpRequest();
        request.open('GET', address, false);
        request.send();
        export default JSON.parse(request.responseText);`;
    },
  };
}
