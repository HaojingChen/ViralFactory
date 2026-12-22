MG.register({
  "name": "versus",
  "zh": "双项对决",
  "purpose": "Compare two contestants on the same measures using paired bars.",
  "reveal": "items",
  "settle": 0.65,
  "fields": {
    "left": {"type": "string", "max": 9},
    "right": {"type": "string", "max": 9},
    "items": {
      "type": "array",
      "min": 1,
      "max": 4,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 8},
          "left": {"type": "number", "min": 0, "max": 99999},
          "right": {"type": "number", "min": 0, "max": 99999},
          "unit": {"type": "string", "max": 4, "optional": true},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "versus",
    "line": "两辆车比一比续航、载重和时速。",
    "left": "山猫号",
    "right": "白隼号",
    "items": [
      {"label": "续航", "left": 420, "right": 320, "unit": "km"},
      {"label": "载重", "left": 80, "right": 60, "unit": "kg"},
      {"label": "时速", "left": 112, "right": 145, "unit": "km/h"}
    ]
  }
}, ({ S, wide, w, a, b, fg, line, svg, group, path, dot, text, rect, count, enter, at, tween, ease }) => {
  const y = wide ? 75 : 145, n = S.items.length;
  [S.left,S.right].forEach((name,i)=>{
    const g = group(), c = i ? b : a, x = wide ? (i ? 1230 : 370) : (i ? 689 : 211);
    const badge = group(g);
    badge.setAttribute('transform','translate('+(wide ? x-220 : x)+' '+(wide ? y : y-58)+') scale('+(wide ? 1 : 1.32)+')');
    if (i) path(badge,'M-55 -24 L0 -58 55 -24 0 55Z',c,9,'none');
    else dot(badge,0,0,51,'none',{stroke:c,'stroke-width':9});
    path(badge,i ? 'M-26 -13 L0 11 26 -13' : 'M-25 11 L0 -16 25 11',c,10);
    text(g,name,wide ? x+42 : x,wide ? y : y+93,wide ? 85 : 90,wide ? 380 : 362,c);
    enter(g,0,i ? 82 : -82,0);
  });
  text(svg,'VS',w/2,y,wide ? 86 : 98,146,fg,'middle','fn');
  const top = wide ? 166 : 310, gap = ((wide ? 640 : 1200)-top)/n;
  if (!wide) rect(svg,16,top,868,4,line);
  S.items.forEach((row,i)=>{
    const g = group(), y = top+gap*(i+.5), start = at(i);
    if (!wide) {
      const bh = Math.min(74,gap*.18), sep = Math.min(216,gap*.29);
      text(g,row.label,450,y-sep,Math.min(81,gap*.24),800);
      ['left','right'].forEach((key,k)=>{
        const c = k ? b : a, cy = y+sep*(k-.05);
        rect(g,12,cy-bh/2,502,bh,line,9);
        const bar = rect(g,12,cy-bh/2,0,bh,c,9);
        const length = 502*row[key]/(Math.max(row.left,row.right)||1);
        tween(start,.6,q=>bar.setAttribute('width',length*ease(q)));
        count(g,row[key],888,cy,Math.min(85,sep*.88),349,start,.6,c,row.unit||'','end');
      });
      enter(g,start);
      return;
    }
    // A butterfly comparison on a wide screen.
    text(g,row.label,w/2,y-22,47,325);
    ['left','right'].forEach((side,k)=>{
      const x = w/2+(k ? 18 : -18);
      const width = w/2-44, sign = !k ? -1 : 1, c = k ? b : a;
      const bar = group(g), by = y+21;
      bar.setAttribute('transform',`translate(${x} ${by}) scale(${sign} 1)`);
      rect(bar,0,0,width,25,line,10);
      const fill = rect(bar,0,0,0,25,c,10);
      const ratio = row[side]/(Math.max(row.left,row.right)||1);
      tween(start,.6,q=>fill.setAttribute('width',width*ratio*ease(q)));
      count(g,row[side],!k ? 26 : w-22,y-22,59,467,start,.6,c,row.unit||'',!k ? 'start' : 'end');
    });
    enter(g,start);
  });
});
