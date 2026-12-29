// Review pages for the editing workflow. No dependencies. Usage:
//   node review/server.mjs [--port 4173] [--root .]
// Media is served read-only from the project root (Range supported); approvals and notes
// are saved to working/review/<name>.json.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const port = Number(opt('--port', 4173));
const root = path.resolve(opt('--root', path.join(here, '..')));
const stateDir = path.join(root, 'working', 'review');
fs.mkdirSync(stateDir, { recursive: true });
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.mp4': 'video/mp4', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4' };

// Resolve a request path inside the project root only.
function inRoot(rel) {
  const p = path.resolve(root, '.' + path.sep + decodeURIComponent(rel));
  return p === root || p.startsWith(root + path.sep) ? p : null;
}
function ff(argv) {
  return new Promise((res, rej) => {
    const c = spawn('ffmpeg', ['-v', 'error', ...argv], { stdio: ['ignore', 'pipe', 'inherit'] });
    const bufs = [];
    c.stdout.on('data', (d) => bufs.push(d));
    c.on('close', (code) => (code === 0 ? res(Buffer.concat(bufs)) : rej(new Error('ffmpeg ' + code))));
  });
}
const peakCache = new Map();
async function peaks(file, bins) {
  const key = file + bins;
  if (peakCache.has(key)) return peakCache.get(key);
  const pcm = await ff(['-i', file, '-vn', '-ac', '1', '-ar', '2000', '-f', 's16le', '-']);
  const n = pcm.length / 2, per = Math.max(1, Math.floor(n / bins)), out = [];
  for (let b = 0; b < bins; b++) {
    let m = 0;
    for (let i = b * per; i < Math.min(n, (b + 1) * per); i++) m = Math.max(m, Math.abs(pcm.readInt16LE(i * 2)));
    out.push(+(m / 32768).toFixed(3));
  }
  peakCache.set(key, out);
  return out;
}
function send(res, code, body, type = 'application/json') {
  res.writeHead(code, { 'content-type': type, 'cache-control': 'no-store' });
  res.end(body);
}
function serveFile(req, res, p) {
  if (!p || !fs.existsSync(p) || !fs.statSync(p).isFile()) return send(res, 404, 'not found', 'text/plain');
  const size = fs.statSync(p).size, type = types[path.extname(p)] || 'application/octet-stream';
  const m = /bytes=(\d*)-(\d*)/.exec(req.headers.range || '');
  if (m) {
    let s = m[1] ? Number(m[1]) : 0, e = m[2] ? Math.min(Number(m[2]), size - 1) : size - 1;
    if (!m[1] && m[2]) { s = Math.max(0, size - Number(m[2])); e = size - 1; }   // suffix range: the last N bytes (browsers ask for the moov box this way)
    res.writeHead(206, { 'content-type': type, 'accept-ranges': 'bytes', 'content-range': `bytes ${s}-${e}/${size}`, 'content-length': e - s + 1 });
    return fs.createReadStream(p, { start: s, end: e }).pipe(res);
  }
  res.writeHead(200, { 'content-type': type, 'accept-ranges': 'bytes', 'content-length': size });
  fs.createReadStream(p).pipe(res);
}

http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  try {
    if (u.pathname === '/') return send(res, 200, fs.readFileSync(path.join(here, 'index.html')), 'text/html');
    if (u.pathname.startsWith('/page/')) return serveFile(req, res, path.join(here, path.basename(u.pathname)));
    if (u.pathname.startsWith('/media/')) return serveFile(req, res, inRoot(u.pathname.slice(7)));
    if (u.pathname === '/api/peaks') {
      const p = inRoot(u.searchParams.get('file') || '');
      return send(res, 200, JSON.stringify(await peaks(p, Number(u.searchParams.get('bins') || 1200))));
    }
    if (u.pathname === '/api/still') { // one JPEG frame at time t
      const p = inRoot(u.searchParams.get('file') || '');
      const jpg = await ff(['-ss', String(Number(u.searchParams.get('t') || 0)), '-i', p, '-frames:v', '1', '-vf', 'scale=480:-2', '-f', 'image2pipe', '-c:v', 'mjpeg', '-']);
      return send(res, 200, jpg, 'image/jpeg');
    }
    const m = /^\/api\/state\/([\w.-]+)$/.exec(u.pathname);
    if (m) {
      const f = path.join(stateDir, m[1] + '.json');
      if (req.method === 'POST') {
        let body = '';
        for await (const c of req) body += c;
        JSON.parse(body);
        fs.writeFileSync(f, body);
        return send(res, 200, '{"ok":true}');
      }
      return send(res, 200, fs.existsSync(f) ? fs.readFileSync(f) : 'null');
    }
    send(res, 404, 'not found', 'text/plain');
  } catch (e) { send(res, 500, JSON.stringify({ error: String(e.message) })); }
}).on('error', e => {
  if (e.code !== 'EADDRINUSE') throw e;
  console.error(`Port ${port} is already in use, maybe by another review server. Stop it or run: npm run review -- --port ${port + 1}`);
  process.exit(1);
}).listen(port, '127.0.0.1', () => console.log(`review pages on http://127.0.0.1:${port}`));
