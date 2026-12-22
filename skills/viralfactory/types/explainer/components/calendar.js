MG.register({
  "name": "calendar",
  "zh": "日历翻页",
  "purpose": "Turn calendar leaves and circle a day in the given month.",
  "reveal": "day",
  "settle": 1.65,
  "fields": {
    "month": {"type": "string", "max": 10},
    "day": {"type": "number", "min": 1, "max": 31, "note": "day of month, rounded"},
    "title": {"type": "string", "max": 12},
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "calendar",
    "line": "六月十八日，山谷书会开幕。",
    "month": "六月",
    "day": 18,
    "title": "山谷书会开幕"
  }
}, ({ S, wide, fg, bg, a, on, line, panel, group, path, dot, rect, text, at, enter, tween, trace, ease, wrap }) => {
  const book = group(), x = wide ? 420 : 450, top = wide ? 58 : 83;
  const frame = group(book);
  frame.setAttribute('transform',`translate(${x} ${top}) scale(${wide ? 1 : 1.25})`);
  const day = Math.round(S.day), t = at(0);
  for (const d of [26,13,0]) rect(frame,-320+d/2,d,640,536,d ? line : panel,35,{stroke:bg,'stroke-width':4});
  rect(frame,-320,0,640,146,a,32);
  rect(frame,-320,85,640,62,a);
  text(frame,S.month,0,78,81,388,on);
  for (const dx of [-245,245]) {
    dot(frame,dx,49,26,on);
    rect(frame,dx-14,-40,28,100,fg,14,{stroke:bg,'stroke-width':5});
  }
  // Pivot the old leaves about the binding.
  for (let i=0;i<=2;i++) {
    const leaf = group(frame);
    rect(leaf,-316,148,632,360,panel,10);
    text(leaf,i && day<=i ? '···' : day-i,0,321,276,470,fg,'middle','fn',900);
    if (i) tween(t+(2-i)*.31,.43,q=>{
      leaf.setAttribute('transform',`translate(0 148) skewX(${-8*q}) scale(1 ${1-ease(q)}) translate(0 -148)`);
      leaf.setAttribute('opacity',1-q*q);
    });
  }
  trace(path(frame,'M176 231C54 122 -243 179 -207 363S245 503 207 302Q197 215 86 185',a,14),t+.79,.64);
  enter(book,0,0,-44);
  const note = group(), cx = wide ? 1184 : 450, cy = wide ? 329 : 1005;
  const rows = wrap(S.title,7);
  rows.forEach((v,i)=>text(note,v,cx,cy+(i-(rows.length-1)/2)*139,116,wide ? 755 : 862));
  enter(note,t+.58,wide ? 60 : 0,36);
});
