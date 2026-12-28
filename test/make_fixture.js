// 점검용 가짜 본문 (화면·읽기 순서만 확인하는 용도, 앱에는 들어가지 않음)
const { BOOKS } = require('../books.js'), fs = require('fs'), out = process.argv[2];
const real = { MAT: { 1: 25, 2: 23, 3: 17, 4: 25, 5: 48, 17: 27 }, PSA: { 23: 6, 119: 176, 117: 2 }, JHN: { 3: 36 }, GEN: { 1: 31 }, JUD: { 1: 25 }, MAL: { 4: 6 }, REV: { 22: 21 } };
const W = { ko: ['여호와께서', '말씀하시되', '백성들아', '너희는', '두려워하지', '말라', '내가', '너희와', '함께', '하리라', '하시니', '그들이', '듣고', '기뻐하며', '돌아가니라'], en: ['And', 'the', 'people', 'heard', 'the', 'voice', 'of', 'the', 'LORD,', 'and', 'they', 'were', 'glad', 'together.'], es: ['Y', 'el', 'pueblo', 'oyó', 'la', 'voz', 'de', 'Jehová,', 'y', 'fué', 'grande', 'su', 'alegría.'] };
for (const l of ['ko', 'en', 'es']) {
  const books = BOOKS.map(b => Array.from({ length: b.n }, (_, c) => Array.from({ length: (real[b.id] || {})[c + 1] || 6 + (b.i * 7 + c * 5) % 25 }, (_, v) => {
    if (b.id === 'MAT' && c === 16 && v === 20) return l === 'ko' ? '(없음)' : l === 'en' ? '' : 'Mas este linaje no sale sino por oración y ayuno.';
    if (b.id === 'PSA' && c === 22 && v === 0 && l === 'ko') return '(다윗의 시) 여호와는 나의 목자시니 내가 부족함이 없으리로다';
    if (b.id === 'JHN' && c === 2 && v === 15 && l === 'en') return 'For God so loved the world that He gave His one and only Son.';
    const n = 4 + (b.i + c * 3 + v * 7) % 22; return Array.from({ length: n }, (_, i) => W[l][(i + v) % W[l].length]).join(' ');
  })));
  fs.writeFileSync(`${out}/${l}.json`, JSON.stringify({ name: l, books }));
}
