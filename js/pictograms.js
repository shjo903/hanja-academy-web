/* 한자끝판왕 · 자원 그림(SVG)
   기본자가 원래 어떤 모양에서 왔는지 손으로 그린 간단한 선화.
   viewBox 0 0 100 100, 선은 currentColor(색은 CSS에서). 글자를 외우기 전에 '그림 → 글자'를 잇는 용도다. */
window.HANJA_PICTO = {
  one: '<path d="M24 52h52"/>',
  two: '<path d="M30 40h40"/><path d="M22 62h56"/>',
  three: '<path d="M32 34h36"/><path d="M24 52h52"/><path d="M20 70h60"/>',
  sun: '<circle cx="50" cy="50" r="30"/><circle cx="50" cy="50" r="6" fill="currentColor" stroke="none"/>',
  moon: '<path d="M64 17a35 35 0 1 0 0 66 29 29 0 1 1 0-66z"/>',
  water: '<path d="M50 12c-8 14-8 18 0 26s8 12 0 26-8 12 0 24"/><path d="M30 30c-5 8-5 11 0 16"/><path d="M70 30c5 8 5 11 0 16"/><path d="M30 70c-5 6-5 9 0 12"/><path d="M70 70c5 6 5 9 0 12"/>',
  fire: '<path d="M50 12c10 18 22 26 22 44a22 22 0 0 1-44 0c0-10 5-16 10-24 3 6 6 8 8 6 2-8-2-16 4-26z"/><path d="M50 62c4 6 4 14-2 18"/>',
  tree: '<path d="M50 88V18"/><path d="M50 46 28 28"/><path d="M50 46 72 28"/><path d="M50 62 32 50"/><path d="M50 62 68 50"/><path d="M50 88 34 96"/><path d="M50 88 66 96"/>',
  gold: '<path d="M18 74h64"/><path d="M34 74l-6 16"/><path d="M66 74l6 16"/><circle cx="44" cy="60" r="7"/><circle cx="58" cy="64" r="5"/><path d="M38 58l12-12"/><path d="M18 74c8-6 16-6 22-2 10-8 20-8 30 0 6-4 10-4 12 2"/>',
  soil: '<path d="M18 78h64"/><path d="M30 78c2-14 10-22 20-22s18 8 20 22"/><path d="M42 70v8"/><path d="M58 70v8"/>',
  mountain: '<path d="M10 84 34 42l16 22 14-28 26 48z"/><path d="M34 42l6 10"/>',
  river: '<path d="M32 12c-6 14 6 22 0 36s6 22 0 40"/><path d="M50 8c-6 16 6 24 0 38s6 24 0 44"/><path d="M68 14c-6 14 6 22 0 36s6 20 0 36"/>',
  person: '<circle cx="54" cy="24" r="9"/><path d="M52 34c-4 10-6 18-6 28"/><path d="M46 62l-12 24"/><path d="M46 62l12 22"/><path d="M48 42l16 10"/>',
  mouth: '<path d="M26 36c0-10 48-10 48 0 0 22-48 22-48 0z"/>',
  big: '<circle cx="50" cy="22" r="9"/><path d="M50 32v28"/><path d="M20 44h60"/><path d="M50 60 32 88"/><path d="M50 60 68 88"/>',
  small: '<circle cx="50" cy="28" r="6"/><circle cx="32" cy="58" r="6"/><circle cx="68" cy="58" r="6"/>',
  hand: '<path d="M34 88V58c0-6 6-8 8-2l4 10V34c0-6 8-6 8 0v26m0 0V28c0-6 8-6 8 0v32m0 0V36c0-6 8-6 8 0v34c0 12-8 18-18 18z"/>',
  foot: '<path d="M38 88c-8 0-10-10-4-16l6-8V40c0-10 16-10 16 0v22l10 4c6 2 8 8 6 14-2 6-8 8-14 8z"/>',
  eye: '<path d="M12 50c12-16 26-24 38-24s26 8 38 24c-12 16-26 24-38 24s-26-8-38-24z"/><circle cx="50" cy="50" r="9"/>',
  ear: '<path d="M64 20c-20-6-34 8-34 26v14c0 12 8 20 18 20 8 0 14-6 14-14 0-8-6-10-6-18 0-10 10-14 8-6"/><path d="M56 44c2 6 0 10-4 14"/>',
  heart: '<path d="M50 84C26 66 16 54 16 40c0-12 10-20 20-20 8 0 12 4 14 8 2-4 6-8 14-8 10 0 20 8 20 20 0 14-10 26-34 44z"/>',
  woman: '<circle cx="50" cy="24" r="9"/><path d="M50 34c-8 4-12 12-12 22"/><path d="M38 56c-8 8-10 18-6 28h36c4-10 2-20-6-28"/><path d="M50 34c8 2 10 8 10 16"/>',
  child: '<circle cx="50" cy="34" r="15"/><path d="M50 49v16"/><path d="M50 52 30 40"/><path d="M50 52 70 40"/><path d="M50 65 38 88"/><path d="M50 65 62 88"/>',
  power: '<path d="M28 78c-6-10-2-20 6-26l14-10c4-4 10-2 10 4v10c0 6-6 8-10 10"/><path d="M48 66c10 4 18 8 26 4"/><path d="M30 80h34"/>',
  knife: '<path d="M22 78 70 30c6-6 12 0 8 6L40 84"/><path d="M40 84 22 78"/><path d="M64 38l10 10"/>',
  field: '<rect x="20" y="22" width="60" height="60" rx="4"/><path d="M20 52h60"/><path d="M50 22v60"/>',
  roof: '<path d="M14 52 50 20l36 32"/><path d="M22 52v30"/><path d="M78 52v30"/>',
  grass: '<path d="M30 86c0-22 4-38 10-50"/><path d="M50 86c0-26 0-40 0-54"/><path d="M70 86c0-22-4-38-10-50"/><path d="M18 86h64"/>',
  gate: '<path d="M26 86V24h20v62"/><path d="M74 86V24H54v62"/><path d="M46 50v10"/><path d="M54 50v10"/>',
  cart: '<circle cx="32" cy="72" r="12"/><circle cx="68" cy="72" r="12"/><path d="M20 50h60"/><path d="M32 60V34h36v26"/><path d="M32 34h36"/>',
  rain: '<path d="M20 40c0-8 8-14 16-12 2-8 12-12 18-6 8-4 16 2 16 10 6 0 10 4 10 8H20z"/><path d="M30 56v10"/><path d="M44 56v14"/><path d="M58 56v10"/><path d="M72 56v12"/>',
  speech: '<path d="M22 30h56v26H42L30 68V56H22z"/><path d="M40 43h20"/>',
  rice: '<ellipse cx="50" cy="34" rx="7" ry="12" transform="rotate(-20 50 34)"/><ellipse cx="34" cy="58" rx="7" ry="12" transform="rotate(-45 34 58)"/><ellipse cx="66" cy="58" rx="7" ry="12" transform="rotate(45 66 58)"/><ellipse cx="50" cy="72" rx="7" ry="12"/>',
  blue: '<path d="M50 84V46"/><path d="M50 60c-14 0-20-8-20-18 12 0 20 6 20 18z"/><path d="M50 52c14 0 20-8 20-18-12 0-20 6-20 18z"/><circle cx="50" cy="26" r="10" stroke-dasharray="4 4"/>',
  jar: '<path d="M32 26h36"/><path d="M36 26c-6 10-6 40 4 52h20c10-12 10-42 4-52"/><path d="M34 62h32"/>',
  bug: '<path d="M24 30c16-14 28 4 16 16s4 28 24 12"/><circle cx="66" cy="24" r="4"/>',
  ghost: '<circle cx="50" cy="34" r="20"/><path d="M30 48v34l8-6 6 8 6-8 6 8 6-8 8 6V48"/><circle cx="43" cy="32" r="2.5" fill="currentColor" stroke="none"/><circle cx="57" cy="32" r="2.5" fill="currentColor" stroke="none"/>',
  king: '<path d="M28 74h44"/><path d="M35 74V38h30v36"/><path d="M22 38h56"/><path d="M50 20v18"/><path d="M40 58h20"/>',
  /* 2026-12-06 원장님 자료(육달월·새 조·깃 우)에서 더한 자원 그림 */
  meat: '<path d="M30 30c-14 6-16 30-4 38 10 7 26 6 34-4 8-11 4-30-10-35-7-2-14-1-20 1z"/><path d="M62 44c6-4 14-2 16 4s-2 12-8 12"/><path d="M66 60c6-3 13 0 14 6"/><path d="M38 40c8-3 16 0 18 7"/>',
  bird: '<path d="M24 54c10-12 28-14 40-6 4-6 12-6 14 2 2 6-4 10-9 9-6 12-24 16-34 6-6-5-9-8-11-11z"/><path d="M78 50l8 2-7 4"/><circle cx="80" cy="47" r="1.6" fill="currentColor" stroke="none"/><path d="M14 46l10 8-10 6"/><path d="M44 68v12M52 68v12M40 80h8M48 80h8"/>',
  feather: '<path d="M50 86C34 62 38 30 64 14"/><path d="M64 14c6 18-2 34-18 44"/><path d="M52 40l-12 2M56 32l-13 1M60 24l-12 1M46 52l-11 4M42 62l-9 6M40 72l-8 8"/>'
};

window.renderPicto = function (id, size) {
  var body = window.HANJA_PICTO && window.HANJA_PICTO[id];
  if (!body) return "";
  var s = size || 96;
  return '<svg class="picto" viewBox="0 0 100 100" width="' + s + '" height="' + s +
    '" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    body + "</svg>";
};
