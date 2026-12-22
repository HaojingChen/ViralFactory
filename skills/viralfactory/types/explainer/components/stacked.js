MG.register({
  "name": "stacked",
  "zh": "百分比堆叠条",
  "purpose": "Divide a single 100% bar into labeled shares.",
  "reveal": "items",
  "settle": 0.75,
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
    "layout": "stacked",
    "line": "一周的用水，浇灌占一半，清洗占三成，其余用于降温。",
    "title": "温室用水分配",
    "items": [{"label": "浇灌", "value": 50}, {"label": "清洗", "value": 30}, {"label": "降温", "value": 20}]
  }
}, ({ S, wide, D, a, b, fg, bg, mix, soft, line, title, group, path, rect, text, count, enter, at, tween, ease }) => {
  title(S.title);
  const total = S.items.reduce((s,d)=>s+d.value,0), n = S.items.length;
  const colors = [a,b,mix(fg,56),D.style==='bold' ? 'var(--accent)' : mix(a,52),mix(fg,34)];
  const axis = group(), length = wide ? 1560 : 976;
  for (let j=0;j<=4;j++) {
    const p = j*length/4, x = wide ? 20+p : 197, y = wide ? 322 : 178+p;
    path(axis,wide ? `M${x} ${y}v21` : `M${x} ${y}h-22`,soft,4);
    text(axis,j*25+'%',wide ? x : 151,wide ? y+59 : y,wide ? 39 : 42,136,soft,
      !wide || j===4 ? 'end' : j ? 'middle' : 'start','fn');
  }
  enter(axis,0,0,20);
  let offset = 0;
  S.items.forEach(({value,label},i)=>{
    const t = at(i), c = colors[i], pct = value/total*100, len = pct*length/100;
    const g = group(), key = group(), step = (wide ? 1600 : 1010)/n;
    const x = wide ? 20+offset : 214, y = wide ? 144 : 178+offset;
    const segment = rect(g,x,y,wide ? len : 184,wide ? 166 : len,c,0,{stroke:bg,'stroke-width':Math.min(5,len*.1)});
    tween(t,.68,q=>segment.setAttribute(wide ? 'width' : 'height',len*ease(q)));
    offset += len;
    const cx = wide ? (i+.5)*step : 686, cy = wide ? 495 : 163+(i+.5)*step;
    if (i) path(key,wide ? `M${i*step} 451V613` : `M456 ${cy-step/2}H888`,line,3);
    const size = wide ? 59 : Math.min(70,step*.29);
    const lead = wide ? cx-step*.42 : 467;
    rect(key,lead,cy-(wide ? 18 : 65),38,38,c,6);
    text(key,label,lead+60,cy-(wide ? 0 : 46),size,wide ? step*.84-60 : 354,fg,'start');
    count(key,pct,lead,cy+(wide ? 87 : 48),wide ? 90 : Math.min(107,step*.43),wide ? step*.84 : 412,t,.67,
      i ? fg : a,'%','start',pct<.1 || pct>99.9 ? 3 : Math.abs(pct-Math.round(pct))<1e-8 ? 0 : 1);
    enter(key,t,wide ? 0 : 38,wide ? 32 : 0);
  });
});
