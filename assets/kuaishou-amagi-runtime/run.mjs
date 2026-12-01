import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import amagi from '@ikenxuan/amagi';

const args = process.argv.slice(2);
function flag(name, fallback) {
  const i = args.indexOf('--' + name);
  return i >= 0 && i + 1 < args.length ? args[i + 1] : fallback;
}
const photoId = String(flag('photo-id', '') || '');
const number = Number(flag('number', '50'));
const out = path.resolve(String(flag('out', '') || ''));
if (!/^[A-Za-z0-9_-]+$/.test(photoId)) {
  console.error('invalid_photo_id');
  process.exit(2);
}
if (!Number.isInteger(number) || number < 1 || number > 500) {
  console.error('invalid_number');
  process.exit(2);
}
if (!out) {
  console.error('missing_out');
  process.exit(2);
}
fs.mkdirSync(out, { recursive: true });

const started = new Date().toISOString();
const ks = amagi({ cookies: {} }).kuaishou.fetcher;
const receipts = [];
async function call(name, params, label) {
  const t0 = Date.now();
  let response = null;
  let error = null;
  try {
    response = await ks[name](params);
  } catch (e) {
    error = String((e && e.stack) || e);
  }
  const body = JSON.stringify({
    label,
    method: name,
    params,
    started: new Date().toISOString(),
    elapsed_ms: Date.now() - t0,
    error,
    response
  }, null, 2) + '\n';
  const sha256 = crypto.createHash('sha256').update(body, 'utf8').digest('hex');
  const file = path.join(out, label + '.json');
  fs.writeFileSync(file, body, 'utf8');
  receipts.push({ label, kind: label, method: name, file: label + '.json', bytes: Buffer.byteLength(body), sha256 });
  return response;
}

const video = await call('fetchVideoWork', { photoId }, 'video');
const comments = await call('fetchWorkComments', { photoId, number }, 'comments');
const manifest = {
  schema: 1,
  started,
  ended: new Date().toISOString(),
  photo_id: photoId,
  number,
  runtime: '@ikenxuan/amagi 7.0.0-beta.11 (bundled)',
  cookies_read: false,
  captcha_solved: false,
  receipts
};
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n', 'utf8');
console.log(JSON.stringify({
  manifest: 'manifest.json',
  receipts: receipts.length,
  video_success: Boolean(video && video.success),
  comments_success: Boolean(comments && comments.success),
  incomplete: (comments && comments.meta && comments.meta.incomplete) || null
}));
