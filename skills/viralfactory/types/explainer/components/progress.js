MG.register({
  "name": "progress",
  "zh": "进度条",
  "purpose": "Fill each track to its own percentage.",
  "reveal": "items",
  "settle": 0.93,
  "fields": {
    "title": {"type": "string", "max": 14},
    "items": {
      "type": "array",
      "min": 2,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 9},
          "value": {"type": "number", "min": 0, "max": 100, "note": "percent"},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "progress",
    "line": "选址已经完成，设计过半，施工刚刚开始。",
    "title": "步道建设进度",
    "items": [{"label": "选址", "value": 100}, {"label": "设计", "value": 72}, {"label": "施工", "value": 26}]
  }
}, ({ S, wide, w, a, fg, bg, line, mix, title, group, rect, text, count, enter, at, tween, ease }) => {
  title(S.title);
  const n = S.items.length, step = (wide ? 505 : 1035)/n;
  const lead = S.items.findIndex(d=>d.value===Math.max(...S.items.map(row=>row.value)));
  S.items.forEach(({label,value},i)=>{
    const t = at(i), y = (wide ? 122 : 144)+(i+.5)*step;
    const g = group(), x = wide ? 485 : 14, width = wide ? 813 : 872;
    const size = Math.min(wide ? 65 : 82,step*.34);
    const cy = y+(wide ? 0 : Math.min(67,step*.226)), ty = y-(wide ? 0 : Math.min(68,step*.206));
    const h = Math.min(wide ? 54 : 76,step*.262);
    const c = i===lead ? a : mix(fg,75);
    text(g,label,16,ty,wide ? Math.min(61,step*.48) : size,wide ? 435 : 540,fg,'start');
    count(g,value,w-14,ty,wide ? Math.min(step*.61,81) : size*1.13,wide ? 251 : 310,t,.86,i===lead ? a : fg,'%','end');
    rect(g,x,cy-h/2,width,h,line,h/2);
    const fill = rect(g,x,cy-h/2,0,h,c,h/2);
    for (let j=1;j<10;j++) rect(g,x+width*j/10-2,cy-h/2,4,h,bg);
    tween(t,.86,q=>fill.setAttribute('width',width*value/100*ease(q)));
    enter(g,t,-37,0);
  });
});
