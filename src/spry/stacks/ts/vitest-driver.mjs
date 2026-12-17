// spry's vitest driver (CH-165), written by spry from the tool itself: edit the tool, not this file.
// One long-lived vitest in this folder, driven by spry: one JSON request a line on stdin, each answered
// by one line on stdout, `@@spry@@ ` and a JSON object; every other line is the tests' own output. The
// arguments after the driver are the runner's own flags (`--config vitest.integration.config.ts`),
// read as `vitest run` reads them.
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const PREFIX = '@@spry@@ ';
const POOLS = ['forks', 'threads', 'vmThreads', 'vmForks'];
const INSTRUMENTS = ['.ts', '.tsx', '.js', '.jsx', '.mts', '.cts', '.mjs', '.cjs'];
const cwd = process.cwd();
// a newline first, so test output with none of its own cannot run into a reply
const say = (reply) => process.stdout.write('\n' + PREFIX + JSON.stringify(reply) + '\n');
const real = (f) => { try { return fs.realpathSync(f); } catch { return path.resolve(f); } };
const text = (e) => String((e && (e.message || e.stack)) || e);
process.on('unhandledRejection', (e) => process.stderr.write(`spry driver: ${(e && e.stack) || e}\n`));
let vitest = null;
let profiler = null;          // with `fresh_by_run`: precise coverage of this process, from before vitest starts
const unranSeen = new Map();  // file → lines never run here, as of the last `fresh`
let coverDir = null;          // with `include` (the map): where each `cover` writes its lcov

// The inspector's callback API, as a promise: `node:inspector/promises` is newer than some Node 18s.
async function inspect() {
  const inspector = await import('node:inspector');
  const session = new inspector.Session();
  session.connect();
  const post = (method, params) => new Promise((resolve, reject) =>
    session.post(method, params || {}, (err, result) => (err ? reject(err) : resolve(result))));
  await post('Profiler.enable');
  await post('Profiler.startPreciseCoverage', { callCount: true, detailed: true });
  return post;
}

async function start(msg) {
  if (msg.protocol !== 1) return { refused: `protocol ${msg.protocol}; this driver speaks 1` };
  if (msg.fresh_by_run) {
    try { profiler = await inspect(); } catch { profiler = null; }  // no profiler: every fresh file counts as run
  }
  const req = createRequire(path.join(cwd, 'package.json'));
  let pkgPath;
  try { pkgPath = req.resolve('vitest/package.json'); } catch { return { refused: `vitest is not installed in ${cwd}` }; }
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
  const major = Number(String(pkg.version).split('.')[0]);
  if (!(major >= 4)) return { refused: `vitest ${pkg.version}: a warm runner needs 4 or later` };
  let entry;
  try { entry = req.resolve('vitest/node'); } catch { entry = path.join(path.dirname(pkgPath), 'dist', 'node.js'); }
  const api = await import(pathToFileURL(entry).href);
  if (typeof api.createVitest !== 'function' || typeof api.parseCLI !== 'function') {
    return { refused: `vitest ${pkg.version} has no createVitest or parseCLI` };
  }
  const parsed = api.parseCLI(['vitest', 'run', ...process.argv.slice(2)]).options;
  delete parsed['--'];
  delete parsed.color;
  // the map: v8 coverage of the plan's sources, fixed for this driver's life — `include` set later is ignored
  const include = (msg.include || []).filter((f) => INSTRUMENTS.includes(path.extname(f).toLowerCase()));
  let covers = false;
  if (include.length && msg.cover_dir) {
    try { req.resolve('@vitest/coverage-v8/package.json'); covers = true; } catch { /* no map: not installed */ }
  }
  coverDir = covers ? msg.cover_dir : null;
  const options = {
    // isolated whatever a project sets (CH-220): a root option overrides every project's own `isolate`, so a
    // package on `isolate: false` stays warm, and no control sees the last file's modules
    ...parsed, run: true, watch: false, reporters: [], root: cwd, passWithNoTests: true, isolate: true,
    coverage: covers
      ? { enabled: true, provider: 'v8', reporter: ['lcov'], reportsDirectory: coverDir, reportOnFailure: true,
          allowExternal: true, clean: true, thresholds: {}, include: include.map((f) => path.relative(cwd, f)) }
      : { ...(parsed.coverage || {}), enabled: false },
  };
  // vitest 4 takes the mode first; 5 deprecates that form
  vitest = major >= 5 ? await api.createVitest(options, {}, {}) : await api.createVitest('test', options, {}, {});
  for (const name of ['invalidateFile', 'runTestFiles', 'setGlobalTestNamePattern', 'resetGlobalTestNamePattern']) {
    if (typeof vitest[name] !== 'function') return { refused: `vitest ${pkg.version} has no ${name}` };
  }
  for (const p of projects()) {
    const c = p.config || {};
    const where = p.name ? ` in project ${p.name}` : '';
    // still false after the override above: the vm pools always are
    if (c.isolate === false) return { refused: `isolate: false${where} — a test file would see the last one's modules` };
    if (c.browser && c.browser.enabled) return { refused: `browser mode${where}` };
    if (c.pool && !POOLS.includes(c.pool)) return { refused: `the ${c.pool} pool${where}` };
  }
  if (typeof vitest.standalone === 'function') await vitest.standalone();
  if (covers && typeof vitest.disableCoverage !== 'function') {
    return { refused: `vitest ${pkg.version} has no disableCoverage` };
  }
  return { hello: 1, runner: `vitest ${pkg.version}`, ops: covers ? ['run', 'fresh', 'cover', 'nocover'] : ['run', 'fresh'],
           instruments: INSTRUMENTS, breaker: null,
           fresh_by_run: Boolean(profiler) };
}

