MG.register({
  "name": "cycle",
  "zh": "循环图",
  "purpose": "Trace a closed loop of stages in order.",
  "reveal": "items",
  "settle": 0.9,
  "fields": {
    "title": {"type": "string", "max": 8},
    "items": {
      "type": "array",
      "min": 3,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 6},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "cycle",
    "line": "水循环经过蒸发、凝结、降水和汇流。",
    "title": "水循环",
    "items": [{"label": "蒸发"}, {"label": "凝结"}, {"label": "降水"}, {"label": "汇流"}]
  }
}, ({ S, wide, w, h, a, fg, bg, on, line, panel, group, rect, dot, path, text, at, trace, enter, wrap, tween, ease }) => {
  const x = w/2, y = h/2, n = S.items.length;
  const rx = wide ? 590 : 298, ry = wide ? 236 : 494;
  const point = t => [x+rx*Math.sin(t),y-ry*Math.cos(t)];
  const step = Math.PI*2/n, wires = group(), hub = group();
  const rows = wrap(S.title,4);
  rows.forEach((v,i)=>text(hub,v,x,y+(i-(rows.length-1)/2)*88,82,wide ? 588 : 284,a));
  enter(hub);
  const bw = wide ? 368 : 284, bh = wide ? 136 : 178;
  S.items.forEach(({label},i)=>{
    const angle = i*step, [cx,cy] = point(angle), t = at(i);
    const next = angle+step;
    const arc = `M${cx} ${cy}A${rx} ${ry} 0 0 1 ${point(next)}`;
    path(wires,arc,line,9);
    trace(path(wires,arc,a,8),t+.16,.64);
    const arrow = path(wires,'M-21 -19L7 0L-21 19',a,12);
    tween(t+.16,.52,q=>{
      const u = angle+step*ease(q)*.57;
      arrow.setAttribute('opacity',ease(q));
      arrow.setAttribute('transform',`translate(${point(u)}) rotate(${Math.atan2(ry*Math.sin(u),rx*Math.cos(u))*180/Math.PI})`);
    });
    const g = group();
    rect(g,cx-bw/2,cy-bh/2,bw,bh,i ? panel : a,46,{stroke:i ? a : bg,'stroke-width':5});
    const lines = wrap(label,wide ? 6 : 4);
    lines.forEach((v,j)=>text(g,v,cx,cy+(j-(lines.length-1)/2)*68,wide ? 61 : 63,bw-34,i ? fg : on));
    enter(g,t,(x-cx)*.1,(y-cy)*.1);
  });
});
