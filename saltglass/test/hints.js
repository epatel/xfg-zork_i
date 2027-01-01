// Checks the hints on the web page's engine. Usage: node hints.js index.html < moves
// At each position it types the commands that the hint has in CAPITALS, on a copy of the game, and looks for refusals.
const fs = require("fs");
const script = fs.readFileSync(process.argv[2], "utf8").match(/<script id="game">([\s\S]*?)<\/script>/)[1];
const g = new Function(script + "; return { WORLD, MSG, newState, step, hint, snapshot, load };")();
const refusals = ["no_way", "unknown", "not_here", "what", "need_tool", "have", "fixed", "nothing", "not_held"].map(k => g.MSG[k].split("{")[0])
  .concat(g.WORLD.verbs.map(v => v.otherwise), g.WORLD.rooms.flatMap(r => r.exits.map(e => e.blocked)));
const WAY = /^(NORTH|SOUTH|EAST|WEST|UP|DOWN)$/;   // ways are often a choice
let s = g.newState();
const used = new Set(), bad = new Set();
function check() {
  const text = g.hint(s);
  used.add(text);
  if (s.over) return;
  if (process.argv.includes("-v")) console.log(s.room.slice(6).padEnd(10) + text);
  const again = () => { const c = g.newState(); g.load(c, g.snapshot(s)); return c; };
  let copy = again();
  for (const line of text.match(/\b[A-Z]{2,}(?: [A-Z]+)*\b/g) || []) {
    if (WAY.test(line)) copy = again();
    const answer = g.step(copy, line).text;
    if (refusals.some(r => answer.startsWith(r)) || copy.over === "dead") bad.add(`${s.room}: ${text}\n  ${line}: ${answer}`);
  }
}
const moves = fs.readFileSync(0, "utf8").split("\n").filter(Boolean);
let luck = 1;
const chance = () => (luck = luck * 48271 % 2147483647) / 2147483647;
for (let t = 0; t < 300; t++) {   // first as it is, then with some moves left out
  s = g.newState();
  check();
  for (const line of moves) if (!t || chance() > .04) { g.step(s, line); check(); }
}
for (const r of g.WORLD.rooms) {
  const last = r.hints[r.hints.length - 1];
  if (!last || [last.needs, last.unless, last.has, last.lacks].some(x => x.length)) bad.add(`${r.id} needs a last hint without conditions`);
}
for (const b of bad) console.log(b);
console.log(`hints: ${used.size} of ${g.WORLD.rooms.reduce((n, r) => n + r.hints.length, 0)} seen, ${bad.size} refused`);
process.exit(bad.size ? 1 : 0);