function projects() {
  return vitest.projects && vitest.projects.length ? vitest.projects : [vitest];
}

function servers() {
  const out = new Set();
  for (const p of [vitest, ...projects()]) {
    try { if (p.vite) out.add(p.vite); } catch { /* not created */ }
  }
  return out;
}

// How many modules the driver holds for this file: 0 means invalidating it did nothing.
function matched(file) {
  let n = 0;
  for (const server of servers()) {
    const envs = server.environments ? Object.values(server.environments) : [{ moduleGraph: server.moduleGraph }];
    for (const env of envs) {
      const found = env && env.moduleGraph && env.moduleGraph.getModulesByFile ? env.moduleGraph.getModulesByFile(file) : null;
      n += found ? found.size : 0;
    }
  }
  return n;
}

function summarise(result, files) {
  const wanted = new Set(files);
  const seen = new Set();
  let failed = 0, passed = 0, skipped = 0, moduleErrors = 0, suiteFailures = 0;
  let firstFailure = null, firstError = null;
  // a run's result holds every module the session ran before: only the files sent count
  // a file in two vitest projects has a module for each: every one counts
  const counted = new Set();
  for (const mod of result.testModules || []) {
    const id = real(mod.moduleId);
    const project = mod.project && mod.project.name !== undefined ? mod.project.name : '';
    if (!wanted.has(id) || counted.has(`${project}\0${id}`)) continue;
    counted.add(`${project}\0${id}`);
    seen.add(id);
    if (typeof mod.errors !== 'function') throw new Error('this vitest has no TestModule.errors()');
    let failedHere = 0;
    for (const test of mod.children.allTests()) {
      const state = test.result() ? test.result().state : 'pending';
      if (state === 'failed') {
        failed++;
        failedHere++;
        if (!firstFailure) firstFailure = test.fullName;
      } else if (state === 'passed') passed++;
      else skipped++;
    }
    const errors = mod.errors();
    if (errors.length) {
      moduleErrors++;
      if (!firstError) firstError = text(errors[0]);
    } else if (failedHere === 0 && (mod.state() === 'failed' || [...mod.children.allSuites()].some((s) => s.state() === 'failed'))) {
      suiteFailures++;  // a `beforeAll` that threw: no test failed, yet nothing was proven
      if (!firstError) firstError = `${path.basename(id)}: a suite failed`;
    }
  }
  const unhandled = (result.unhandledErrors || []).length;
  if (unhandled && !firstError) firstError = text(result.unhandledErrors[0]);
  return {
    failed, passed, skipped, ran: failed + passed, reported: seen.size, module_errors: moduleErrors,
    suite_failures: suiteFailures, unhandled, first_failure: firstFailure, first_error: firstError,
  };
}

