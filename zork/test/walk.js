// Plays a walkthrough and checks the answers. Usage: node walk.js game.js moves.txt [-v]
// A line is `command` or `command => text that the answer must have`. Fights and the thief are random: when the text
// does not come, the command is tried again from the same position with other luck. `command =>* text` repeats the
// command, and goes on with the game, until the text comes. Lines that start with # are comments.
// With `-r N`, N random commands are also typed at each position, to find crashes and hangs all over the map.
const fs = require("fs"), path = require("path");
const game = require(path.resolve(process.argv[2])), verbose = process.argv.includes("-v");
const TRIES = 300;
let z = game.machine(1), run = game.start(z), luck = 1;
function until(give) {   // runs to the next prompt, and returns the answer
  for (;;) {
    const r = run.next(give);
    if (r.value === "read" || r.done) break;
    give = 1;
  }
  const out = z.out.replace(/\n?>\s*$/, "").trim();
  z.out = "";
  return out;
}
function back(m) {   // to the prompt of an earlier position
  z = game.machine(luck = luck * 7919 % 2147483647 + 1);
  z.m.set(m);
  run = game.resume(z);
  until();
}
let last = until();
const show = (line, text) => { if (verbose) console.log("> " + line + "\n" + text + "\n"); };
const fail = (n, why) => { console.log(`line ${n}: ${why}\n${last}`); process.exit(1); };
show("", last);
const lines = fs.readFileSync(process.argv[3], "utf8").split("\n");
let count = 0, typed = 0;
const random = process.argv.includes("-r") ? Number(process.argv[process.argv.indexOf("-r") + 1]) : 0;
const words = Object.keys(game.WORDS).filter(w => /^[a-z]+$/.test(w) && !/^(quit|q|restar|restor|save)$/.test(w));
const rooms = new Set(), faults = new Map();
let n0 = 1;
const pick = list => list[(n0 = (Math.imul(n0, 1103515245) + 12345) & 0x7fffffff, (n0 >> 8) % list.length)];
function wild(m, where) {   // random commands on a copy of the position
  const mine = [z, run], said = [];
  back(m);
  try {
    for (let i = 0; i < random; i++) {
      rooms.add(game.glob(z, game.AT.here));
      said.push([() => pick(["n", "s", "e", "w", "u", "d", "ne", "nw", "se", "sw", "in", "out"]), () => pick(["take all", "drop all", "look", "wait"]),
        () => pick(words) + " " + pick(words), () => [pick(words), pick(words), "with", pick(words)].join(" ")][pick([0, 1, 2, 2, 3, 3])]());
      typed++;
      until(said[i]);
    }
  } catch (e) {
    if (!(e instanceof game.Stop)) faults.set(e.message + " " + (e.stack.match(/at (r_\w+)/) || [])[1], `after line ${where}: ${said.slice(-3).join(" / ")}`);
  }
  [z, run] = mine;
}
for (let n = 1; n <= lines.length; n++) {
  const line = lines[n - 1].trim();
  if (!line || line[0] === "#") continue;
  const [, say, star, want] = line.match(/^(.*?)(?:\s*=>(\*?)\s*(.*))?$/);
  const turn = () => { try { last = until(say); } catch (e) { if (!(e instanceof game.Stop)) throw e; last = z.out + "\n[" + e.why + "]"; } };
  const here = z.kept.slice();
  if (random) { const luck0 = luck; wild(here, n); luck = luck0; }
  let good = false;
  for (let t = 0; t < TRIES && !good; t++) {
    if (t) back(here);
    for (let k = 0; k < (star ? 25 : 1) && !good; k++) {
      turn();
      good = !want || last.includes(want);
      if (/\*\*\*\*  You have died|\[quit\]/.test(last) && !good) break;
    }
  }
  if (!good) fail(n, `"${say}" never gave "${want}". The last answer:`);
  if (/You have died/.test(last)) fail(n, `"${say}" was deadly:`);
  count++;
  show(line, last);
}
console.log(`${count} commands, score ${game.glob(z, game.AT.score)}`);
if (random) console.log(`${typed} random commands, ${rooms.size} rooms seen, ${faults.size} kinds of crash`);
for (const [k, v] of faults) console.log("  " + k + " (" + v + ")");
process.exitCode = faults.size ? 1 : 0;
