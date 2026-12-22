MG.register({
  "name": "clock",
  "zh": "时钟",
  "purpose": "Advance a clock from a starting hour and count elapsed minutes.",
  "reveal": "minutes",
  "settle": 1.9,
  "fields": {
    "title": {"type": "string", "max": 12},
    "hour": {"type": "number", "min": 0, "max": 23, "note": "starting hour, 24-hour time"},
    "minutes": {"type": "number", "min": 1, "max": 720, "note": "elapsed minutes, rounded"},
    "unit": {"type": "string", "max": 4},
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "clock",
    "line": "从八点出发，骑了四十五分钟。",
    "title": "骑行用时",
    "hour": 8,
    "minutes": 45,
    "unit": "分钟"
  }
}, ({ S, wide, fg, bg, a, line, panel, soft, group, path, rect, dot, text, enter, at, tween, ease, count }) => {
  const x = wide ? 388 : 450, y = wide ? 320 : 513, r = wide ? 291 : 374;
  const dial = group(), face = group(dial), t = at(0);
  face.setAttribute('transform',`translate(${x} ${y}) scale(${r/300})`);
  dot(face,0,0,300,panel,{stroke:line,'stroke-width':6});
  const arc = dot(face,0,0,298,'none',{stroke:a,'stroke-width':13,transform:'rotate(-90)',pathLength:60});
  for (let i=0;i<60;i++) {
    const major = i%5===0;
    path(face,major ? 'M0 -273v25' : 'M0 -273v10',major ? fg : soft,major ? 8 : 3,'none',{transform:`rotate(${6*i})`});
    if (i%15===0) text(face,i/5 || 12,216*Math.sin(Math.PI*i/30),-216*Math.cos(Math.PI*i/30),51,100);
  }
  const hour = path(face,'M0 19V-112',fg,27), minute = path(face,'M0 38V-171',a,14);
  dot(face,0,0,21,bg,{stroke:a,'stroke-width':12});
  const minutes = Math.round(S.minutes);
  tween(t,1.76,q=>{
    const elapsed = ease(q)*minutes;
    hour.setAttribute('transform',`rotate(${S.hour*30+elapsed/2})`);
    minute.setAttribute('transform',`rotate(${elapsed*6})`);
    arc.setAttribute('stroke-dasharray',`${Math.min(elapsed,60)} 61`);
  });
  enter(dial,0,0,-35);
  const info = group(), cx = wide ? 1160 : 450;
  text(info,S.title,cx,wide ? 144 : 53,wide ? 98 : 90,wide ? 800 : 869);
  if (wide) rect(info,790,252,740,5,line);
  const cy = wide ? 423 : 1048;
  count(info,minutes,cx+90,cy,234,494,t,1.76,a,'','end',0);
  text(info,S.unit,cx+133,cy+31,85,265,fg,'start');
  enter(info,.05,wide ? 34 : 0,20);
});
