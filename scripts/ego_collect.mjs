// Run via ego-browser nodejs after reading its current skill guide.
const fs = await import('node:fs/promises');
const cfg = JSON.parse(await fs.readFile(globalThis.CREATOR_CONFIG, 'utf8'));
if (!cfg.space_name || !cfg.output || !/^https:\/\/(www\.)?youtube\.com\//.test(cfg.url)) throw Error('Invalid configuration');
const spaces = await listTaskSpaces();
const existing = spaces.find(x => x.name === cfg.space_name);
if (existing && ['user','agentDelegatedToUser'].includes(existing.ownership)) throw Error('Space belongs to user; resume manually only after user returns control');
const task = existing ? await useTaskSpace(cfg.space_name) : await createTaskSpace(cfg.space_name);
const page = task.page('p1');
if (await page.url() !== cfg.url) {
  try { await page.goto(cfg.url); } catch (error) {
    if (!String(error).includes('PageNavigationTimeoutError')) throw error;
    console.log('Navigation load timed out; inspecting committed DOM without re-navigation');
  }
}
console.log(await page.snapshot());
const videos = new Map();
let unchanged = 0;
for (let i = 0; i <= Math.min(cfg.max_scrolls ?? 8, 30); i++) {
  const rows = await page.evaluate(() => [...document.querySelectorAll('a[href*="/watch?v="], a[href*="/shorts/"]')].map(a => ({
    url: a.href, title: a.getAttribute('title') || a.textContent.trim(),
    card_text: a.closest('ytd-rich-item-renderer,ytd-grid-video-renderer,ytd-video-renderer')?.innerText || ''
  })).filter(x => x.title));
  const before = videos.size;
  for (const row of rows) {
    const u = new URL(row.url); const id = u.searchParams.get('v') || u.pathname.split('/shorts/')[1];
    if (/^[\w-]{11}$/.test(id)) videos.set(id, {...row,id,format:u.pathname.includes('/shorts/')?'short':'unknown'});
  }
  if (videos.size === before) unchanged++; else unchanged = 0;
  if (unchanged >= 2) break;
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  try { await page.waitForFunction(n => document.querySelectorAll('a[href*="/watch?v="], a[href*="/shorts/"]').length > n, rows.length, {timeout:3000}); } catch {}
}
if (!videos.size) throw Error('No video cards; inspect page for loading, consent or login before retrying');
await fs.mkdir((await import('node:path')).dirname(cfg.output), {recursive:true});
await fs.writeFile(cfg.output,JSON.stringify({platform:'youtube',observed_at:new Date().toISOString(),coverage:'Observed channel tab DOM with bounded scrolling; not full-channel coverage',videos:[...videos.values()]},null,2),'utf8');
console.log({saved:cfg.output,count:videos.size,space:cfg.space_name});
// Research may continue in this space. Caller finishes it in a fresh round when the goal is done.
