// Records the trailer stage with Chrome's screencast, then encodes a silent 1920x1080 30 fps video.
import { chromium } from 'playwright-core';
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process';
const [cfg, outDir, ffmpeg] = process.argv.slice(2);
const fr = path.join(outDir, cfg + '-frames'); fs.rmSync(fr, { recursive: true, force: true }); fs.mkdirSync(fr, { recursive: true });
const b = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
  args: ['--autoplay-policy=no-user-gesture-required', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const p = await ctx.newPage();
p.on('console', m => console.log('[page]', m.text()));
await p.goto(`http://127.0.0.1:8794/trailer/stage.html?cfg=${cfg}`);
await p.waitForFunction(() => window.__ready === true, null, { timeout: 20000 });
const cdp = await ctx.newCDPSession(p);
const frames = [];
cdp.on('Page.screencastFrame', async (f) => {
  const i = frames.length; const file = path.join(fr, String(i).padStart(5, '0') + '.jpg');
  fs.writeFileSync(file, Buffer.from(f.data, 'base64')); frames.push({ file, ts: f.metadata.timestamp });
  cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
});
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
await p.waitForTimeout(600);
await p.evaluate(() => window.__go());
await p.waitForFunction(() => window.__done === true, null, { timeout: 180000, polling: 200 });
await p.waitForTimeout(300);
await cdp.send('Page.stopScreencast');
const t0 = await p.evaluate(() => window.__t0wall / 1000);
const events = await p.evaluate(() => window.__events);
const end = events.find(e => e.type === 'end')?.t ?? 68;
await b.close();
fs.writeFileSync(path.join(outDir, cfg + '-events.json'), JSON.stringify(events, null, 1));
fs.writeFileSync(path.join(outDir, cfg + '-frames.json'), JSON.stringify({ frames, t0, end }));
console.log('missing/errors:', JSON.stringify(events.filter(e => e.type === 'missing' || e.type === 'err')));
execFileSync('python3', [path.join(path.dirname(process.argv[1]), 'encode.py'), path.join(outDir, cfg + '-frames.json'), path.join(outDir, cfg + '-video.mp4'), ffmpeg], { stdio: 'inherit' });
