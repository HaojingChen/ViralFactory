MG.register({
  "name": "area",
  "zh": "面积图",
  "purpose": "Trace a time series from a zero baseline and mark the peak.",
  "reveal": "items",
  "settle": 0.72,
  "fields": {
    "title": {"type": "string", "max": 14},
    "unit": {"type": "string", "max": 4},
    "items": {
      "type": "array",
      "min": 3,
      "max": 12,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 5, "note": "time"},
          "value": {"type": "number", "min": 0, "max": 999999},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "area",
    "line": "清晨到傍晚，观鸟人数在十六点达到峰值。",
    "title": "观鸟台每小时访客",
    "unit": "人",
    "items": [
      {"label": "6时", "value": 8},
      {"label": "8时", "value": 23},
      {"label": "10时", "value": 19},
      {"label": "12时", "value": 34},
      {"label": "14时", "value": 31},
      {"label": "16时", "value": 58},
      {"label": "18时", "value": 27}
    ]
  }
}, ({ S, wide, w, a, on, bg, fg, line, soft, title, svg, sv, group, path, rect, dot, text, count, enter, trace, at, tween, ease }) => {
  title(S.title);
  const n = S.items.length, max = Math.max(...S.items.map(d=>d.value)), peak = S.items.findIndex(d=>d.value===max);
  const longLabels = S.items.some(d=>Array.from(d.label).length>3);
  const left = longLabels ? 119 : 64, width = w-2*left, base = wide ? 548 : 1065, height = wide ? 278 : 681;
  const points = S.items.map(({value},i)=>[left+width*i/(n-1),base-height*value/(max||1)]);
  const grid = group(), plot = group(), labels = group(), callout = group();
  for (let i=0;i<=4;i++) {
    trace(path(grid,`M${left} ${base-height*i/4}h${width}`,line,i ? 3 : 5),0,.6);
  }
  const wash = sv('linearGradient',{id:'area-wash',x1:0,x2:0,y1:0,y2:1},svg);
  sv('stop',{offset:0,'stop-color':a,'stop-opacity':.68},wash);
  sv('stop',{offset:1,'stop-color':a,'stop-opacity':.05},wash);
  const fill = path(plot,'','none',0,'url(#area-wash)'), curve = path(plot,'',a,10);
  const progress = [];
  // A uniform minimum distance avoids collisions even when the sample count
  // is not a multiple of the number of ticks. Keep both endpoints.
  const spacing = longLabels ? 244 : 154;
  const stride = Math.ceil(spacing*(n-1)/width);
  const ticks = Math.min(wide ? 7 : 4,1+Math.floor((n-1)/stride));
  const indices = Array.from({length:ticks},(_,i)=>Math.round(i*(n-1)/(ticks-1)));
  points.forEach(([x,y],i)=>{
    const t = at(i);
    const mark = dot(labels,x,y,i===peak ? 19 : wide ? 11 : 12,i===peak ? a : bg,{stroke:i===peak ? fg : a,'stroke-width':6});
    const duration = i+1<n ? Math.min(.52,Math.max(.05,at(i+1)-t)) : .52;
    tween(t,duration,q=>{
      progress[i] = ease(q);
      mark.setAttribute('opacity',i ? Math.max(0,progress[i]*4-3) : progress[i]);
    });
    if (indices.includes(i)) {
      const tag = text(grid,S.items[i].label,x,wide ? 602 : 1145,wide ? 43 : 51,
        left*2-12,soft);
      enter(tag,t,0,15);
    }
  });
  const [px,py] = points[peak], span = wide ? 552 : 671;
  const x = Math.max(span/2+9,Math.min(w-span/2-9,px)), y = wide ? 179 : 244, h = wide ? 94 : 151;
  const t = at(peak);
  trace(path(callout,`M${px} ${py-22}V${y+h/2-9}`,a,5),t+.14,.39);
  rect(callout,x-span/2,y-h/2,span,h,a,16);
  text(callout,S.items[peak].label,x-span*.46,y,wide ? 50 : 63,span*.37,on,'start');
  count(callout,max,x+span*.46,y,wide ? 64 : 88,span*.51,t,.64,on,S.unit,'end');
  enter(callout,t+.17,0,-20,.44);
  return ()=>{
    // Retain every completed segment and draw only up to the current cue.
    let d = 'M'+points[0], end = left;
    for (let i=1;i<n;i++) {
      if (!progress[i]) break;
      const [x,y] = points[i-1], [nx,ny] = points[i];
      const p = progress[i];
      end = x+(nx-x)*p;
      d += `L${end} ${y+(ny-y)*p}`;
    }
    curve.setAttribute('d',d);
    fill.setAttribute('d',d+`V${base}H${left}Z`);
  };
});
