MG.register({
  "name": "treemap",
  "zh": "矩形树图",
  "purpose": "Compare shares by area. The largest tile carries the accent.",
  "reveal": "items",
  "settle": 0.72,
  "fields": {
    "title": {"type": "string", "max": 14},
    "items": {
      "type": "array",
      "min": 2,
      "max": 6,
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
    "layout": "treemap",
    "line": "沙洲上有芦苇、浅水、草甸、泥滩和林地。",
    "title": "沙洲生境分布",
    "items": [
      {"label": "芦苇", "value": 38},
      {"label": "浅水", "value": 24},
      {"label": "草甸", "value": 18},
      {"label": "泥滩", "value": 12},
      {"label": "林地", "value": 8}
    ]
  }
}, ({ S, wide, w, a, b, fg, bg, on, mix, title, group, rect, text, count, enter, at, tween, ease }) => {
  title(S.title);
  const list = S.items.map((d,i)=>({...d,i})).sort((l,r)=>r.value-l.value);
  const sum = rows=>rows.reduce((s,d)=>s+d.value,0), total = sum(list);
  const palette = [a,mix(b,24),mix(fg,14),mix(a,23),mix(b,13),mix(fg,21)];
  // Bisect along the longer dimension, choosing the cut closest to half the area.
  function layout(rows,x,y,width,height) {
    if (rows.length===1) return [{...rows[0],x,y,width,height}];
    const weight = sum(rows);
    let k = 1, first = rows[0].value;
    while (k<rows.length-1 && first+rows[k].value/2<weight/2) first+=rows[k++].value;
    const dx = width>=height ? width*first/weight : 0;
    const dy = dx ? 0 : height*first/weight;
    return [...layout(rows.slice(0,k),x,y,dx||width,dy||height),
      ...layout(rows.slice(k),x+dx,y+dy,width-dx,height-dy)];
  }
  const full = layout(list,0,126,w,wide ? 510 : 1066);
  // Move all labels into a key if even one tile is too small for its caption.
  const key = full.some(d=>d.width<Math.max(173,Array.from(d.label).length*38+28) || d.height<141);
  const boxes = key ? layout(list,0,126,wide ? 830 : w,wide ? 510 : 505) : full;
  boxes.forEach(({x,y,width,height,value,i,label},j)=>{
    const g = group(), tag = group(), t = at(i), pct = value/total*100;
    const c = key ? [a,b,mix(fg,64),mix(a,56),mix(fg,40),mix(b,28)][j] : palette[j];
    const gap = Math.min(10,width*.12,height*.12);
    rect(g,x+gap/2,y+gap/2,width-gap,height-gap,c,Math.min(13,gap));
    tween(t,.6,q=>{
      const k = .6+.4*ease(q);
      g.setAttribute('opacity',ease(q));
      g.setAttribute('transform',`translate(${x*(1-k)} ${y*(1-k)}) scale(${k})`);
    });
    const digits = pct<.1 || pct>99.9 ? 3 : Math.abs(pct-Math.round(pct))<1e-8 ? 0 : 1;
    if (key) {
      const cy = (wide ? 124 : 644)+(j+.5)*(wide ? 510 : 550)/list.length, left = wide ? 885 : 32;
      rect(tag,left,cy-19,38,38,c,6);
      text(tag,label,left+62,cy,50,wide ? 341 : 418,fg,'start');
      count(tag,pct,w-26,cy,58,275,t,.66,j ? fg : a,'%','end',digits);
    } else {
      const ink = j ? fg : on, cx = x+width/2, cy = y+height/2;
      const size = Math.min(79,height*.24,width*.273);
      text(tag,label,cx,cy-size*.81,size,width-30,ink);
      count(tag,pct,cx,cy+size*.62,size*1.39,width-31,t,.66,ink,'%', 'middle',digits);
    }
    enter(tag,t+.09,0,18);
  });
});
