/* Node bridge to the vendored step-player model (vendor/step-player/step-player-model.js).
   stdin:  {"data": <walkthrough doc>, "figureIds": ["id", ...]}
   stdout: {"errors": [...], "graph": <model.normalize(data)> or null}
   The model is the only definition of what a walkthrough document means; Python never re-implements it.
   No plug-ins are registered here: a carrier provides only the player's built-in capabilities. */
'use strict';
const path = require('path');
const model = require(path.join(__dirname, 'vendor', 'step-player', 'step-player-model.js'));

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (c) => { raw += c; });
process.stdin.on('end', () => {
  let out;
  try {
    const req = JSON.parse(raw);
    const errors = model.validate(req.data, req.figureIds || [], {});
    out = { errors: errors, graph: errors.length ? null : model.normalize(req.data) };
  } catch (e) {
    out = { errors: ['bridge: ' + (e && e.message ? e.message : String(e))], graph: null };
  }
  process.stdout.write(JSON.stringify(out));
});
