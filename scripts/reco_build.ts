// Product recommendation — training data made by the app's OWN RULES (no AI teacher).
//
// For random but valid quiz answers, runs exactly the app's code:
//   buildCycle1Report (engine.ts: profile + 12-box programme, uses her goal)
//   matchProducts     (matcher.ts: real product for each Box #1 function)
//   rankShop          (shop.ts: "For you" list with fixed-word reasons)
// and writes  quiz answers  →  recommendation JSON  rows for fine-tuning.
//
// The catalogue is NOT in the model input: the model has to learn the 149
// products (data/reco/catalog.json, exported from migration 041). A catalogue
// change means rebuilding this data and training again.
//
//   deno run --env-file --allow-env --allow-read --allow-write scripts/reco_build.ts [profiles=3000] [seed=11]
//
// Writes data/reco/{train,val,test}.jsonl (Azure OpenAI chat format; test rows
// also keep the rules' answer as "expected" for scripts/reco_eval.py).

// The app's folder comes from APP_DIR in .env (relative to this project folder).
const APP_DIR = Deno.env.get('APP_DIR');
if (!APP_DIR) throw new Error('Set APP_DIR in .env to the app folder (see README).');
const RULES = new URL(`${APP_DIR.replace(/\/$/, '')}/supabase/functions/_shared/cycle1/`, new URL('..', import.meta.url));
// deno-lint-ignore no-explicit-any
type CatalogProduct = any;
const {
  AGE_OPTIONS, BREAKOUT_FREQUENCY_OPTIONS, BREAKOUT_TYPE_OPTIONS, buildCycle1Report, CLEANSING_OPTIONS,
  CONCERN_OPTIONS, CYCLE_OPTIONS, GOAL_OPTIONS, MIDDAY_OPTIONS, MORNING_OPTIONS, normaliseAnswers,
  REACTS_OPTIONS, SKIN_TYPE_OPTIONS, SLEEP_OPTIONS, SPF_HABIT_OPTIONS, STRESS_OPTIONS, WATER_OPTIONS,
  matchProducts,
} = await import(new URL('index.ts', RULES).href);
const { rankShop } = await import(new URL('shop.ts', RULES).href);

const ROOT = new URL('..', import.meta.url).pathname;
const N = Number(Deno.args[0] ?? 3000);
let seed = Number(Deno.args[1] ?? 11);
const catalog: CatalogProduct[] = JSON.parse(await Deno.readTextFile(`${ROOT}data/reco/catalog.json`));
const byId = new Map(catalog.map((p) => [p.id, p]));
const label = (id: string) => { const p = byId.get(id)!; return `${p.brand} ${p.name}`; };

export const SYSTEM = `You are the shop's product recommender. From the customer's skin quiz answers, return her skin profile, her Box #1 products and her "For you" shop list from the shop's catalogue, following the shop's rules. Answer only JSON.`;

// ── Random but valid quiz answers (seeded) ───────────────────────────────────
// mulberry32: integer-exact (a plain LCG in JS floats loses precision and cycles early).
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
  else {
    const pool = [0, 1, 2, 3, 4, 5, 6, 7, 8];
    concerns = [];
    const k = 1 + int(3);
    while (concerns.length < k) concerns.push(pool.splice(int(pool.length), 1)[0]);
  }
  const cleansing = rnd() < 0.4 ? [0] : [...new Set([1 + int(4), ...(rnd() < 0.4 ? [1 + int(4)] : [])])];
  return normaliseAnswers({
    skinType: int(5), midday: int(4), concerns, reacts: int(4), morning: int(4), cleansing,
    breakoutType: concerns.includes(0) ? int(5) : null,
    breakoutFrequency: concerns.includes(0) ? int(4) : null,
    spfHabit: rnd() < 0.1 ? null : int(4),
    ageRange: pick(AGE_OPTIONS), sleepHours: pick(SLEEP_OPTIONS), stressLevel: pick(STRESS_OPTIONS),
    waterIntake: pick(WATER_OPTIONS), cycleReaction: pick(CYCLE_OPTIONS), skinGoal: pick(GOAL_OPTIONS),
  });
}

