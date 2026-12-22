MG.register({
  "name": "pie",
  "zh": "饼图",
  "purpose": "Sweep out proportional slices and pull the largest one forward.",
  "reveal": "items",
  "settle": 0.85,
  "fields": {
    "title": {"type": "string", "max": 14},
    "items": {
      "type": "array",
      "min": 2,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 6},
          "value": {"type": "number", "min": 1, "max": 10000, "note": "weight, normalized to a share"},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "pie",
    "line": "周末来访的人里，骑车的最多，接着是步行、公交和自驾。",
    "title": "访客怎么来公园",
    "items": [
      {"label": "骑车", "value": 46},
      {"label": "步行", "value": 27},
      {"label": "公交", "value": 18},
      {"label": "自驾", "value": 9}
    ]
  }
}, ({ S, wide, D, a, b, fg, bg, mix, line, group, path, rect, text, count, enter, at, tween, ease }) => {
  const items = S.items, n = items.length;
  const total = items.reduce((sum,d)=>sum+d.value,0);
  const main = items.findIndex(d=>d.value===Math.max(...items.map(d=>d.value)));
  const colors = [a,b,mix(fg,57),D.style==='bold' ? 'var(--accent)' : mix(a,52),mix(fg,35)];
  const cx = wide ? 365 : 450, cy = wide ? 320 : 441, r = wide ? 277 : 288;
  const head = group(), x = wide ? 776 : 25, width = wide ? 800 : 850;
  text(head,S.title,wide ? x : cx,wide ? 71 : 48,wide ? 81 : 83,width,fg,wide ? 'start' : 'middle');
  enter(head,0,0,-26);
  const point = (angle,radius)=>[Math.sin(angle)*radius,-Math.cos(angle)*radius];
  let theta = 0;
  items.forEach(({value,label},i)=>{
    const t = at(i), fraction = value/total, span = 2*Math.PI*fraction, start = theta;
    theta += span;
    const key = i===main, color = colors[key ? 0 : i<main ? i+1 : i];
    const wedge = group(), arc = path(wedge,'',bg,6,color);
    const [dx,dy] = point(start+span/2,key ? 31 : 0);
    tween(t,.77,q=>{
      const sweep = span*ease(q);
      arc.setAttribute('d',`M0 0L${point(start,r)}A${r} ${r} 0 ${sweep>Math.PI ? 1 : 0} 1 ${point(start+sweep,r)}Z`);
      wedge.setAttribute('transform',`translate(${cx+dx*ease(q*q)} ${cy+dy*ease(q*q)})`);
      wedge.setAttribute('opacity',Math.min(1,q*6));
    });
    const row = group(), step = (wide ? 493 : 418)/n, y = (wide ? 131 : 772)+step*(i+.5);
    if (i) path(row,`M${x} ${y-step/2}h${width}`,line,2);
    const size = Math.min(step*.57,wide ? 70 : 75);
    rect(row,x,y-21,43,43,color,9);
    text(row,label,x+76,y,size,width-415,fg,'start');
    const pct = fraction*100;
    count(row,pct,x+width,y,size*1.13,320,t,.71,key ? a : fg,'%','end',
      pct<.1 || pct>99.9 ? 3 : Math.abs(pct-Math.round(pct))<1e-8 ? 0 : 1);
    enter(row,t,45,0);
  });
});
