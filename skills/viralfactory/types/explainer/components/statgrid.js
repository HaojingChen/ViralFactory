MG.register({
  "name": "statgrid",
  "zh": "数据卡阵列",
  "purpose": "Reveal three to six figures in reading order, leading with the first.",
  "reveal": "items",
  "settle": 0.84,
  "fields": {
    "title": {"type": "string", "max": 14},
    "items": {
      "type": "array",
      "min": 3,
      "max": 6,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 7},
          "value": {"type": "number", "min": -999999, "max": 999999},
          "unit": {"type": "string", "max": 3, "optional": true},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "statgrid",
    "line": "这个月，借阅量、到馆人数、新书和活动场次都有了记录。",
    "title": "社区书屋月报",
    "items": [
      {"label": "借阅量", "value": 3260, "unit": "册"},
      {"label": "到馆人数", "value": 1860, "unit": "人"},
      {"label": "新书", "value": 240, "unit": "册"},
      {"label": "活动场次", "value": 16, "unit": "场"}
    ]
  }
}, ({ S, wide, w, a, on, fg, panel, line, title, group, rect, path, text, count, enter, trace, at }) => {
  title(S.title);
  const n = S.items.length, rows = wide ? (n===3 ? 1 : 2) : n<=4 ? 2 : 3;
  const cols = Math.ceil(n/rows), gap = wide ? 23 : 26, y0 = wide ? 134 : 156;
  const height = ((wide ? 627 : 1184)-y0-(rows-1)*gap)/rows;
  // An odd set gets a full-width lead on the phone, and a wider first row in landscape.
  const first = n-(rows-1)*cols;
  S.items.forEach(({label,value,unit},i)=>{
    const row = i<first ? 0 : 1+Math.floor((i-first)/cols);
    const col = row ? (i-first)%cols : i, k = row ? cols : first;
    const width = (w-(k-1)*gap)/k, left = col*(width+gap), top = y0+row*(height+gap);
    const g = group(), t = at(i), ink = i ? fg : on;
    rect(g,left,top,width,height,i ? panel : a,20,{stroke:i ? line : a,'stroke-width':3});
    const copy = group(g);
    const x = left+width/2, len = width-54;
    const size = Math.min(wide ? 67 : 73,height*.218);
    text(copy,label,x,top+height*.255,size,len,ink);
    trace(path(g,`M${left+31} ${top+height*.44}h${width-62}`,i ? line : on,3),t,.49);
    count(copy,value,x,top+height*.704,Math.min(height*.35,wide ? 143 : 146),len,t,.77,i ? a : on,unit||'');
    enter(g,t,0,46,.49);
    enter(copy,t,0,24,.54);
  });
});
