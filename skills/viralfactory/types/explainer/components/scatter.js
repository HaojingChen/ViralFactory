MG.register({
  "name": "scatter",
  "zh": "气泡散点图",
  "purpose": "Plot two scores from 0 to 100. Bubble area encodes weight. Label the flagged points.",
  "reveal": "items",
  "settle": 0.7,
  "fields": {
    "title": {"type": "string", "max": 14},
    "xLabel": {"type": "string", "max": 6},
    "yLabel": {"type": "string", "max": 6},
    "sizeLabel": {"type": "string", "max": 6},
    "items": {
      "type": "array",
      "min": 3,
      "max": 12,
      "of": {
        "type": "object",
        "fields": {
          "x": {"type": "number", "min": 0, "max": 100},
          "y": {"type": "number", "min": 0, "max": 100},
          "value": {"type": "number", "min": 1, "max": 10000, "note": "bubble weight"},
          "label": {"type": "string", "max": 6, "optional": true, "note": "callout for a point of interest"},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "scatter",
    "line": "各样地的光照和湿度不同，溪谷的湿度格外高。",
    "title": "林间样地记录",
    "xLabel": "光照",
    "yLabel": "湿度",
    "sizeLabel": "株数",
    "items": [
      {"x": 12, "y": 50, "value": 18},
      {"x": 28, "y": 32, "value": 37},
      {"x": 40, "y": 44, "value": 30},
      {"x": 52, "y": 18, "value": 8},
      {"x": 62, "y": 32, "value": 66},
      {"x": 81, "y": 26, "value": 28},
      {"x": 88, "y": 48, "value": 13},
      {"label": "溪谷", "x": 70, "y": 89, "value": 95}
    ]
  }
}, ({ S, wide, w, a, on, fg, bg, soft, mix, line, group, path, rect, dot, text, enter, trace, at, tween, back, ease }) => {
  const head = group(), grid = group(), lines = group(), bubbles = group(), labels = group();
  const named = S.items.filter(d=>d.label);
  const dense = named.length>4;
  const left = wide ? 183 : 141, right = dense && wide ? 815 : w-(wide ? 89 : 74);
  const top = wide ? 197 : 308, bottom = dense && !wide ? 604 : wide ? 514 : 1017;
  const rMax = dense ? 44 : 62;
  const legendX = wide ? 1140 : 405, legendY = wide ? 47 : 158;
  text(head,S.title,10,47,wide ? 75 : 74,wide ? 1036 : 875,fg,'start');
  for (let i=0;i<3;i++) dot(head,legendX+i*59,legendY+20-i*9,12+i*9,mix(a,48),{stroke:a,'stroke-width':3});
  text(head,S.sizeLabel,legendX+176,legendY,wide ? 45 : 49,wide ? 276 : 308,fg,'start');
  enter(head,0,0,-28);
  for (let i=0;i<=4;i++) {
    const x = left+(right-left)*i/4, y = bottom-(bottom-top)*i/4;
    trace(path(grid,`M${x} ${bottom}V${top}`,i ? line : soft,i ? 3 : 5),0,.54);
    trace(path(grid,`M${left} ${y}H${right}`,i ? line : soft,i ? 3 : 5),0,.54);
  }
  const foot = bottom+(wide || dense ? 88 : 108);
  text(grid,S.yLabel,wide ? 6 : 9,wide ? 118 : 198,wide ? 42 : 47,wide ? 287 : 349,fg,'start');
  text(grid,S.xLabel,(left+right)/2,foot,wide ? 48 : 54,411);
  for (const v of [0,100]) {
    text(grid,v,left-(wide ? 116 : 102),v ? top : bottom,wide ? 39 : 40,wide ? 90 : 77,soft,'middle','fn');
    text(grid,v,v ? right : left,foot,wide ? 39 : 40,95,soft,'middle','fn');
  }
  const max = Math.max(...S.items.map(d=>d.value));
  const points = S.items.map(({value,x,y,label},i)=>({
    x:left+x*(right-left)/100,y:bottom-y*(bottom-top)/100,r:rMax*Math.sqrt(value/max),label,i
  }));
  const used = [];
  // Many callouts get an indexed key. Coincident observations share an index
  // so their labels are readable without inventing an offset in the data.
  const locations = new Map();
  if (dense) {
    const rows = Math.ceil(named.length/2);
    let j=0;
    points.forEach(({x,y,i,label})=>{
      if (!label) return;
      if (!locations.has(x+','+y)) locations.set(x+','+y,locations.size+1);
      const id = locations.get(x+','+y);
      const g = group(labels), column = j%2, row = Math.floor(j++/2);
      const u = wide ? 941+column*348 : 52+column*450;
      const v = (wide ? 131 : 750)+(row+.5)*(wide ? 493 : 444)/rows;
      dot(g,u,v,26,a);
      text(g,id,u,v,36,45,on,'middle','fn');
      text(g,label,u+42,v,wide ? 43 : 50,wide ? 259 : 341,fg,'start');
      enter(g,at(i),18,0);
    });
  }
  const indexed = new Set();
  points.slice().sort((l,r)=>r.r-l.r).forEach(({x,y,r,label,i})=>{
    const t = at(i), mark = group(bubbles), c = label ? a : fg;
    dot(mark,0,0,r,c,{opacity:label ? .84 : .36,stroke:c,'stroke-width':Math.min(4,r*.13)});
    dot(mark,0,0,r,'none',{stroke:c,'stroke-width':Math.min(4,r*.13)});
    tween(t,.55,q=>{
      mark.setAttribute('transform',`translate(${x} ${y}) scale(${back(q)})`);
      mark.setAttribute('opacity',ease(q));
    });
    if (!label) return;
    const id = locations.get(x+','+y);
    if (dense && indexed.has(id)) return;
    indexed.add(id);
    const width = dense ? 51 : Math.min(245,Math.max(148,Array.from(label).length*40+32));
    const h = dense ? 51 : wide ? 61 : 70;
    // Try nearby positions first, then search the plot for free space.
    const cols = dense ? 9 : wide ? 5 : 3, rows = dense ? 5 : wide ? 5 : 10, candidates = [];
    for (let j=0;j<rows;j++) for (let k=0;k<cols;k++) {
      candidates.push([left-49+(right-left+98)*(k+.5)/cols,top-20+(bottom-top+40)*(j+.5)/rows]);
    }
    if (dense) candidates.push([x,y]);
    else {
      for (const sign of [-1,1]) candidates.push([x+sign*(r+width/2+35),y],[x,y+sign*(r+h/2+22)]);
    }
    let best, cost = Infinity;
    for (const [u,v] of candidates) {
      if (u-width/2<left-59 || u+width/2>w-9 || v-h/2<top-36 || v+h/2>bottom+46) continue;
      if (used.some(p=>Math.abs(p.u-u)<(p.width+width)/2+7 && Math.abs(p.v-v)<h+4)) continue;
      const overlap = points.filter(p=>Math.abs(p.x-u)<width/2+p.r+4 && Math.abs(p.y-v)<h/2+p.r+4);
      const score = dense ? Math.hypot(x-u,y-v) :
        Math.hypot(x-u,y-v)+overlap.length*533+(overlap.some(p=>p.i===i) ? 2400 : 0);
      if (score<cost) { cost = score; best = {u,v,width}; }
    }
    const {u,v} = best;
    used.push(best);
    trace(path(lines,`M${x} ${y}L${u} ${v}`,a,4),t,.49);
    const tag = group(labels);
    rect(tag,u-width/2,v-h/2,width,h,bg,dense ? 26 : 11,{stroke:a,'stroke-width':3});
    text(tag,dense ? id : label,u,v,dense ? 33 : wide ? 43 : 46,dense ? 43 : width-18,a);
    enter(tag,t+.16,0,15);
  });
});
