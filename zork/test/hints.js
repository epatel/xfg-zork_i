// Checks the hints. Usage: node hints.js game.js moves.txt [-v]
// At each position of a walkthrough it types the commands that the hint has in CAPITALS, on a copy of the game, and looks
// for answers that refuse them. Then it does the same in every room, as a player who has just found the lamp.
const fs = require("fs"), path = require("path");
const game = require(path.resolve(process.argv[2])), verbose = process.argv.includes("-v");
const REFUSED = /can't go that way|don't know the word|can't see any|don't have the (?!set of teeth)|used the word|wasn't a sentence|What do you want|too dark|don't see|isn't here|not here|already|There is a wall|There is no (?!door)|can't reach|Nothing happens|nothing to/i;
const WAY = /^(NORTH|SOUTH)?(EAST|WEST)?$|^(UP|DOWN|IN)$/;
let luck = 1;
function at(m) {   // the prompt at a copy of the memory `m`
  const z = game.machine(luck = luck * 7919 % 2147483647 + 1);
  z.m.set(m);
  const run = game.resume(z), g = { z, over: false };
  g.say = line => {
    z.out = "";
    try {
      for (let give = line; ;) {
        const r = run.next(give);
        if (r.value === "read" || r.done) break;
        give = 1;
      }
    } catch (e) { if (!(e instanceof game.Stop)) throw e; g.over = true; }
    return z.out.replace(/\n?>\s*$/, "").trim();
  };
  g.say();
  return g;
}
const used = new Set(), bad = new Map();
let asked = 0, typed = 0;
function check(m, where) {
  let g = at(m);
  const text = game.hint(g.z);
  asked++;
  used.add(text);
  for (const line of text.match(/\b[A-Z]{2,}(?: [A-Z]+)*\b/g) || []) {
    if (WAY.test(line)) g = at(m);   // ways are often a choice
    if (g.over) break;
    const answer = g.say(line);
    typed++;
    if (REFUSED.test(answer) && !bad.has(text + line)) bad.set(text + line, `${where}\n  hint:   ${text}\n  ${line}: ${answer.replace(/\s+/g, " ").slice(0, 160)}`);
  }
}
const z0 = game.machine(1);
game.start(z0).next();
let live = at(z0.m), lamp = null;
for (const [n, raw] of fs.readFileSync(process.argv[3], "utf8").split("\n").entries()) {
  if (!raw.trim() || raw[0] === "#") continue;
  const [, say, star, want] = raw.trim().match(/^(.*?)(?:\s*=>(\*?)\s*(.*))?$/);
  const m = live.z.m.slice();
  check(m, `line ${n + 1}, before "${say}"`);
  let good = false, answer = "";   // as in walk.js
  for (let t = 0; t < 300 && !good; t++) {
    if (t) live = at(m);
    for (let k = 0; k < (star ? 25 : 1) && !good && !live.over; k++) {
      answer = live.say(say);
      good = !want || answer.includes(want);
      if (/You have died/.test(answer)) break;
    }
  }
  if (!good) { console.log(`line ${n + 1}: no "${want}" after ${say}\n${answer}`); process.exit(1); }
  if (/^turn on lamp/.test(say) && !lamp) lamp = live.z.m.slice();
}
for (const [room, n] of Object.entries(game.ROOMS)) {
  const g = at(lamp);
  g.z.out = "";
  game.visit(g.z, n);
  check(g.z.m.slice(), `put in ${room}`);
}
for (const fault of bad.values()) console.log(fault + "\n");
const all = Object.values(game.HINTS).flat().map(h => h[1]), rest = all.filter(t => !used.has(t));
if (verbose) console.log("Never given:\n  " + rest.join("\n  "));
console.log(`${asked} hints asked for, ${used.size} of ${new Set(all).size} seen, ${typed} commands typed, ${bad.size} refused`);
process.exit(bad.size ? 1 : 0);
