// Types the same commands in our game and in the original story file, with the same luck, and compares the answers.
// Usage: node compare.js game.js zork1.z3 win.txt [-r N]
// The lines are those of walk.js. With -r, N random commands follow at each position, in both, until they differ.
const fs = require("fs"), path = require("path");
const game = require(path.resolve(process.argv[2])), { Story } = require("./z3.js");
const random = process.argv.includes("-r") ? Number(process.argv[process.argv.indexOf("-r") + 1]) : 0;
const old = new Story(fs.readFileSync(process.argv[3]), 1);
let z = game.machine(1), run = game.start(z);
// Different on purpose: the number of the release, and two objects without a name, where the original prints what happens
// to be in its memory. And PLAY CRETIN, where the source has an empty text and the original prints another one.
const tidy = s => s.replace(/Release \d+ \/ Serial number \w+/, "Release").replace(/(as he might have done!)\s+has no effect\./, "$1").replace(/gmfndj\s+fouilf|1b\s+It\s+shore/g, "").replace(/\n?>\s*$/, "").replace(/[ \n\t]+/g, " ").trim();
function ours(give) {
  z.kept = null;   // stays so when a room reads the next command itself, and then there is no position to go back to
  try {
    for (;;) {
      const r = run.next(give);
      if (r.value === "read" || r.done) break;
      give = r.value === "restore" ? 0 : 1;
    }
  } catch (e) {
    if (!(e instanceof game.Stop)) { z.out += ` [crash: ${e.message}]`; z.over = true; }
    else { z.out += ` [${e.why}]`; z.over = true; }
  }
  const s = tidy(z.out);
  z.out = "";
  return s;
}
function theirs(give) {
  if (give !== undefined) old.line(give);
  old.run();
  const s = tidy(old.out + (old.over ? ` [${old.over}]` : ""));
  old.out = "";
  return s;
}
const first = [ours(), theirs()];
console.log("ours:     " + first[0].slice(0, 330) + "\noriginal: " + first[1].slice(0, 330) + "\n");
const save = () => ({ m: z.kept && z.kept.slice(), seed: z.seed, old: old.copy() });
function back(p, seed) {
  z = game.machine(1);
  z.m.set(p.m);
  run = game.resume(z);
  ours();
  old.back(p.old);
  z.seed = old.seed = seed;
}
let same = 0, lines = 0;
const differ = new Map(), stuck = new Set();
function both(say, where) {
  const a = ours(say), b = theirs(say);
  seen = [...new Set(a.toLowerCase().match(/[a-z]{3,}/g) || [])].filter(w => Object.hasOwn(game.WORDS, w.slice(0, 6)));
  if (old.stuck) { stuck.add(say); return [a, false]; }
  if (a === b) { same++; return [a, true]; }
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  const key = a.slice(i, i + 50) + "|" + b.slice(i, i + 50), d = differ.get(key) || { n: 0, where, say, a: a.slice(Math.max(0, i - 40), i + 160), b: b.slice(Math.max(0, i - 40), i + 160) };
  d.n++;
  differ.set(key, d);
  return [a, false];
}
const words = Object.keys(game.WORDS).filter(w => /^[a-z]+$/.test(w) && !/^(quit|q|restar|restor|save)$/.test(w));
let n0 = 1;
const pick = list => list[(n0 = (Math.imul(n0, 1103515245) + 12345) & 0x7fffffff, (n0 >> 8) % list.length)];
const verbs = `take|all drop|all examine|all take drop open close examine read push pull move turn|on turn|off light|with|match attack|with|sword attack|with|knife eat drink
  cross jump climb enter exit|from look|in look|under look|behind rub kick knock|on throw put|in|case put|on|table give|to|thief tie|to|railing
  fill|with|water dig|with|shovel unlock|with|key inflate|with|pump burn|with|torch cut|with|knife wave smell listen|to talk|to pour|on|ground wear
  follow find pray ring wind break|with|sword touch raise lower squeeze swim|in get|in get|out|of`.split(/\s+/).map(v => v.split("|"));
let seen = [];
function sense() {   // a verb with something from the last answer
  const [v, ...rest] = pick(verbs), x = pick(seen.length ? seen : ["house"]);
  return rest.length === 2 || ["with", "to"].includes(rest[0]) && rest[1] ? `${v} ${x} ${rest.join(" ")}` : [v, ...rest, x].join(" ");
}
const wild = () => [sense, sense, sense, () => pick(["n", "s", "e", "w", "u", "d", "ne", "nw", "se", "sw", "in", "out"]), () => pick(["take all", "drop all", "look", "wait", "inventory"]),
  () => pick(words) + " " + pick(words), () => [pick(words), pick(words), "with", pick(words)].join(" ")][pick([0, 1, 2, 3, 3, 4, 5, 6])]();
let luck = 1;
for (const row of fs.readFileSync(process.argv[4], "utf8").split("\n")) {
  const line = row.trim();
  lines++;
  if (!line || line[0] === "#") continue;
  const [, say, star, want] = line.match(/^(.*?)(?:\s*=>(\*?)\s*(.*))?$/);
  const here = save();
  if (random && here.m) {
    back(here, lines);
    const said = [];
    for (let i = 0; i < random && !old.over && !z.over; i++) { said.push(wild()); if (!both(said[i], `line ${lines}, ${said.slice(-3).join(" / ")}`)[1]) break; }
  }
  let good = false;
  for (let t = 0; t < 300 && !good; t++) {
    if (here.m && (t || random)) back(here, t ? luck = luck * 7919 % 2147483647 + 1 : here.seed);
    for (let k = 0; k < (star ? 25 : 1) && !good && !old.over && !z.over; k++) {
      const [text, ok] = both(say, `line ${lines}`);
      if (!ok) { if (!good && !here.m) t = 300; break; }
      good = !want || text.includes(tidy(want));
    }
  }
  if (!good) { console.log(`stopped at line ${lines}: ${line}`); break; }
}
console.log(`${same} answers the same, ${[...differ.values()].reduce((n, d) => n + d.n, 0)} different, of ${differ.size} kinds`);
if (stuck.size) console.log(`The original never answers: ${[...stuck].slice(0, 8).join(", ")}`);
for (const d of [...differ.values()].sort((a, b) => b.n - a.n).slice(0, 25)) console.log(`\n${d.n} x "${d.say}" (${d.where})\n  ours:     ${d.a}\n  original: ${d.b}`);
process.exitCode = differ.size ? 1 : 0;
