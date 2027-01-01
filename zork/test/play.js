// Plays game.js with the lines on stdin. Usage: node play.js game.js [SEED] < moves
const fs = require("fs");
const game = require(require("path").resolve(process.argv[2]));
const lines = fs.readFileSync(0, "utf8").split("\n");
if (lines[lines.length - 1] === "") lines.pop();
const z = game.machine(Number(process.argv[3] || 1));
let run = game.start(z), saved = null, give;
const show = () => { process.stdout.write(z.out); z.out = ""; };
for (;;) {
  let r;
  try { r = run.next(give); } catch (e) {
    if (!(e instanceof game.Stop)) { show(); throw e; }
    show();
    if (e.why === "quit") break;
    z.m = game.machine(1).m;
    run = game.start(z);
    give = undefined;
    continue;
  }
  show();
  if (r.done) break;
  if (r.value === "read") {
    if (!lines.length) break;
    give = lines.shift();
    process.stdout.write(give + "\n");
  } else if (r.value === "save") { saved = z.m.slice(); give = 1; }
  else if (r.value === "restore") { give = saved ? 1 : 0; if (saved) z.m.set(saved); }
  else give = 1;
}