async function run(msg) {
  const files = (msg.files || []).map(real);
  const counts = {};
  for (const f of msg.invalidate || []) {
    counts[f] = matched(f);
    vitest.invalidateFile(f);
  }
  if (msg.pattern) vitest.setGlobalTestNamePattern(new RegExp(msg.pattern));
  else vitest.resetGlobalTestNamePattern();
  const t0 = Date.now();
  let result;
  try {
    result = await vitest.runTestFiles(files);
  } finally {
    vitest.resetGlobalTestNamePattern();
  }
  return { ...summarise(result, files), matched: counts, ms: Date.now() - t0 };
}

// One test file with coverage, every included file listed — one never loaded with no hits.
async function cover(msg) {
  const file = real(msg.file);
  const t0 = Date.now();
  // `true`: vitest then reports every included file, so a file the test never loads shows 0, not nothing
  const result = await vitest.runTestFiles([file], true);
  const lcov = path.join(coverDir, 'lcov.info');
  return { ...summarise(result, [file]), lcov: fs.existsSync(lcov) ? lcov : null, ms: Date.now() - t0 };
}

// The files a run never loads again: what `globalSetup` loaded in this process, and the config.
function fresh() {
  const out = new Set();
  const add = (f) => {
    if (typeof f === 'string' && path.isAbsolute(f) && !f.includes(`${path.sep}node_modules${path.sep}`)) out.add(real(f.split('?')[0]));
  };
  for (const p of [vitest, ...projects()]) {
    let mods = null;
    try { mods = p.runner && p.runner.evaluatedModules; } catch { /* none */ }
    if (mods && mods.fileToModulesMap) for (const f of mods.fileToModulesMap.keys()) add(f);
    else if (mods && mods.idToModuleMap) for (const m of mods.idToModuleMap.values()) add(m && m.file);
    let config = null;
    try { config = p.vite && p.vite.config; } catch { /* none */ }
    if (config) {
      add(config.configFile);
      for (const f of config.configFileDependencies || []) add(path.resolve(config.root || cwd, f));
    }
  }
  return out;
}

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
// A source map's mappings, decoded: [generated line, generated column, source, original line], all from 0.
function segments(mappings) {
  const out = [];
  let src = 0, line = 0, col = 0;
  const lines = mappings.split(';');
  for (let g = 0; g < lines.length; g++) {
    let gcol = 0;
    for (const seg of lines[g].split(',')) {
      if (!seg) continue;
      const v = [];
      let value = 0, shift = 0;
      for (const ch of seg) {
        const d = B64.indexOf(ch);
        if (d < 0) return null;
        value += (d & 31) << shift;
        if (d & 32) shift += 5;
        else { v.push(value & 1 ? -(value >>> 1) : value >>> 1); value = 0; shift = 0; }
      }
      gcol += v[0];
      if (v.length >= 4) { src += v[1]; line += v[2]; col += v[3]; out.push([g, gcol, src, line]); }
    }
  }
  return out;
}

// The module's transformed code, as this process's runner evaluated it.
function evaluatedCode(file) {
  for (const p of [vitest, ...projects()]) {
    let nodes = null;
    try { nodes = p.runner && p.runner.evaluatedModules && p.runner.evaluatedModules.fileToModulesMap.get(file); } catch { /* none */ }
    for (const node of nodes || []) if (node && node.meta && typeof node.meta.code === 'string') return node.meta.code;
  }
  return null;
}

