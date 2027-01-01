// Plays the web page's own engine in Node, printing what the terminal game prints. Usage: node play.js index.html < moves
const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const script = html.match(/<script id="game">([\s\S]*?)<\/script>/)[1];
const game = new Function(script + "; return { MSG, newState, opening, step, snapshot, restored };")();
const lines = fs.readFileSync(0, "utf8").split("\n");
if (lines[lines.length - 1] === "") lines.pop();
const s = game.newState();
let saved = "", out = game.opening(s), on = true;
while (on) {
  out += "\n" + game.MSG.prompt;
  if (!lines.length) { out += "\n"; break; }
  const r = game.step(s, lines.shift());
  out += r.text;
  if (r.want === "save") { saved = game.snapshot(s); out += game.MSG.saved + "\n"; }
  if (r.want === "restore") out += game.restored(s, saved);
  if (r.want === "quit") on = false;
}
process.stdout.write(out);
if (saved && process.argv[3]) fs.writeFileSync(process.argv[3], saved);
