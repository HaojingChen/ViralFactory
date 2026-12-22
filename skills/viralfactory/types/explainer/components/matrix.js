MG.register({
  "name": "matrix",
  "zh": "四象限",
  "purpose": "Place named points on two centered axes from −100 to 100.",
  "reveal": "items",
  "settle": 0.7,
  "fields": {
    "title": {"type": "string", "max": 14},
    "xLabel": {"type": "string", "max": 6},
    "yLabel": {"type": "string", "max": 6},
    "items": {
      "type": "array",
      "min": 2,
      "max": 6,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 5},
          "x": {"type": "number", "min": -100, "max": 100},
          "y": {"type": "number", "min": -100, "max": 100},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "matrix",
    "line": "读书、露营、游泳和看展，花费和体力各不相同。",
    "title": "周末活动怎么选",
    "xLabel": "体力",
    "yLabel": "花费",
    "items": [
      {"label": "读书", "x": -63, "y": -65},
      {"label": "露营", "x": 59, "y": 68},
      {"label": "游泳", "x": 43, "y": -44},
      {"label": "看展", "x": -45, "y": 37}
    ]
  }
}, ({ S, wide, w, a, b, fg, bg, mix, soft, title, group, rect, dot, path, text, enter, trace, at, tween, back }) => {
  title(S.title);
  const cx = w/2, cy = wide ? 374 : 665, rx = cx-24, ry = wide ? 186 : 425;
  const grid = group(), links = group(), dots = group(), labels = group();
  for (const sx of [-1,1]) for (const sy of [-1,1]) {
    rect(grid,cx+(sx<0 ? -rx : 0),cy+(sy<0 ? -ry : 0),rx,ry,mix(sx===sy ? b : a,sy<0 ? 11 : 5));
  }
  trace(path(grid,`M${cx-rx} ${cy}H${cx+rx}`,soft,4),0,.55);
  trace(path(grid,`M${cx} ${cy+ry}V${cy-ry}`,soft,4),0,.55);
  path(grid,`M${cx+rx} ${cy}l-20 -12v24Z M${cx} ${cy-ry}l-12 20h24Z`,soft,3,soft);
  text(grid,S.yLabel,cx,wide ? 137 : 168,wide ? 43 : 59,wide ? 302 : 425,fg);
  text(grid,S.xLabel,w-23,wide ? 605 : 1149,wide ? 48 : 58,417,fg,'end');
  enter(grid,0,0,0);
  const points = S.items.map(({x,y})=>[cx+rx*x/100,cy-ry*y/100]);
  const used = [], height = wide ? 66 : 76;
  // Prefer a short horizontal leader. Search free lanes for clusters and edge points.
  points.forEach(([x,y],i)=>{
    const item = S.items[i], t = at(i), c = i ? fg : a;
    const width = Math.min(266,Math.max(117,Array.from(item.label).length*(wide ? 43 : 47)+30));
    let best, cost = Infinity;
    for (let dy=-6;dy<=6;dy++) for (let dx=-4;dx<=4;dx++) {
      const u = Math.max(18+width/2,Math.min(w-18-width/2,x+dx*(width/2+40)));
      const v = Math.max(cy-ry+height/2,Math.min(cy+ry-height/2,y+dy*(height+11)));
      if (used.some(p=>Math.abs(p.u-u)<(p.width+width)/2+8 && Math.abs(p.v-v)<height+7)) continue;
      const covers = points.filter(([px,py])=>Math.abs(px-u)<width/2+27 && Math.abs(py-v)<height/2+26).length;
      const score = 2000*covers+Math.hypot(u-x,1.9*(v-y))+(Math.abs(v-cy)<height/2 ? 74 : 0);
      if (score<cost) { best = {u,v,width}; cost = score; }
    }
    // Include the remaining lanes when an edge forces several labels to one side.
    if (!best) {
      for (let v=cy-ry+height/2;v<=cy+ry-height/2;v+=height+9) {
        for (let u=width/2+16;u<w-width/2;u+=width+11) {
          if (!used.some(p=>Math.abs(p.u-u)<(p.width+width)/2+8 && Math.abs(p.v-v)<height+7)) {
            best = {u,v,width};
            break;
          }
        }
        if (best) break;
      }
    }
    const {u,v} = best;
    used.push(best);
    trace(path(links,`M${x} ${y}L${u} ${v}`,soft,3),t,.43);
    const pin = group(dots), tag = group(labels);
    dot(pin,0,0,wide ? 17 : 21,c,{stroke:bg,'stroke-width':5});
    tween(t,.5,q=>pin.setAttribute('transform',`translate(${x} ${y}) scale(${back(q)})`));
    rect(tag,u-width/2,v-height/2,width,height,bg,12,{stroke:mix(c,47),'stroke-width':3});
    text(tag,item.label,u,v,wide ? 44 : 50,width-19,c);
    enter(tag,t+.12,0,15);
  });
});