// {file: [lines never run in this process]} for each fresh file whose run can be read: a line counts only
// when the source map gives it a place in the evaluated code and every such place has a count of 0.
// Any file left out counts as run, whole.
async function unran(files) {
  const { result } = await profiler('Profiler.takePreciseCoverage');
  await profiler('Profiler.stopPreciseCoverage').catch(() => {});  // once is enough: the rest of the run unmeasured
  const scripts = new Map();
  for (const s of result) {
    if (!s.url.startsWith('file://')) continue;
    let file;
    try { file = real(fileURLToPath(s.url)); } catch { continue; }
    if (files.has(file)) (scripts.get(file) || scripts.set(file, []).get(file)).push(s);
  }
  await profiler('Debugger.enable');
  const out = {};
  try {
    for (const [file, list] of scripts) {
      const code = evaluatedCode(file);
      const inline = code ? [...code.matchAll(/sourceMappingURL=data:application\/json;(?:charset=[^;,]+;)?base64,([A-Za-z0-9+\/=]+)/g)].pop() : null;
      if (!inline) continue;
      let map;
      try {
        map = JSON.parse(Buffer.from(inline[1], 'base64').toString('utf8'));
      } catch { continue; }
      // one source only: a map that merges several cannot say which of them a line is
      const segs = map && typeof map.mappings === 'string' && (map.sources || []).length === 1 ? segments(map.mappings) : null;
      if (!segs) continue;
      const ran = new Set(), placed = new Set();
      for (const script of list) {
        const { scriptSource } = await profiler('Debugger.getScriptSource', { scriptId: script.scriptId });
        const base = scriptSource.indexOf(code.slice(0, Math.min(code.length, 400)));
        if (base < 0) { placed.clear(); ran.clear(); break; }
        const counts = new Int32Array(scriptSource.length).fill(-1);
        const ranges = script.functions.flatMap((f) => f.ranges).sort((a, b) => (b.endOffset - b.startOffset) - (a.endOffset - a.startOffset));
        for (const r of ranges) counts.fill(r.count, r.startOffset, Math.min(r.endOffset, counts.length));
        const starts = [0];
        for (let i = 0; i < code.length; i++) if (code.charCodeAt(i) === 10) starts.push(i + 1);
        for (const [g, gcol, , line] of segs) {
          if (g >= starts.length) continue;
          const offset = base + starts[g] + gcol;
          placed.add(line + 1);
          if (offset >= counts.length || counts[offset] !== 0) ran.add(line + 1);
        }
      }
      const prior = unranSeen.get(file);
      const lines = [...placed].filter((n) => !ran.has(n) && (!prior || prior.has(n)));
      unranSeen.set(file, new Set(lines));
      out[file] = lines.sort((a, b) => a - b);
    }
  } finally {
    await profiler('Debugger.disable').catch(() => {});
  }
  return out;
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
for await (const line of rl) {
  if (!line.trim()) continue;
  let msg;
  try { msg = JSON.parse(line); } catch { say({ error: 'a request that is not JSON' }); continue; }
  if (msg.op === 'quit') break;
  try {
    if (msg.op === 'start') {
      const hello = await start(msg);
      if (hello.refused && vitest) {
        await vitest.close().catch(() => {});
        vitest = null;
      }
      say(hello);
    } else if (!vitest) say({ error: 'not started' });
    else if (msg.op === 'run') say(await run(msg));
    else if (msg.op === 'cover' && coverDir) say(await cover(msg));
    else if (msg.op === 'nocover' && coverDir) {
      await vitest.disableCoverage();
      coverDir = null;
      say({ ok: true });
    }
    else if (msg.op === 'fresh') {
      const files = fresh();
      const reply = profiler ? { fresh: [...files], unran: await unran(files) } : { fresh: [...files] };
      profiler = null;  // measured once, after the warm baseline; a later `fresh` says only the files
      say(reply);
    }
    else say({ error: `unknown op ${msg.op}` });
  } catch (e) {
    say({ error: String((e && e.stack) || e) });
  }
}
if (vitest) await vitest.close().catch(() => {});
say({ bye: true });
process.exit(0);
