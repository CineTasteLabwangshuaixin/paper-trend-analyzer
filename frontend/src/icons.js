const paths = {
  grid: '<rect x="4" y="4" width="6" height="6"/><rect x="14" y="4" width="6" height="6"/><rect x="4" y="14" width="6" height="6"/><rect x="14" y="14" width="6" height="6"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
  line: '<path d="M4 16l5-5 3 3 8-8"/><path d="M4 20h16"/>',
  list: '<path d="M8 6h12M8 12h12M8 18h12"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
  people: '<circle cx="9" cy="8" r="2.2"/><circle cx="16" cy="9" r="1.8"/><path d="M4.5 18c.6-2.4 2.4-3.6 4.5-3.6S13 15.6 13.5 18"/><path d="M13 18c.4-1.8 1.6-2.8 3.2-2.8 1.4 0 2.5.8 3 2.4"/>',
  box: '<path d="M4 8l8-4 8 4-8 4z"/><path d="M4 8v8l8 4 8-4V8"/><path d="M12 12v8"/>',
  pulse: '<path d="M3 12h4l2-5 4 10 2-5h6"/>',
  info: '<circle cx="12" cy="12" r="8"/><path d="M12 11v5M12 8h.01"/>',
};

export function icon(name) {
  return `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#1A1A1A" stroke-width="1.5" stroke-linejoin="miter" stroke-linecap="square" aria-hidden="true">${paths[name] || ""}</svg>`;
}
