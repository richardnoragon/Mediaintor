// citeproc-js (Frank Bennett). Entire document processing preserves disambiguation.
const fs = require('fs');
const path = require('path');
const CSL = require('./citeproc_commonjs.js');
const request = JSON.parse(fs.readFileSync(0, 'utf8'));
const records = Object.fromEntries(request.records.map(r => [String(r.id), r]));
const style = fs.readFileSync(path.join(__dirname, request.style + '.csl'), 'utf8');
const engine = new CSL.Engine({
  retrieveLocale: lang => fs.readFileSync(path.join(__dirname,
    lang.startsWith('en-GB') ? 'locales-en-GB.xml' : 'locales-en-US.xml'), 'utf8'),
  retrieveItem: id => { if (!records[id]) throw Error('Missing reference: ' + id); return records[id]; }
}, style);
engine.setOutputFormat('html');
engine.updateItems([...new Set(request.clusters.flatMap(c => c.citationItems.map(i => String(i.id))))]);
engine.updateUncitedItems(request.uncited);
const citations = [];
const previous = [];
for (let i = 0; i < request.clusters.length; i++) {
  const c = request.clusters[i];
  const cluster = {citationID: c.citationID, citationItems: c.citationItems,
    properties: {noteIndex: request.style === 'chicago-notes-bibliography' ? (c.noteIndex || i + 1) : 0}};
  const result = engine.processCitationCluster(cluster, previous, []);
  for (const [index, html] of result[1]) citations[index] = html;
  previous.push([cluster.citationID, cluster.properties.noteIndex]);
}
const bibliography = engine.makeBibliography();
process.stdout.write(JSON.stringify({citations, bibliography: bibliography ? bibliography[1] : [],
  bibliographyOptions: bibliography ? bibliography[0] : {}, noteStyle: request.style === 'chicago-notes-bibliography'}));
