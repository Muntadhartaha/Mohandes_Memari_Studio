#!/usr/bin/env node
/**
 * Cross-platform (Linux Ubuntu / Windows / macOS) Headless Chrome CDP + FFmpeg renderer
 * for Mohandes Memari Studio architectural reels.
 *
 * Usage:
 *   node scripts/render_reel.mjs --dir episodes/ep_short_015 --ep ep_short_015
 */
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--dir' && argv[i + 1]) args.dir = argv[++i];
    else if (argv[i] === '--ep' && argv[i + 1]) args.ep = argv[++i];
    else if (argv[i] === '--cover-only') args.coverOnly = true;
  }
  if (!args.dir || !args.ep) {
    console.error('Usage: node scripts/render_reel.mjs --dir <episode_dir> --ep <ep_id>');
    process.exit(1);
  }
  return args;
}

function findChrome() {
  if (process.env.CHROME_PATH && fs.existsSync(process.env.CHROME_PATH)) {
    return process.env.CHROME_PATH;
  }
  const candidates = process.platform === 'win32'
    ? [
        'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
        'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
        'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
      ]
    : [
        '/usr/bin/google-chrome',
        '/usr/bin/google-chrome-stable',
        '/usr/bin/chromium-browser',
        '/usr/bin/chromium',
        '/snap/bin/chromium',
      ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  throw new Error('Could not find Chrome/Chromium binary. Set CHROME_PATH environment variable.');
}

function findFfmpeg() {
  if (process.env.FFMPEG_PATH && fs.existsSync(process.env.FFMPEG_PATH)) {
    return process.env.FFMPEG_PATH;
  }
  return 'ffmpeg';
}

const WIDTH = 1080;
const HEIGHT = 1920;
const FPS = 30;
const TOTAL_DUR = 18.0;
const TOTAL_FRAMES = Math.round(TOTAL_DUR * FPS); // Strictly 540 frames

async function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

async function launchChrome(chromePath, port, profileDir) {
  fs.mkdirSync(profileDir, { recursive: true });
  const chromeArgs = [
    '--headless=new',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${profileDir}`,
    `--window-size=${WIDTH},${HEIGHT}`,
    '--hide-scrollbars',
    '--disable-gpu-sandbox',
    '--no-first-run',
    '--no-default-browser-check',
    '--allow-file-access-from-files',
    '--force-device-scale-factor=1',
    '--disable-dev-shm-usage',
    '--font-render-hinting=none',
  ];
  if (process.platform !== 'win32') {
    chromeArgs.push('--no-sandbox', '--disable-setuid-sandbox');
  }
  chromeArgs.push('about:blank');

  const proc = spawn(chromePath, chromeArgs, { stdio: ['ignore', 'ignore', 'pipe'] });
  let stderrBuf = '';
  proc.stderr.on('data', d => { stderrBuf += d.toString(); });

  for (let i = 0; i < 80; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (res.ok) {
        const list = await res.json();
        const page = list.find(t => t.type === 'page');
        if (page && page.webSocketDebuggerUrl) {
          return { proc, wsUrl: page.webSocketDebuggerUrl };
        }
      }
    } catch {}
    await sleep(250);
  }
  try { proc.kill(); } catch {}
  throw new Error(`Timed out waiting for Chrome DevTools endpoint.\nChrome stderr:\n${stderrBuf.slice(-1000)}`);
}

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve);
      this.ws.addEventListener('error', reject);
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() {
    try { this.ws.close(); } catch {}
  }
}

function spawnFfmpeg(ffmpegPath, audioWav, coverPng, outPath) {
  const args = [
    '-y',
    '-f', 'image2pipe',
    '-vcodec', 'mjpeg',
    '-framerate', String(FPS),
    '-i', 'pipe:0',
    '-i', audioWav,
  ];
  const hasCover = coverPng && fs.existsSync(coverPng);
  if (hasCover) {
    args.push('-i', coverPng);
  }
  args.push(
    '-map', '0:v:0',
    '-map', '1:a:0',
  );
  if (hasCover) {
    args.push('-map', '2:v:0', '-c:v:1', 'png', '-disposition:v:1', 'attached_pic');
  }
  args.push(
    '-c:v:0', 'libx264',
    '-preset', 'veryfast',
    '-crf', '20',
    '-pix_fmt', 'yuv420p',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-movflags', '+faststart',
    '-t', String(TOTAL_DUR),
    outPath
  );

  const proc = spawn(ffmpegPath, args, { stdio: ['pipe', 'ignore', 'pipe'] });
  let errLog = '';
  proc.stderr.on('data', d => { errLog += d.toString(); });
  const done = new Promise((resolve, reject) => {
    proc.on('close', code => {
      if (code === 0) resolve();
      else reject(new Error(`ffmpeg exited ${code} for ${outPath}:\n${errLog.slice(-1200)}`));
    });
  });
  return { proc, done };
}

function writeFrame(stream, buf) {
  return new Promise((resolve, reject) => {
    const ok = stream.write(buf, (err) => {
      if (err) reject(err);
    });
    if (ok) resolve();
    else stream.once('drain', resolve);
  });
}

async function renderCover(cdp, coverHtml, outCover) {
  const t0 = Date.now();
  await cdp.send('Page.navigate', { url: pathToFileURL(coverHtml).href });
  await sleep(600);

  const evalRes = await cdp.send('Runtime.evaluate', {
    awaitPromise: true,
    returnByValue: true,
    expression: `(async () => {
      await document.fonts.load("400 118px 'Jomhuria'");
      await document.fonts.load("700 27px 'IBM Plex Sans Arabic'");
      await document.fonts.load("500 20px 'IBM Plex Sans Arabic'");
      await document.fonts.ready;
      const imgs = Array.from(document.images);
      await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(r => { img.onload = r; img.onerror = r; })));
      return {
        fonts: Array.from(document.fonts).map(f => ({ family: f.family, weight: f.weight, status: f.status })),
        imgs: imgs.map(i => [i.id || i.className, i.naturalWidth, i.naturalHeight])
      };
    })()`
  });
  console.log('[COVER] Assets verified:', JSON.stringify(evalRes.result.value));

  await cdp.send('Runtime.evaluate', {
    awaitPromise: true,
    expression: `new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))`
  });

  const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(outCover, Buffer.from(data, 'base64'));
  console.log(`[COVER] Exported (${((Date.now() - t0) / 1000).toFixed(2)}s):`, outCover);
}

async function renderVideo(cdp, ffmpegPath, sceneHtml, audioWav, coverPng, outFinal, epId) {
  const t0 = Date.now();
  await cdp.send('Page.navigate', { url: pathToFileURL(sceneHtml).href });
  await sleep(600);

  const evalRes = await cdp.send('Runtime.evaluate', {
    awaitPromise: true,
    returnByValue: true,
    expression: `(async () => {
      await document.fonts.load("400 80px 'Jomhuria'");
      await document.fonts.load("700 25px 'IBM Plex Sans Arabic'");
      await document.fonts.load("500 17px 'IBM Plex Sans Arabic'");
      await document.fonts.ready;
      const imgs = Array.from(document.images);
      await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(r => { img.onload = r; img.onerror = r; })));
      return {
        fontsCount: document.fonts.size,
        fonts: Array.from(document.fonts).map(f => ({ family: f.family, weight: f.weight, status: f.status })),
        imgs: imgs.map(i => [i.id || i.className, i.naturalWidth, i.naturalHeight])
      };
    })()`
  });
  console.log('[VIDEO] Assets verified:', JSON.stringify(evalRes.result.value));

  if (!fs.existsSync(audioWav)) {
    throw new Error(`Missing synthesized audio track: ${audioWav}`);
  }

  const ff = spawnFfmpeg(ffmpegPath, audioWav, coverPng, outFinal);
  const tFrames0 = Date.now();

  for (let f = 0; f < TOTAL_FRAMES; f++) {
    const t = f / FPS;
    await cdp.send('Runtime.evaluate', { expression: `window.renderAt(${t.toFixed(4)});` });
    await cdp.send('Runtime.evaluate', {
      awaitPromise: true,
      expression: `new Promise(r => requestAnimationFrame(() => r()))`
    });
    const { data } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 92 });
    await writeFrame(ff.proc.stdin, Buffer.from(data, 'base64'));

    if (f % 90 === 0 || f === TOTAL_FRAMES - 1) {
      const pct = (((f + 1) / TOTAL_FRAMES) * 100).toFixed(1);
      const elapsed = ((Date.now() - tFrames0) / 1000).toFixed(1);
      console.log(`[VIDEO] ${epId}: ${f + 1}/${TOTAL_FRAMES} (${pct}%) | ${elapsed}s`);
    }
  }

  ff.proc.stdin.end();
  await ff.done;
  console.log(`[VIDEO] Exported (${((Date.now() - t0) / 1000).toFixed(2)}s):`, outFinal);
}

async function main() {
  const args = parseArgs(process.argv);
  const epDir = path.resolve(args.dir);
  const epId = args.ep;

  const sceneHtml = path.join(epDir, 'scene.html');
  const coverHtml = path.join(epDir, 'cover.html');
  const audioWav = path.join(epDir, 'final_audio.wav');
  const outCover = path.join(epDir, `${epId}_cover.png`);
  const outFinal = path.join(epDir, `${epId}_final.mp4`);

  const chromePath = findChrome();
  const ffmpegPath = findFfmpeg();
  console.log(`[RENDER] Chrome: ${chromePath} | FFmpeg: ${ffmpegPath}`);

  const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), `mms_chrome_${epId}_`));
  const port = 9300 + Math.floor(Math.random() * 500);
  const { proc: chromeProc, wsUrl } = await launchChrome(chromePath, port, profileDir);
  const cdp = new CDPClient(wsUrl);
  await cdp.ready;

  try {
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: WIDTH,
      height: HEIGHT,
      deviceScaleFactor: 1,
      mobile: false,
    });

    await renderCover(cdp, coverHtml, outCover);
    if (!args.coverOnly) {
      await renderVideo(cdp, ffmpegPath, sceneHtml, audioWav, outCover, outFinal, epId);
    }
  } finally {
    cdp.close();
    try { chromeProc.kill(); } catch {}
    try { fs.rmSync(profileDir, { recursive: true, force: true }); } catch {}
  }
}

main().catch(err => {
  console.error('[RENDER ERROR]', err);
  process.exit(1);
});
