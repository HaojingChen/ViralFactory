MG.register({
  "name": "funnel",
  "zh": "转化漏斗",
  "purpose": "Follow a shrinking cohort. Each rate uses the previous stage as denominator.",
  "reveal": "items",
  "settle": 0.65,
  "fields": {
    "title": {"type": "string", "max": 16},
    "items": {
      "type": "array",
      "min": 2,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 7},
          "value": {"type": "number", "min": 1, "max": 99999999},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      },
      "descending": "value"
    }
  },
  "example": {
    "id": "s01",
    "layout": "funnel",
    "line": "从浏览到收藏，再到下单和签收。",
    "title": "一次团购的去向",
    "items": [
      {"label": "浏览", "value": 8000},
      {"label": "收藏", "value": 3200},
      {"label": "下单", "value": 960},
      {"label": "签收", "value": 864}
    ]
  }
}, ({ S, wide, w, a, fg, on, line, soft, mix, title, group, path, text, rect, count, enter, at, tween, ease }) => {
  title(S.title);
  const n = S.items.length, top = wide ? 127 : 139, gap = (wide ? 505 : 1060)/n;
  const cx = wide ? 435 : 450;
  S.items.forEach(({label,value},i)=>{
    const g = group(), start = at(i), y = top+i*gap, cy = y+gap*.46;
    const r = 428-i*(wide ? 225 : 189)/n, end = 428-(i+1)*(wide ? 225 : 189)/n;
    const shape = group(g), color = mix(a,100-i*29/n,fg);
    const h = wide ? gap*.89 : gap-Math.min(148,gap*.45);
    path(shape,`M${cx-r} ${y}h${2*r}L${cx+end} ${y+h}H${cx-end}Z`,color,6,color);
    const rate = i ? value/S.items[i-1].value*100 : 100;
    if (wide) {
      text(shape,label,cx,cy,Math.min(gap*.51,72),end*1.87,on);
      path(g,`M${cx+r+24} ${cy}H950`,line,4);
      count(g,value,1000,cy,Math.min(gap*.65,84),320,start,.59,fg,'','start');
      count(g,rate,1580,cy,Math.min(gap*.49,61),218,start,.59,a,'%','end',Number.isInteger(rate)?0:1);
    } else {
      count(shape,value,cx,y+h/2,Math.min(h*.74,148),end*1.9,start,.59,on);
      const ly = y+h+(gap-h)*.49;
      text(g,label,cx-32,ly,Math.min(74,gap*.25),405,fg,'end');
      count(g,rate,cx+32,ly,Math.min(80,gap*.28),395,start,.59,a,'%','start',Number.isInteger(rate)?0:1);
      rect(g,cx,ly-20,3,40,soft);
    }
    tween(start,.55,q=>shape.setAttribute('transform',`translate(${cx*(1-ease(q))} 0) scale(${ease(q)} 1)`));
    enter(g,start,0,-38);
  });
});