// The quiz as the customer answered it, in words (this is the model input).
// deno-lint-ignore no-explicit-any
function quizText(a: any): string {
  const opt = (xs: readonly string[], i: number | null | undefined) => (i == null ? '—' : xs[i] ?? '—');
  const lines = [
    `Skin type: ${opt(SKIN_TYPE_OPTIONS, a.skinType)}`,
    `By midday: ${opt(MIDDAY_OPTIONS, a.midday)}`,
    `In the morning: ${opt(MORNING_OPTIONS, a.morning)}`,
    `Concerns (in her order): ${(a.concerns ?? []).map((c: number) => CONCERN_OPTIONS[c]).join(' · ') || '—'}`,
    `Reacts to products: ${opt(REACTS_OPTIONS, a.reacts)}`,
    `Cleansing now: ${(a.cleansing ?? []).map((c: number) => CLEANSING_OPTIONS[c]).join(' · ') || '—'}`,
  ];
  if (a.breakoutType != null) lines.push(`Breakout type: ${opt(BREAKOUT_TYPE_OPTIONS, a.breakoutType)}`);
  if (a.breakoutFrequency != null) lines.push(`Breakout frequency: ${opt(BREAKOUT_FREQUENCY_OPTIONS, a.breakoutFrequency)}`);
  lines.push(
    `SPF habit: ${opt(SPF_HABIT_OPTIONS, a.spfHabit)}`,
    `Age: ${a.ageRange} · Sleep: ${a.sleepHours} · Stress: ${a.stressLevel} · Water: ${a.waterIntake}`,
    `Cycle: ${a.cycleReaction}`,
    `Goal: ${a.skinGoal}`,
  );
  return lines.join('\n');
}

// ── The rules' answer ────────────────────────────────────────────────────────
// deno-lint-ignore no-explicit-any
function rulesAnswer(a: any) {
  const report = buildCycle1Report(a, { locale: 'en', now: new Date('2026-12-01T09:00:00Z') });
  const p = report.profile;
  const inStock = catalog.filter((x) => x.in_stock !== false);
  const plan = matchProducts(p, report.program, inStock);
  const box1 = plan.boxes.find((b) => b.box === 1);
  const shop = rankShop(p, catalog);
  return {
    profile: {
      skin_type: p.skinType, sensitivity: p.sensitivity, oiliness: p.oiliness,
      hydration: p.hydration, barrier: p.barrier,
      concerns: p.concerns.map((c) => c.label), dermatologist_first: p.severe,
    },
    box_1: (box1?.items ?? []).map((i) => ({ function: i.fn, product: i.product ? label(i.product.id) : null })),
    for_you: shop.forYou.map((x) => ({ product: label(x.id), reasons: x.reasons.map((r) => r.text) })),
  };
}

// ── Build ────────────────────────────────────────────────────────────────────
const seen = new Set<string>();
const rows: { quiz: string; answer: ReturnType<typeof rulesAnswer> }[] = [];
let tries = 0;
while (rows.length < N && tries < N * 50) {
  tries++;
  const a = answers();
  const quiz = quizText(a);
  if (seen.has(quiz)) continue;
  seen.add(quiz);
  rows.push({ quiz, answer: rulesAnswer(a) });
}

// Shuffle (seeded), then split.
for (let i = rows.length - 1; i > 0; i--) { const j = int(i + 1); [rows[i], rows[j]] = [rows[j], rows[i]]; }
const nTest = 150, nVal = 150;
const parts: Record<string, typeof rows> = {
  test: rows.slice(0, nTest), val: rows.slice(nTest, nTest + nVal), train: rows.slice(nTest + nVal),
};
await Deno.mkdir(`${ROOT}data/reco`, { recursive: true });
let chars = 0;
for (const [name, rs] of Object.entries(parts)) {
  const lines = rs.map((r, i) => {
    const msg = [
      { role: 'system', content: SYSTEM },
      { role: 'user', content: `QUIZ ANSWERS:\n${r.quiz}` },
    ];
    const out = JSON.stringify(r.answer);
    chars += SYSTEM.length + r.quiz.length + out.length;
    return JSON.stringify(name === 'test'
      ? { id: `t${i}`, messages: msg, expected: r.answer }
      : { messages: [...msg, { role: 'assistant', content: out }] });
  });
  await Deno.writeTextFile(`${ROOT}data/reco/${name}.jsonl`, lines.join('\n') + '\n');
  console.log(`${name.padEnd(5)} ${rs.length}`);
}
console.log(`unique profiles ${rows.length} (tries ${tries}); ~${Math.round(chars / 4 / rows.length)} tokens per row`);
