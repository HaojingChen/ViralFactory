MG.register({
  "name": "chat",
  "zh": "对话气泡",
  "purpose": "Reveal a short exchange between two people with typing cues.",
  "reveal": "items",
  "settle": 0.65,
  "fields": {
    "left": {"type": "string", "max": 7},
    "right": {"type": "string", "max": 7},
    "items": {
      "type": "array",
      "min": 2,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "side": {"type": "string", "max": 5, "enum": ["left", "right"]},
          "text": {"type": "string", "max": 20},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "chat",
    "line": "看到星星了吗？还没有。那就关掉灯。哇，整条银河！",
    "left": "小鹿",
    "right": "阿满",
    "items": [
      {"side": "left", "text": "看到星星了吗？"},
      {"side": "right", "text": "还没有。"},
      {"side": "left", "text": "那就关掉灯。"},
      {"side": "right", "text": "哇，整条银河！"}
    ]
  }
}, ({ S, w, wide, a, on, fg, panel, soft, line, group, path, rect, dot, text, wrap, enter, at, tween, still }) => {
  const top = wide ? 35 : 201, gap = (wide ? 585 : 998)/S.items.length;
  const header = group();
  [S.left,S.right].forEach((v,i)=>{
    const x = wide ? (i ? 1455 : 145) : i ? 682 : 218;
    const y = wide ? 276 : 76;
    const cx = wide ? x : x-141;
    dot(header,cx,y,wide ? 85 : 68,i ? a : panel);
    text(header,Array.from(v)[0],cx,y,wide ? 90 : 75,120,i ? on : fg);
    text(header,v,wide ? x : x+63,wide ? y+148 : y,wide ? 56 : 67,wide ? 264 : 259);
  });
  path(header,wide ? 'M312 38V600M1288 38V600' : 'M16 176H884',line,3);
  enter(header,0,0,-34);
  S.items.forEach((row,i)=>{
    const right = row.side === 'right', edge = wide ? 368 : 48;
    const t = at(i), cy = top+gap*(i+.5);
    const g = group(), typing = group(), color = right ? a : panel;
    const lines = wrap(row.text,wide ? 14 : 10);
    const fs = Math.min(wide ? 58 : 85,(gap-(wide ? 35 : 66))/(lines.length*1.28));
    const length = Math.min(wide ? 852 : 793,Math.max(wide ? 192 : 312,Math.max(...lines.map(v=>Array.from(v).length))*fs+(wide ? 94 : 134)));
    const x = right ? w-edge-length : edge, height = fs*1.24*lines.length+(wide ? 42 : 55);
    rect(g,x,cy-height/2,length,height,color,34);
    const tx = right ? w-edge : edge;
    path(g,'M'+tx+' '+(cy+height*.18)+(right ? 'l25 22h-42Z' : 'l-25 22h42Z'),color,3,color);
    lines.forEach((v,j)=>text(g,v,x+length/2,cy+(j-(lines.length-1)/2)*fs*1.24,fs,length-64,right ? on : fg));
    enter(g,t,right ? 64 : -64,12,.39);
    const dots = [-1,0,1].map(j=>dot(typing,tx+(right ? -79 : 79)+j*34,cy,11,soft));
    tween(0,1,(_,time)=>{
      typing.style.visibility = !still && time>=t-.48 && time<t ? 'visible' : 'hidden';
      dots.forEach((d,k)=>d.setAttribute('cy',cy-16*Math.sin(14*time-k*1.2)));
    });
  });
});
