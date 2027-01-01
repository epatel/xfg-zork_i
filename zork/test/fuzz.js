// Types random commands from the game's own dictionary, and reports crashes and hangs. Usage: node fuzz.js game.js [GAMES] [MOVES]
const path = require("path"), fs = require("fs");
const file = path.resolve(process.argv[2]), game = require(file);
const words = [...fs.readFileSync(file, "utf8").match(/const WORDS = \{([\s\S]*?)\};/)[1].matchAll(/"([a-z]+)":/g)].map(m => m[1]);
const ways = ["north", "south", "east", "west", "up", "down", "ne", "nw", "se", "sw", "in", "out"];
const games = Number(process.argv[3] || 40), moves = Number(process.argv[4] || 1500);
const rooms = new Set(), faults = new Map();
let typed = 0, answered = 0;
for (let g = 1; g <= games; g++) {
  let n = g * 7919;
  const pick = list => list[(n = (Math.imul(n, 1103515245) + 12345) & 0x7fffffff, (n >> 8) % list.length)];
  const z = game.machine(g), last = [];
  let run = game.start(z), give;
  for (let i = 0; i < moves;) {
    try {
      const r = run.next(give);
      if (r.done) break;
      give = 1;
      if (r.value === "read") {
        if (z.out.length > 20) answered++;
        z.out = "";
        rooms.add(game.glob(z, game.AT.here));
        const k = pick([0, 0, 0, 1, 2, 3]);
        give = k === 0 ? pick(ways) : k === 1 ? "take all" : k === 2 ? pick(words) + " " + pick(words) : [pick(words), pick(words), "with", pick(words)].join(" ");
        if (/^(quit|q|restar|restor|save)/.test(give)) give = "look";
        last.push(give);
        i++;
        typed++;
      }
    } catch (e) {
      if (e instanceof game.Stop) break;
      const key = e.message + " " + (e.stack.match(/at (r_\w+)/) || [])[1];
      faults.set(key, `game ${g}, after: ${last.slice(-3).join(" / ")}`);
      break;
    }
  }
}
console.log(`${typed} commands, ${answered} answers, ${rooms.size} rooms seen, ${faults.size} kinds of crash`);
for (const [k, v] of faults) console.log("  " + k + " (" + v + ")");
process.exitCode = faults.size ? 1 : 0;
