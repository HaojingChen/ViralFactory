MG.register({
  "name": "countdown",
  "zh": "倒计时",
  "purpose": "Step up or down between two whole numbers and hold the final reading.",
  "reveal": "title",
  "settle": 1.95,
  "fields": {
    "title": {"type": "string", "max": 12},
    "start": {"type": "number", "min": 0, "max": 999, "note": "rounded to whole units"},
    "end": {"type": "number", "min": 0, "max": 999, "note": "rounded to whole units"},
    "unit": {"type": "string", "max": 4},
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "countdown",
    "line": "开闸倒计时，三、二、一，零！",
    "title": "开闸倒计时",
    "start": 3,
    "end": 0,
    "unit": "秒"
  }
}, ({ S, wide, a, line, panel, on, group, rect, path, text, enter, tween, at, ease, wrap }) => {
  const x = wide ? 420 : 450, y = wide ? 320 : 603, width = wide ? 790 : 868;
  const dial = group(), copy = group();
  rect(dial,x-width/2,y-289,width,578,panel,52,{stroke:line,'stroke-width':4});
  const from = Math.round(S.start), to = Math.round(S.end), steps = Math.abs(to-from);
  const sample = '8'.repeat(String(Math.max(from,to)).length);
  const digits = text(dial,sample,x,y-22,455,width-88,a,'middle','fn',900);
  const marks = Array.from({length:24},(_,i)=>rect(dial,x-width*.42+i*width*.035,y+226,width*.024,18,line,6));
  tween(at(0),1.8,q=>{
    const p = q*steps*1.09, i = Math.min(steps,Math.floor(p));
    digits.textContent = from+Math.sign(to-from)*i;
    const s = i && q<1 ? .84+.16*ease((p-i)*3) : 1;
    digits.setAttribute('transform',`translate(${x} ${y}) scale(${s}) translate(${-x} ${-y})`);
    marks.forEach((m,j)=>m.setAttribute('fill',q*24>j ? a : line));
  });
  const cx = wide ? 1220 : 450;
  const rows = wrap(S.title,wide ? 6 : 8);
  rows.forEach((v,i)=>text(copy,v,cx,(wide ? 217 : 135)+(i-(rows.length-1)/2)*123,112,wide ? 720 : 880));
  const cy = wide ? 477 : 1063;
  path(copy,`M${cx-340} ${cy}h680`,line,4);
  rect(copy,cx-150,cy-68,300,136,a,68);
  text(copy,S.unit,cx,cy,82,250,on);
  enter(dial,0,0,48);
  enter(copy,.04,wide ? 54 : 0,-26);
});
