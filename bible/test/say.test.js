// 세 언어 전체 본문을 '읽는 소리'로 바꿔 보고, 빠지거나 너무 긴 토막이 없는지 확인
const S = require('../say.js'), fs = require('fs'), path = require('path');
const NOTE = /^\s*\(?\s*(없\s*음|상\s*동|(앞|윗|뒷|\d+)\s*절(과|에|의)?.*(같음|동일|상동|있음))\s*\.?\s*\)?\s*$/;
const only = s => s.toLowerCase().normalize('NFC').replace(/[^가-힣a-zà-ÿ0-9]/g, '');
let bad = 0, fixed = {};
for (const [l, max] of [['ko', 55], ['en', 140], ['es', 140]]) {
  const B = JSON.parse(fs.readFileSync(path.join(__dirname, '../data', l + '.json'))).books; let n = 0, parts = 0, long = 0, lost = 0;
  B.forEach((bk, b) => bk.forEach((ch, c) => ch.forEach((t, v) => {
    if (!t || NOTE.test(t)) return; n++;
    const q = S.chunks(t, l), j = only(q.join('')), o = only(t); parts += q.length;
    if (!q.length || q.some(x => x.length > max + 1)) { long++; if (long < 5) console.log('길이', l, b, c + 1, v + 1, q.map(x => x.length)); }
    if (j !== o) { if (l === 'en') { lost++; if (lost < 5) console.log('다름', l, b, c + 1, v + 1, t.slice(0, 90), '→', q.join(' | ').slice(0, 90)); }
      else { let i = 0; while (j[i] === o[i]) i++; const k = o.slice(Math.max(0, i - 3), i + 4) + '→' + j.slice(Math.max(0, i - 3), i + 4); (fixed[l] = fixed[l] || {})[k] = (fixed[l][k] || 0) + 1; if (j.length < o.length - 1) { lost++; console.log('빠짐', l, b, c + 1, v + 1, t.slice(0, 80)); } } }
  })));
  bad += long + lost; console.log(l, n, '절 →', parts, '토막 · 너무 긴 토막', long, '· 빠진 말', lost);
}
if (process.argv[2] === '-v') for (const l in fixed) { console.log('\n읽는 소리를 다듬은 곳', l); Object.entries(fixed[l]).sort((a, b) => b[1] - a[1]).slice(0, 70).forEach(x => console.log('  ', x[0], x[1])); }
process.exit(bad ? 1 : 0);
