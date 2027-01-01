// A small player for story files of version 3, to compare with the original. It is not a full one: there is no status
// line, no second window and no file for SAVE. `random` gives the same numbers as js/runtime.
const A = ["abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", " \n0123456789.,!?_#'\"/\\-:()"];
const num = n => (n << 16) >> 16;
function cut(word) {
  let n = 0;
  for (let i = 0; i < word.length; i++) if ((n += A[0].includes(word[i]) ? 1 : A[2].includes(word[i]) ? 2 : 4) > 6) return word.slice(0, i);
  return word;
}
class Story {
  constructor(file, seed) {
    this.file = file;
    this.seed = seed;
    this.restart();
  }
  restart() {
    this.m = Uint8Array.from(this.file);
    this.out = "";
    this.stuck = false;
    this.pc = this.w(6);
    this.frames = [{ locals: [], stack: [], ret: 0, store: -1 }];
    this.waiting = null;
    this.over = false;
  }
  copy() { return { m: this.m.slice(), pc: this.pc, seed: this.seed, waiting: this.waiting, over: this.over, frames: this.frames.map(f => ({ ...f, locals: [...f.locals], stack: [...f.stack] })) }; }
  back(c) { Object.assign(this, { m: c.m.slice(), pc: c.pc, seed: c.seed, waiting: c.waiting, over: c.over, stuck: false, out: "", frames: c.frames.map(f => ({ ...f, locals: [...f.locals], stack: [...f.stack] })) }); }
  w(a) { return this.m[a] << 8 | this.m[a + 1]; }
  sw(a, v) { this.m[a] = v >> 8 & 255; this.m[a + 1] = v & 255; }
  get top() { return this.frames[this.frames.length - 1]; }
  load(v) { return v === 0 ? this.top.stack.pop() : v < 16 ? this.top.locals[v - 1] : this.w(this.w(12) + 2 * (v - 16)); }
  store(v, x) {
    x &= 0xffff;
    if (v === 0) this.top.stack.push(x); else if (v < 16) this.top.locals[v - 1] = x; else this.sw(this.w(12) + 2 * (v - 16), x);
  }
  peek(v) { return v === 0 ? this.top.stack[this.top.stack.length - 1] : this.load(v); }
  poke(v, x) { if (v === 0) this.top.stack.pop(); this.store(v, x); }
  text(a, short) {   // [the text, the address after it]
    const z = [];
    for (;;) { const x = this.w(a); a += 2; z.push(x >> 10 & 31, x >> 5 & 31, x & 31); if (x & 0x8000) break; }
    let s = "", set = 0;
    for (let i = 0; i < z.length; i++) {
      const c = z[i];
      if (c === 0) s += " ";
      else if (c < 4) { if (!short && i + 1 < z.length) s += this.text(2 * this.w(this.w(24) + 2 * (32 * (c - 1) + z[i + 1])), true)[0]; i++; set = 0; continue; }
      else if (c < 6) { set = c - 3; continue; }
      else if (set === 2 && c === 6) { if (i + 2 < z.length) s += String.fromCharCode(z[i + 1] << 5 | z[i + 2]); i += 2; }
      else s += A[set][c - 6];
      set = 0;
    }
    return [s, a];
  }
  obj(o) { return this.w(10) + 62 + 9 * (o - 1); }
  prop(o, p) {   // the address of the data, or 0
    let a = this.w(this.obj(o) + 7);
    for (a += 1 + 2 * this.m[a]; this.m[a]; a += 2 + (this.m[a] >> 5)) if ((this.m[a] & 31) === p) return a + 1;
    return 0;
  }
  unlink(o) {
    const at = this.obj(o), up = this.m[at + 4];
    if (!up) return;
    if (this.m[this.obj(up) + 6] === o) this.m[this.obj(up) + 6] = this.m[at + 5];
    else { let x = this.m[this.obj(up) + 6]; while (this.m[this.obj(x) + 5] !== o) x = this.m[this.obj(x) + 5]; this.m[this.obj(x) + 5] = this.m[at + 5]; }
    this.m[at + 4] = this.m[at + 5] = 0;
  }
  random(n) {
    n = num(n);
    if (n <= 0) { this.seed = -n || 1; return 0; }
    this.seed = (Math.imul(this.seed, 1103515245) + 12345) & 0x7fffffff;
    return (this.seed >> 8) % n + 1;
  }
  words() {   // the address of each word in the dictionary
    if (this.dict) return this.dict;
    const at = this.w(8), skip = this.m[at], size = this.m[at + skip + 1], n = this.w(at + skip + 2), d = new Map();
    for (let i = 0; i < n; i++) { const a = at + skip + 4 + i * size; d.set(this.text(a)[0], a); }
    return this.dict = d;
  }
  line(s) {
    const [text, lex] = this.waiting;
    this.waiting = null;
    s = s.toLowerCase().slice(0, this.m[text] - 1);
    for (let i = 0; i < s.length; i++) this.m[text + 1 + i] = s.charCodeAt(i);
    this.m[text + 1 + s.length] = 0;
    let n = 0;
    for (const w of s.matchAll(/[.,"]|[^ .,"]+/g)) {
      if (n >= this.m[lex]) break;
      const at = lex + 2 + 4 * n++;
      this.sw(at, this.words().get(cut(w[0])) || 0);
      this.m[at + 2] = w[0].length;
      this.m[at + 3] = w.index + 1;
    }
    this.m[lex + 1] = n;
  }
  ret(x) { const f = this.frames.pop(); this.pc = f.ret; this.store(f.store, x); }
  branch(yes) {
    const b = this.m[this.pc++];
    let off = b & 63;
    if (!(b & 64)) { off = off << 8 | this.m[this.pc++]; if (off & 0x2000) off -= 0x4000; }
    if (yes !== !!(b & 128)) return;
    if (off === 0 || off === 1) this.ret(off); else this.pc += off - 2;
  }
  run() {   // to the next line that it wants, or the end
    for (let steps = 0; !this.waiting && !this.over; steps++) {
      if (steps > 1e6) { this.stuck = true; return; }   // as after READ BOAT in the boat
      this.step();
    }
  }
  step() {
    const m = this.m, at = this.pc, op = m[this.pc++], args = [];
    const arg = t => { if (t === 0) { args.push(this.w(this.pc)); this.pc += 2; } else if (t === 1) args.push(m[this.pc++]); else if (t === 2) args.push(this.load(m[this.pc++])); };
    const put = x => this.store(m[this.pc++], x);
    let kind, code;
    if (op < 128) { kind = 2; code = op & 31; arg(op & 64 ? 2 : 1); arg(op & 32 ? 2 : 1); }
    else if (op < 176) { kind = 1; code = op & 15; arg(op >> 4 & 3); }
    else if (op < 192) { kind = 0; code = op & 15; }
    else {
      kind = op < 224 ? 2 : 3; code = op & 31;
      const t = m[this.pc++];
      for (let s = 6; s >= 0 && (t >> s & 3) !== 3; s -= 2) arg(t >> s & 3);
    }
    const [a, b, c] = args;
    if (kind === 2) switch (code) {
      case 1: return this.branch(args.slice(1).includes(a));
      case 2: return this.branch(num(a) < num(b));
      case 3: return this.branch(num(a) > num(b));
      case 4: case 5: { const x = num(this.peek(a)) + (code === 4 ? -1 : 1); this.poke(a, x); return this.branch(code === 4 ? num(x) < num(b) : num(x) > num(b)); }
      case 6: return this.branch((a ? m[this.obj(a) + 4] : 0) === b);
      case 7: return this.branch((a & b) === b);
      case 8: return put(a | b);
      case 9: return put(a & b);
      case 10: return this.branch(a !== 0 && (m[this.obj(a) + (b >> 3)] >> (7 - (b & 7)) & 1) === 1);
      case 11: if (a) m[this.obj(a) + (b >> 3)] |= 128 >> (b & 7); return;
      case 12: if (a) m[this.obj(a) + (b >> 3)] &= ~(128 >> (b & 7)); return;
      case 13: return this.poke(a, b);
      case 14: if (a) { this.unlink(a); m[this.obj(a) + 4] = b; if (b) { m[this.obj(a) + 5] = m[this.obj(b) + 6]; m[this.obj(b) + 6] = a; } } return;
      case 15: return put(this.w(a + 2 * b & 0xffff));
      case 16: return put(m[a + b & 0xffff]);
      case 17: { const p = a ? this.prop(a, b) : 0; return put(!p ? this.w(this.w(10) + 2 * (b - 1)) : m[p - 1] >> 5 ? this.w(p) : m[p]); }
      case 18: return put(a ? this.prop(a, b) : 0);
      case 19: { let p; if (b) { p = this.prop(a, b); p += (m[p - 1] >> 5) + 1; } else { p = this.w(this.obj(a) + 7); p += 1 + 2 * m[p]; } return put(m[p] & 31); }
      case 20: return put(num(a) + num(b));
      case 21: return put(num(a) - num(b));
      case 22: return put(Math.imul(num(a), num(b)));
      case 23: return put(Math.trunc(num(a) / num(b)));
      case 24: return put(num(a) % num(b));
    }
    if (kind === 1) switch (code) {
      case 0: return this.branch(a === 0);
      case 1: case 2: { const x = a ? m[this.obj(a) + 4 + code] : 0; put(x); return this.branch(x !== 0); }
      case 3: return put(a ? m[this.obj(a) + 4] : 0);
      case 4: return put(a ? (m[a - 1] >> 5) + 1 : 0);
      case 5: return this.poke(a, num(this.peek(a)) + 1);
      case 6: return this.poke(a, num(this.peek(a)) - 1);
      case 7: this.out += this.text(a)[0]; return;
      case 9: if (a) this.unlink(a); return;
      case 10: this.out += a ? this.text(this.w(this.obj(a) + 7) + 1)[0] : ""; return;
      case 11: return this.ret(a);
      case 12: this.pc += num(a) - 2; return;
      case 13: this.out += this.text(2 * a)[0]; return;
      case 14: return put(this.peek(a));
      case 15: return put(~a);
    }
    if (kind === 0) switch (code) {
      case 0: return this.ret(1);
      case 1: return this.ret(0);
      case 2: case 3: { const [s, to] = this.text(this.pc); this.out += s; this.pc = to; if (code === 3) { this.out += "\n"; this.ret(1); } return; }
      case 4: return;
      case 5: case 6: return this.branch(code === 5);   // SAVE always works, RESTORE never does
      case 7: case 10: this.over = code === 7 ? "restart" : "quit"; return;
      case 8: return this.ret(this.top.stack.pop());
      case 9: this.top.stack.pop(); return;
      case 11: this.out += "\n"; return;
      case 12: return;
      case 13: return this.branch(true);
    }
    if (kind === 3) switch (code) {
      case 0: {
        const store = m[this.pc++];
        if (!a) return this.store(store, 0);
        let p = 2 * a;
        const n = m[p++], locals = [];
        for (let i = 0; i < n; i++, p += 2) locals.push(i + 1 < args.length ? args[i + 1] : this.w(p));
        this.frames.push({ locals, stack: [], ret: this.pc, store });
        this.pc = p;
        return;
      }
      case 1: return this.sw(a + 2 * b & 0xffff, c);
      case 2: m[a + b & 0xffff] = c; return;
      case 3: { const p = this.prop(a, b); if (p) { if (m[p - 1] >> 5) this.sw(p, c); else m[p] = c; } return; }
      case 4: this.waiting = [a, b]; return;
      case 5: this.out += String.fromCharCode(a); return;
      case 6: this.out += num(a); return;
      case 7: return put(this.random(a));
      case 8: this.top.stack.push(a); return;
      case 9: { const x = this.top.stack.pop(); return this.poke(a, x); }
      case 10: case 11: case 19: case 20: case 21: return;
    }
    throw new Error(`no operation ${op} at ${at}`);
  }
}
module.exports = { Story };
