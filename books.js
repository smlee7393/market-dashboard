/* 성경 66권 — 이름(한국어·영어·스페인어), 줄임말, 장 수, 묶음
   책을 고르는 화면(app.js)과 찾기(ref.js)가 함께 씁니다. */
(function (root) {
  // 묶음: 화면에서 색깔 탭으로 나눠 보여 줌  [구약 0 / 신약 1, 색, 이름 3개]
  var GROUPS = [
    { t: 0, c: '#7a1f2b', ko: '율법서', en: 'Law', es: 'Ley' },
    { t: 0, c: '#1f4e5f', ko: '역사서', en: 'History', es: 'Historia' },
    { t: 0, c: '#56397a', ko: '시가서', en: 'Poetry', es: 'Poesía' },
    { t: 0, c: '#7d430a', ko: '대선지서', en: 'Major Prophets', es: 'Profetas mayores' },
    { t: 0, c: '#2c5a2b', ko: '소선지서', en: 'Minor Prophets', es: 'Profetas menores' },
    { t: 1, c: '#7a1f2b', ko: '복음서', en: 'Gospels', es: 'Evangelios' },
    { t: 1, c: '#1f4e5f', ko: '역사서', en: 'History', es: 'Historia' },
    { t: 1, c: '#56397a', ko: '바울 서신', en: "Paul's Letters", es: 'Cartas de Pablo' },
    { t: 1, c: '#2c5a2b', ko: '일반 서신', en: 'General Letters', es: 'Cartas generales' },
    { t: 1, c: '#7d430a', ko: '예언서', en: 'Prophecy', es: 'Profecía' }
  ];

  // [코드, 장 수, 묶음, 한국어, 한국어 다른 이름, 줄임말, 영어, 영어 다른 이름, 스페인어, 스페인어 다른 이름]
  var R = [
    ['GEN', 50, 0, '창세기', '창세', '창', 'Genesis', 'gen|ge|gn', 'Génesis', 'gen|gn'],
    ['EXO', 40, 0, '출애굽기', '출애굽|탈출기', '출', 'Exodus', 'exod|exo|ex', 'Éxodo', 'exo|ex'],
    ['LEV', 27, 0, '레위기', '레위', '레', 'Leviticus', 'lev|lv', 'Levítico', 'lev|lv'],
    ['NUM', 36, 0, '민수기', '민수', '민', 'Numbers', 'num|nm|nu', 'Números', 'num|nm'],
    ['DEU', 34, 0, '신명기', '신명', '신', 'Deuteronomy', 'deut|deu|dt', 'Deuteronomio', 'deut|dt'],
    ['JOS', 24, 1, '여호수아', '여호수아서|여호수와', '수', 'Joshua', 'josh|jos', 'Josué', 'jos'],
    ['JDG', 21, 1, '사사기', '사사|판관기', '삿', 'Judges', 'judg|jdg|jgs', 'Jueces', 'jue|jc'],
    ['RUT', 4, 1, '룻기', '룻', '룻', 'Ruth', 'rut|ru', 'Rut', 'rt'],
    ['1SA', 31, 1, '사무엘상', '사무엘상서|사무엘기상', '삼상', '1 Samuel', '1 sam|1 sa|1 sm', '1 Samuel', '1 sam|1 s'],
    ['2SA', 24, 1, '사무엘하', '사무엘하서|사무엘기하', '삼하', '2 Samuel', '2 sam|2 sa|2 sm', '2 Samuel', '2 sam|2 s'],
    ['1KI', 22, 1, '열왕기상', '열왕상|열왕기상서', '왕상', '1 Kings', '1 kgs|1 ki|1 king', '1 Reyes', '1 rey|1 re|1 r'],
    ['2KI', 25, 1, '열왕기하', '열왕하|열왕기하서', '왕하', '2 Kings', '2 kgs|2 ki|2 king', '2 Reyes', '2 rey|2 re|2 r'],
    ['1CH', 29, 1, '역대상', '역대기상|역대지상|역대상서', '대상', '1 Chronicles', '1 chron|1 chr|1 ch|1 chronicle', '1 Crónicas', '1 cron|1 cr'],
    ['2CH', 36, 1, '역대하', '역대기하|역대지하|역대하서', '대하', '2 Chronicles', '2 chron|2 chr|2 ch|2 chronicle', '2 Crónicas', '2 cron|2 cr'],
    ['EZR', 10, 1, '에스라', '에스라서|에즈라', '스', 'Ezra', 'ezr', 'Esdras', 'esd'],
    ['NEH', 13, 1, '느헤미야', '느헤미야서|느헤미아', '느', 'Nehemiah', 'neh|ne', 'Nehemías', 'neh|ne'],
    ['EST', 10, 1, '에스더', '에스더서|에스델', '에', 'Esther', 'esth|est', 'Ester', 'est'],
    ['JOB', 42, 2, '욥기', '욥|욥기서', '욥', 'Job', 'jb', 'Job', 'jb'],
    ['PSA', 150, 2, '시편', '시편서', '시', 'Psalms', 'psalm|pss|psa|ps', 'Salmos', 'salmo|sal|sl'],
    ['PRO', 31, 2, '잠언', '잠언서', '잠', 'Proverbs', 'proverb|prov|pro|prv', 'Proverbios', 'proverbio|prov|pr'],
    ['ECC', 12, 2, '전도서', '전도', '전', 'Ecclesiastes', 'eccles|eccl|ecc', 'Eclesiastés', 'ecl|ec'],
    ['SNG', 8, 2, '아가', '아가서', '아', 'Song of Songs', 'song of solomon|songs of solomon|song|sos|sng', 'Cantares', 'cantar de los cantares|cantar|cant|cnt'],
    ['ISA', 66, 3, '이사야', '이사야서|이사아', '사', 'Isaiah', 'isa|is', 'Isaías', 'isa|is'],
    ['JER', 52, 3, '예레미야', '예레미야서|예레미아', '렘', 'Jeremiah', 'jer|je', 'Jeremías', 'jer|jr'],
    ['LAM', 5, 3, '예레미야애가', '애가|예레미야애가서|예레미아애가', '애', 'Lamentations', 'lamentation|lam|la', 'Lamentaciones', 'lam|lm'],
    ['EZK', 48, 3, '에스겔', '에스겔서|에제키엘', '겔', 'Ezekiel', 'ezek|ezk|eze', 'Ezequiel', 'eze|ez'],
    ['DAN', 12, 3, '다니엘', '다니엘서', '단', 'Daniel', 'dan|dn', 'Daniel', 'dan|dn'],
    ['HOS', 14, 4, '호세아', '호세아서', '호', 'Hosea', 'hos', 'Oseas', 'ose|os'],
    ['JOL', 3, 4, '요엘', '요엘서', '욜', 'Joel', 'jol|jl', 'Joel', 'jl'],
    ['AMO', 9, 4, '아모스', '아모스서', '암', 'Amos', 'amo|am', 'Amós', 'am'],
    ['OBA', 1, 4, '오바댜', '오바댜서|오바디야|오바다|오바디아', '옵', 'Obadiah', 'obad|oba|ob', 'Abdías', 'abd|ab'],
    ['JON', 4, 4, '요나', '요나서', '욘', 'Jonah', 'jon', 'Jonás', 'jon'],
    ['MIC', 7, 4, '미가', '미가서|미카', '미', 'Micah', 'mic|mi', 'Miqueas', 'miq|mi'],
    ['NAM', 3, 4, '나훔', '나훔서|나움', '나', 'Nahum', 'nah|na', 'Nahúm', 'nah|na'],
    ['HAB', 3, 4, '하박국', '하박국서|하바꾹', '합', 'Habakkuk', 'hab|hb', 'Habacuc', 'hab'],
    ['ZEP', 3, 4, '스바냐', '스바냐서|스바니야', '습', 'Zephaniah', 'zeph|zep', 'Sofonías', 'sof|so'],
    ['HAG', 2, 4, '학개', '학개서', '학', 'Haggai', 'hag|hg', 'Hageo', 'hag'],
    ['ZEC', 14, 4, '스가랴', '스가랴서|스가랴기', '슥', 'Zechariah', 'zech|zec', 'Zacarías', 'zac|za'],
    ['MAL', 4, 4, '말라기', '말라기서', '말', 'Malachi', 'mal|ml', 'Malaquías', 'mal|ml'],
    ['MAT', 28, 5, '마태복음', '마태|마태복음서|마태오|마태오복음', '마', 'Matthew', 'matt|mat|mt', 'Mateo', 'mat|mt'],
    ['MRK', 16, 5, '마가복음', '마가|마가복음서|마르코|마르코복음', '막', 'Mark', 'mrk|mar|mk', 'Marcos', 'mar|mr|mc'],
    ['LUK', 24, 5, '누가복음', '누가|누가복음서|루가|루카복음', '눅', 'Luke', 'luk|lk', 'Lucas', 'luc|lc'],
    ['JHN', 21, 5, '요한복음', '요한|요한복음서', '요', 'John', 'jhn|joh|jn', 'Juan', 'jua|jn'],
    ['ACT', 28, 6, '사도행전', '행전|사도행전서', '행', 'Acts', 'acts of the apostles|act|ac', 'Hechos', 'hechos de los apostoles|hech|hch'],
    ['ROM', 16, 7, '로마서', '로마', '롬', 'Romans', 'roman|rom|ro|rm', 'Romanos', 'rom|ro'],
    ['1CO', 16, 7, '고린도전서', '고린도전|코린토1서', '고전', '1 Corinthians', '1 corinthian|1 cor|1 co', '1 Corintios', '1 cor|1 co'],
    ['2CO', 13, 7, '고린도후서', '고린도후|코린토2서', '고후', '2 Corinthians', '2 corinthian|2 cor|2 co', '2 Corintios', '2 cor|2 co'],
    ['GAL', 6, 7, '갈라디아서', '갈라디아|갈라티아서', '갈', 'Galatians', 'galatian|gal|ga', 'Gálatas', 'gal|ga'],
    ['EPH', 6, 7, '에베소서', '에베소|에페소서', '엡', 'Ephesians', 'ephesian|eph|ep', 'Efesios', 'efe|ef'],
    ['PHP', 4, 7, '빌립보서', '빌립보|필리피서', '빌', 'Philippians', 'philippian|phil|php', 'Filipenses', 'fil|flp'],
    ['COL', 4, 7, '골로새서', '골로새|골로세서', '골', 'Colossians', 'colossian|col', 'Colosenses', 'col'],
    ['1TH', 5, 7, '데살로니가전서', '데살로니가전|데살로니카전서', '살전', '1 Thessalonians', '1 thessalonian|1 thess|1 thes|1 th', '1 Tesalonicenses', '1 tes|1 ts'],
    ['2TH', 3, 7, '데살로니가후서', '데살로니가후|데살로니카후서', '살후', '2 Thessalonians', '2 thessalonian|2 thess|2 thes|2 th', '2 Tesalonicenses', '2 tes|2 ts'],
    ['1TI', 6, 7, '디모데전서', '디모데전', '딤전', '1 Timothy', '1 tim|1 ti|1 tm', '1 Timoteo', '1 tim|1 ti'],
    ['2TI', 4, 7, '디모데후서', '디모데후', '딤후', '2 Timothy', '2 tim|2 ti|2 tm', '2 Timoteo', '2 tim|2 ti'],
    ['TIT', 3, 7, '디도서', '디도', '딛', 'Titus', 'tit', 'Tito', 'tit'],
    ['PHM', 1, 7, '빌레몬서', '빌레몬', '몬', 'Philemon', 'philem|phlm|phm', 'Filemón', 'flm'],
    ['HEB', 13, 8, '히브리서', '히브리', '히', 'Hebrews', 'hebrew|heb', 'Hebreos', 'heb|he'],
    ['JAS', 5, 8, '야고보서', '야고보', '약', 'James', 'jas|jam|jm', 'Santiago', 'sant|stg'],
    ['1PE', 5, 8, '베드로전서', '베드로전', '벧전', '1 Peter', '1 pet|1 pe|1 pt', '1 Pedro', '1 ped|1 pe|1 p'],
    ['2PE', 3, 8, '베드로후서', '베드로후', '벧후', '2 Peter', '2 pet|2 pe|2 pt', '2 Pedro', '2 ped|2 pe|2 p'],
    ['1JN', 5, 8, '요한일서', '요한1서|요한일|요한첫째서', '요일', '1 John', '1 jhn|1 jn|1 jo', '1 Juan', '1 jua|1 jn'],
    ['2JN', 1, 8, '요한이서', '요한2서|요한이|요한둘째서', '요이', '2 John', '2 jhn|2 jn|2 jo', '2 Juan', '2 jua|2 jn'],
    ['3JN', 1, 8, '요한삼서', '요한3서|요한삼|요한셋째서', '요삼', '3 John', '3 jhn|3 jn|3 jo', '3 Juan', '3 jua|3 jn'],
    ['JUD', 1, 8, '유다서', '유다', '유', 'Jude', 'jud', 'Judas', 'jud'],
    ['REV', 22, 9, '요한계시록', '계시록|요한묵시록|묵시록|계시', '계', 'Revelation', 'revelations|rev|re|apocalypse', 'Apocalipsis', 'apoc|ap|revelacion']
  ];

  var BOOKS = R.map(function (r, i) {
    return {
      i: i, id: r[0], n: r[1], g: r[2], t: GROUPS[r[2]].t,
      ko: r[3], koAlt: r[4].split('|'), abbr: r[5],
      en: r[6], enAlt: r[7].split('|'),
      es: r[8], esAlt: r[9].split('|')
    };
  });

  root.BIBLE_GROUPS = GROUPS;
  root.BIBLE_BOOKS = BOOKS;
  if (typeof module !== 'undefined' && module.exports) module.exports = { GROUPS: GROUPS, BOOKS: BOOKS };
})(typeof window !== 'undefined' ? window : globalThis);
