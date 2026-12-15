// build.py로 만든 HTML을 headless Chrome에서 실제 마우스·키 입력(CDP)으로 조작해 확인한다. 데이터 내용과 무관하게 돈다.
// node check_ui.mjs 만든.html 작업폴더   (Node 22 이상, google-chrome 필요. 작업폴더에 프로필·내려받기·화면 사진이 생긴다)
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const [HTML, W] = process.argv.slice(2);
if (!HTML || !W) { console.log('node check_ui.mjs 만든.html 작업폴더'); process.exit(2); }
const url = pathToFileURL(path.resolve(HTML)).href, dl = path.join(W, 'dl');
for (const d of ['prof', 'dl']) fs.rmSync(path.join(W, d), { recursive: true, force: true });
fs.mkdirSync(dl, { recursive: true });
const ch = spawn('google-chrome', ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + path.join(W, 'prof'), '--no-first-run', '--window-size=1400,900', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const ws = await new Promise(r => { let b = ''; ch.stderr.on('data', d => { b += d; const m = b.match(/ws:\/\/\S+/); if (m) r(m[0]); }); });
const pg = (await (await fetch(`http://127.0.0.1:${new URL(ws).port}/json`)).json()).find(t => t.type === 'page');
const c = new WebSocket(pg.webSocketDebuggerUrl); await new Promise(r => c.onopen = r);
let id = 0, dragData = null; const P = new Map(), errs = [];
c.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { P.get(m.id)(m); P.delete(m.id); } else if (m.method === 'Input.dragIntercepted') dragData = m.params.data; else if (m.method === 'Runtime.exceptionThrown') errs.push(m.params.exceptionDetails.exception?.description); };
const send = (method, params = {}) => new Promise((r, j) => { P.set(++id, m => m.error ? j(new Error(method + ' ' + m.error.message)) : r(m.result)); c.send(JSON.stringify({ id, method, params })); });
const ev = async x => { const r = await send('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(x + ' ' + r.exceptionDetails.exception?.description); return r.result.value; };
const sleep = ms => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const ok = (n, a, b) => { const t = JSON.stringify(a) === JSON.stringify(b); t ? pass++ : fail++; console.log(t ? 'PASS' : 'FAIL', n, t ? '' : `got ${JSON.stringify(a)} want ${JSON.stringify(b)}`); };
const I = i => `document.getElementById('${i}')`, U = u => `document.querySelector('[data-unit="${u}"]')`, MB = u => `document.querySelector('[data-member="${u}"]')`, R = n => `document.querySelectorAll('.robot')[${n}]`;
// 화면 좌표로 누른다. 그 자리를 다른 요소가 덮고 있으면 실패
const click = async sel => {
  const p = await ev(`(()=>{const e=${sel};if(!e)return 'none';e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;return e.contains(document.elementFromPoint(x,y))?{x,y}:'covered'})()`);
  if (typeof p === 'string') throw new Error(sel + ' ' + p);
  for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, ...p, button: 'left', clickCount: 1 });
  await sleep(40);
};
const type = async t => { await send('Input.insertText', { text: t }); await sleep(30); };
const key = async (k, code) => { for (const t of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type: t, key: k, code: k === ' ' ? 'Space' : k, windowsVirtualKeyCode: code, ...(t === 'keyDown' && k === 'Enter' ? { text: '\r' } : {}), ...(t === 'keyDown' && k === ' ' ? { text: ' ' } : {}) }); await sleep(60); };
const name = async t => { await click(I('bind')); await type(t); await key('Enter', 13); };
const at = async sel => { const p = await ev(`(()=>{const e=${sel};if(!e)return null;e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=Math.min(r.y+Math.min(r.height/2,40),innerHeight-5);return {x,y,hit:e.contains(document.elementFromPoint(x,y))}})()`); if (!p || !p.hit) throw new Error('끌기 좌표 ' + sel); return { x: p.x, y: p.y }; };
// 실제 마우스로 끌기: 누르고 움직여 브라우저가 드래그를 시작하게 한 뒤 to에 놓는다
const drag = async (from, to) => {
  dragData = null; await send('Input.setInterceptDrags', { enabled: true }); const a = await at(from), b = await at(to);
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', ...a, button: 'left', clickCount: 1 });
  for (const k of [4, 10, 20]) await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: a.x + k, y: a.y + k / 4, button: 'left', buttons: 1 });
  await sleep(100); if (!dragData) throw new Error('드래그 시작 안 됨 ' + from);
  for (const t of ['dragEnter', 'dragOver']) await send('Input.dispatchDragEvent', { type: t, ...b, data: dragData });
  await sleep(60); await send('Input.dispatchDragEvent', { type: 'drop', ...b, data: dragData });
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', ...b, button: 'left', clickCount: 1 }); await sleep(80);
  await send('Input.setInterceptDrags', { enabled: false });
};
const msg = () => ev(`${I('msg')}.hidden?'':${I('msg')}.textContent`);
const names = () => ev(`[...document.querySelectorAll('.robot input')].map(i=>i.value)`), mem = n => ev(`[...(${R(n)}?.querySelectorAll('.member')??[])].map(e=>e.dataset.member)`);
const sel = () => ev(`[...document.querySelectorAll('[aria-pressed=true]')].map(e=>e.dataset.unit)`);
const used = () => ev(`assigned().size`);
const go = async () => { await send('Page.navigate', { url }); await sleep(700); };
const big = h => send('Emulation.setDeviceMetricsOverride', { width: 1400, height: h, deviceScaleFactor: 1, mobile: false });
const shot = async n => fs.writeFileSync(path.join(W, n), Buffer.from((await send('Page.captureScreenshot')).data, 'base64'));
const csv = async () => { for (const f of fs.readdirSync(dl)) fs.rmSync(path.join(dl, f)); await click(I('csv')); await sleep(600); const f = fs.readdirSync(dl); if (f.length !== 1) throw new Error('CSV ' + f.length); return fs.readFileSync(path.join(dl, f[0]), 'utf8'); };
const parse = t => t.replace(/^﻿/, '').trim().split('\r\n').map(l => l ? l.slice(1, -1).split('","') : []);
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: dl });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });
  await go(); await ev(`localStorage.removeItem(KEY)`); await go();
  const D = await ev(`({total: TOTAL, blank: BLANK_TOTAL, solid: [...units.keys()].filter(u=>!isBlank(u)), blanks: [...units.keys()].filter(isBlank), hist: ITEMS.filter(i=>i.history).map(i=>i.no), title: ITEMS[0].fields[DATA.card.title], cats: DATA.categories})`);
  console.log(`항목 수량 ${D.total}개, 수량 미기입 ${D.blank}종, 분류 ${D.cats.length}개, 이력 ${D.hist.length}종`);
  if (D.solid.length < 5) throw new Error('수량 있는 낱개가 5개 이상이어야 이 검사를 돌릴 수 있다');
  const [a1, a2, a3, b1, b2] = D.solid;
  ok('처음: 경고 없음, 묶음 0', [await msg(), await used(), await ev(`${I('bind')}.disabled`)], ['', 0, true]);
  await click(U(a1)); await click(U(a2));
  await click(I('bind')); await key('Enter', 13); ok('빈 이름 거부', [await ev(`nameDialog.open`), await ev(`nameError.textContent`)], [true, '이름이 비어 있습니다.']);
  await key('Escape', 27); ok('Esc 취소: 선택 유지', [await ev(`nameDialog.open`), (await sel()).length], [false, 2]);
  await name('A'); ok('묶기', [await names(), await mem(0), await sel()], [['A'], [a1, a2], []]);
  await click(U(b1)); await click(I('bind')); await type('A'); await key('Enter', 13); ok('이름 중복 거부', await ev(`nameError.textContent`), '"A" 이름이 이미 있습니다.');
  await ev(`nameInput.select()`); await type('B'); await key('Enter', 13); ok('두 번째 묶음', [await names(), await mem(1)], [['A', 'B'], [b1]]);
  await go(); ok('새로고침 뒤 유지', [await names(), await used()], [['A', 'B'], 3]);
  await big(2600); await sleep(100);
  await drag(MB(a2), R(1)); ok('묶음 사이 끌기', [await mem(0), (await mem(1)).includes(a2)], [[a1], true]);
  await drag(U(a3), R(1)); ok('왼쪽 한 장 끌기', (await mem(1)).includes(a3), true);
  await click(U(b2)); await click(I('undo')); await click(I('undo'));
  ok('되돌리기 2번', [await mem(0), await mem(1)], [[a1, a2], [b1]]);
  await drag(U(b2), R(0)); ok('선택한 카드 끌기', [(await mem(0)).includes(b2), await sel()], [true, []]);
  if (D.blanks.length) { await drag(U(D.blanks[0]), R(0)); ok('수량 미기입 끌기', (await mem(0)).includes(D.blanks[0]), true); }
  await drag(MB(b1), R(0)); ok('마지막 한 장을 옮기면 빈 묶음 사라짐', await names(), ['A']);
  await click(`${R(0)}.querySelector('[data-variant=danger]')`); ok('전체 풀기', [await names(), await used()], [[], 0]); await click(I('undo'));
  await send('Emulation.clearDeviceMetricsOverride'); await sleep(100);
  const rows = parse(await csv()), n = rows[1].length, subs = rows.filter(r => r[0]?.startsWith('소계'));
  ok('CSV 소계 합 = 전체 합계 = 원본', [subs.reduce((s, r) => s + +r[n - 1], 0), rows.at(-1)[0], +rows.at(-1)[n - 1]], [D.total, '전체 합계', D.total]);
  ok('CSV 첫 표는 묶음', rows[0], ['[묶음] A']);
  await ev(`search.value=${JSON.stringify(D.title)};search.oninput()`); ok('검색', await ev(`document.querySelectorAll('[data-unit],.member.hit').length>0`), true);
  await ev(`search.value='';search.oninput()`);
  await ev(`${U(a3)}.focus()`); await key('Enter', 13); const k1 = await sel(); await key(' ', 32); ok('키보드 선택/해제', [k1, await sel()], [[a3], []]);
  if (D.hist.length) {
    await click(`document.querySelector('[data-history="${D.hist[0]}"]')`);
    ok('이력 창', [await ev(`histDialog.open`), await ev(`histTitle.textContent.length>0`), await sel()], [true, true, []]);
    await key('Escape', 27);
  }
  await ev(`Storage.prototype._s=Storage.prototype.setItem,Storage.prototype.setItem=()=>{throw new Error('quota')},0`);
  const u0 = await used(); await click(U(a3)); await name('실패');
  ok('저장 실패 시 취소+경고', [await used(), (await msg()).includes('저장하지 못해')], [u0, true]);
  await ev(`Storage.prototype.setItem=Storage.prototype._s,0`); await name('성공'); ok('복구 뒤 묶임', [await msg(), await used()], ['', u0 + 1]);
  await ev(`localStorage.setItem(KEY,'[{"id":"x","name":"x","units":["${a1}","${a1}"]}]')`); await go();
  ok('깨진 저장: 경고, 원본 보존', [await used(), (await msg()).includes('읽지 못해'), await ev(`localStorage.getItem(KEY+':broken')!==null`)], [0, true, true]);
  await ev(`localStorage.removeItem(KEY+':broken');localStorage.removeItem(KEY)`); await go();
  await ev(`document.querySelectorAll('[data-unit]').forEach(b=>b.click())`); await name('전부');
  ok('전부 묶기', [await used(), D.total + D.blank], [D.total + D.blank, D.total + D.blank]);
  await click(I('undo')); await click(U(a1)); await click(U(a2)); await name('화면'); await click(U(a3)); await sleep(1700);
  for (const th of ['light', 'dark']) {
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: th }] }); await sleep(100);
    for (const open of D.hist.length ? [false, true] : [false]) {
      if (open) await click(`document.querySelector('[data-history="${D.hist[0]}"]')`);
      const low = await ev(`(()=>{const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true});const rgb=s=>{cv.clearRect(0,0,1,1);cv.fillStyle=s;cv.fillRect(0,0,1,1);return [...cv.getImageData(0,0,1,1).data]};const L=c=>{const f=c.slice(0,3).map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4);return .2126*f[0]+.7152*f[1]+.0722*f[2]};let min=99,w='';const root=histDialog.open?histDialog:document.body;for(const e of root.querySelectorAll('*')){if(e.disabled||!e.checkVisibility()||!(e.tagName==='INPUT'||[...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())))continue;let p=e,bg;while(p&&(bg=rgb(getComputedStyle(p).backgroundColor))[3]===0)p=p.parentElement;const a=L(rgb(getComputedStyle(e).color)),b=L(bg),r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);if(r<min){min=r;w=e.className+' '+e.textContent.slice(0,20)}}return [min,w]})()`);
      ok(`${th} ${open ? '이력 창' : '화면'} 글자 대비 4.5 이상 (가장 낮은 곳: ${low[1]} ${low[0].toFixed(2)})`, low[0] >= 4.5, true);
      if (open) { await shot(th + '-이력.png'); await key('Escape', 27); }
    }
    await shot(th + '.png');
  }
  await send('Emulation.setDeviceMetricsOverride', { width: 420, height: 800, deviceScaleFactor: 1, mobile: false }); await sleep(100);
  ok('좁은 화면 가로 넘침 없음', await ev(`document.documentElement.scrollWidth<=innerWidth`), true);
  await ev(`localStorage.removeItem(KEY)`);
  ok('JS 예외 없음', errs, []);
} catch (e) { fail++; console.log('ERROR', e.message); }
console.log({ pass, fail, screenshots: W });
c.close(); ch.kill();
process.exit(fail ? 1 : 0);
