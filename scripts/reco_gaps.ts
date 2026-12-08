// Which Box #1 functions the rules leave EMPTY, for which customer profiles, and
// why the catalogue's products of that type are refused. Read-only analysis.
//
//   deno run --env-file --allow-env --allow-read --allow-write scripts/reco_gaps.ts [profiles=20000] [extra_products.json]
//
// extra_products.json: candidate rows (same columns as catalog.json) added on top
// of the catalogue, to test whether they fill the gaps.
// Writes data/reco/gaps.csv (or gaps_with_candidates.csv when extras are given) (one row per empty function × profile combination).

// The app's folder comes from APP_DIR in .env (relative to this project folder).
const APP_DIR = Deno.env.get('APP_DIR');
if (!APP_DIR) throw new Error('Set APP_DIR in .env to the app folder (see README).');
const RULES = new URL(`${APP_DIR.replace(/\/$/, '')}/supabase/functions/_shared/cycle1/`, new URL('..', import.meta.url));
// deno-lint-ignore no-explicit-any
type CatalogProduct = any;
const {
  AGE_OPTIONS, buildCycle1Report, CYCLE_OPTIONS, GOAL_OPTIONS, normaliseAnswers, SLEEP_OPTIONS,
  STRESS_OPTIONS, WATER_OPTIONS, matchProducts, safetyReason, hasClass,
} = await import(new URL('index.ts', RULES).href);

const ROOT = new URL('..', import.meta.url).pathname;
const N = Number(Deno.args[0] ?? 20000);
const EXTRA = Deno.args[1];
const catalog: CatalogProduct[] = [
  ...JSON.parse(await Deno.readTextFile(`${ROOT}data/reco/catalog.json`)),
  ...(EXTRA ? JSON.parse(await Deno.readTextFile(EXTRA)) : []),
];
const fills = new Map<string, number>();
let seed = 5;
const rnd = () => {
  seed = (seed + 0x6D2B79F5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const int = (n: number) => Math.floor(rnd() * n);
const pick = <T>(xs: readonly T[]) => xs[int(xs.length)];

function answers() {
  let concerns: number[];
  if (rnd() < 0.05) concerns = [9];
  else { const pool = [0, 1, 2, 3, 4, 5, 6, 7, 8]; concerns = []; const k = 1 + int(3); while (concerns.length < k) concerns.push(pool.splice(int(pool.length), 1)[0]); }
  const cleansing = rnd() < 0.4 ? [0] : [...new Set([1 + int(4), ...(rnd() < 0.4 ? [1 + int(4)] : [])])];
  return normaliseAnswers({
    skinType: int(5), midday: int(4), concerns, reacts: int(4), morning: int(4), cleansing,
    breakoutType: concerns.includes(0) ? int(5) : null, breakoutFrequency: concerns.includes(0) ? int(4) : null,
    spfHabit: rnd() < 0.1 ? null : int(4), ageRange: pick(AGE_OPTIONS), sleepHours: pick(SLEEP_OPTIONS),
    stressLevel: pick(STRESS_OPTIONS), waterIntake: pick(WATER_OPTIONS), cycleReaction: pick(CYCLE_OPTIONS), skinGoal: pick(GOAL_OPTIONS),
  });
}

// Product types each function accepts (copy of matcher.ts typesFor for the gentle daily slots).
const TYPES: Record<string, string[]> = {
  'Gel cleanser': ['gel cleanser', 'foam cleanser'], 'Cream cleanser': ['cream cleanser'],
  'Cleansing oil': ['cleansing oil', 'cleansing balm'], 'Cleansing balm': ['cleansing balm', 'cleansing milk', 'cleansing oil'],
  'Cleansing milk': ['cleansing milk', 'micellar water', 'cleansing water'],
};

type Agg = { fn: string; profile: string; n: number; reasons: Map<string, number> };
const agg = new Map<string, Agg>();
let slots = 0, empty = 0, profiles = 0;

for (let i = 0; i < N; i++) {
  const r = buildCycle1Report(answers(), { locale: 'en', now: new Date('2026-12-01T09:00:00Z') });
  const p = r.profile;
  profiles++;
  const plan = matchProducts(p, r.program, catalog.filter((x) => x.in_stock !== false));
  const box1 = plan.boxes.find((b) => b.box === 1)!;
  for (const it of box1.items) {
    slots++;
    if (it.product && EXTRA && it.product.id.startsWith('candidate-')) fills.set(`${it.fn} ← ${it.product.brand} ${it.product.name}`, (fills.get(`${it.fn} ← ${it.product.brand} ${it.product.name}`) ?? 0) + 1);
    if (it.product) continue;
    empty++;
    const congested = p.breakoutTrigger || p.concerns.some((c) => c.id === 0 || c.id === 1);
    const prof = [
      `${p.skinType} skin`,
      `sensitivity ${p.sensitivity}`,
      `barrier ${p.barrier}`,
      `hydration ${p.hydration}`,
      congested ? 'breakout/pore-prone' : 'not breakout-prone',
      p.severe ? 'dermatologist-first' : '',
    ].filter(Boolean).join(' · ');
    const k = `${it.fn}|${prof}`;
    const a = agg.get(k) ?? { fn: it.fn, profile: prof, n: 0, reasons: new Map() };
    a.n++;
    const types = TYPES[it.fn];
    if (types && a.n === 1) {
      for (const prod of catalog.filter((x) => types.includes((x.product_type ?? '').toLowerCase()))) {
        const why = safetyReason(prod, p) ?? (hasClass(prod.key_ingredients, ['acid', 'retinoid']) ? 'has exfoliating acid/retinoid (not allowed in a daily basic)' : 'taken by another slot / other rule');
        a.reasons.set(why, (a.reasons.get(why) ?? 0) + 1);
      }
    }
    agg.set(k, a);
  }
}

const rows = [...agg.values()].sort((a, b) => b.n - a.n);
const byFn = new Map<string, number>();
for (const r of rows) byFn.set(r.fn, (byFn.get(r.fn) ?? 0) + r.n);
console.log(`profiles ${profiles} · Box #1 slots ${slots} · empty ${empty} (${(100 * empty / slots).toFixed(1)}%)\n`);
console.log('Empty by function:');
for (const [fn, n] of [...byFn].sort((a, b) => b[1] - a[1])) console.log(`  ${fn.padEnd(24)} ${n}  (${(100 * n / empty).toFixed(1)}% of empty slots)`);
console.log('\nTop combinations:');
for (const r of rows.slice(0, 25)) {
  console.log(`  ${String(r.n).padStart(5)}  ${r.fn} — ${r.profile}`);
  if (r.reasons.size) console.log('         why the existing products fail: ' + [...r.reasons].map(([w, n]) => `${n}× ${w}`).join('; '));
}
const csv = ['function,customer_profile,profiles_affected,share_of_profiles,why_existing_products_fail',
  ...rows.map((r) => [r.fn, r.profile, r.n, (100 * r.n / profiles).toFixed(2) + '%',
    [...r.reasons].map(([w, n]) => `${n}x ${w}`).join('; ')].map((x) => `"${String(x).replace(/"/g, '""')}"`).join(','))];
const out = EXTRA ? 'gaps_with_candidates.csv' : 'gaps.csv';
await Deno.writeTextFile(`${ROOT}data/reco/${out}`, csv.join('\n') + '\n');
console.log(`\n${rows.length} combinations → data/reco/${out}`);
if (EXTRA) {
  console.log('\nBox #1 slots filled by candidates:');
  for (const [k, n] of [...fills].sort((a, b) => b[1] - a[1])) console.log(`  ${String(n).padStart(5)}  ${k}`);
}
