MG.register({
  "name": "counter",
  "zh": "数字滚动",
  "purpose": "Count up to one figure and put its scale in context.",
  "reveal": "value",
  "settle": 1.45,
  "fields": {
    "title": {"type": "string", "max": 16},
    "value": {"type": "number", "min": -99999999, "max": 99999999},
    "unit": {"type": "string", "max": 6},
    "label": {"type": "string", "max": 24},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "counter",
    "line": "这次迁徙飞了一万两千八百公里。",
    "title": "一次迁徙的航程",
    "value": 12800,
    "unit": "公里",
    "label": "相当于横跨太平洋"
  }
}, ({ S, wide, w, a, fg, soft, line, on, group, rect, text, count, enter, at, tween, ease, wrap }) => {
  const legend = group(), number = group(), scale = group(), note = group();
  const start = at(0), y = wide ? 265 : 458, cy = wide ? 500 : 898;
  const x = wide ? 977 : 450;
  if (wide) {
    rect(legend, 0, 118, 110, 15, a);
    wrap(S.title, 5).forEach((v,i) => text(legend, v, 0, 221+108*i, 88, 390, fg, 'start'));
    rect(legend, 457, 96, 3, 445, line);
  } else {
    text(legend, S.title, x, 92, 104, 870);
    rect(legend, x-64, 187, 128, 13, a);
  }
  enter(legend, 0, -50, 0);
  count(number, S.value, x, y, wide ? 308 : 368, wide ? 876 : 880, start, 1.36);
  const ux = wide ? 1516 : 450, uy = wide ? 315 : 710;
  const badge = wide ? 150 : Math.max(218, Array.from(S.unit).length*72+50);
  rect(number, ux-badge/2, uy-(wide ? 49 : 62), badge, wide ? 98 : 124, a, 20);
  text(number, S.unit, ux, uy, wide ? 56 : 73, badge-18, on);
  enter(number, start);
  const left = wide ? 535 : 16, width = w-left-16;
  for (let i=0; i<=50; i++) {
    const hh = (i%5 ? 24 : 58)*(wide ? 1 : 1.35);
    const tick = rect(scale, left+width*i/50-4, cy-hh, 8, hh, line, 3);
    tween(start, 1.36, q => tick.setAttribute('fill', i <= ease(q)*50 ? a : line));
  }
  enter(scale, .07, 0, 14);
  const lines = wide ? [S.label] : wrap(S.label,11);
  lines.forEach((v,i)=>text(note,v,wide ? 1060 : 450,wide ? 583 : 1068+(i-(lines.length-1)/2)*96,
    wide ? 59 : 82, wide ? 1040 : 878, wide ? soft : fg));
  enter(note, start+.78, 0, 42);
});
