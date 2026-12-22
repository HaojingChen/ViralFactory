MG.register({
  "name": "post",
  "zh": "社交帖子卡",
  "purpose": "Present a fictional author, a short post and its reaction counts.",
  "reveal": "body",
  "settle": 1.4,
  "fields": {
    "author": {"type": "string", "max": 8},
    "body": {"type": "string", "max": 32},
    "likes": {"type": "number", "min": 0, "max": 999999, "note": "rounded"},
    "shares": {"type": "number", "min": 0, "max": 999999, "note": "rounded"},
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "post",
    "line": "小满说，今夜的流星雨，在北坡也能看见。",
    "author": "小满",
    "body": "今夜的流星雨，在北坡也能看见。",
    "likes": 1286,
    "shares": 96
  }
}, ({ S, wide, w, h, EN, fg, a, bg, on, panel, line, group, dot, path, rect, text, count, wrap, enter, at }) => {
  const card = group(), t = at(0);
  rect(card,23,24,w-46,h-48,panel,55,{stroke:line,'stroke-width':4});
  const avatar = group(card);
  const x = wide ? 243 : 193, y = wide ? 237 : 192;
  dot(avatar,x,y,119,a);
  dot(avatar,x+38,y-38,26,on);
  path(avatar,`M${x-80} ${y+40}l55 -81 50 73 20 -22 31 38`,on,14);
  text(avatar,S.author,wide ? x : 352,wide ? 432 : y,79,wide ? 362 : 469,fg,wide ? 'middle' : 'start');
  path(card,wide ? 'M465 87V552' : 'M85 357H815',line,4);
  const left = wide ? 555 : 93, width = w-left-88, copy = group(card);
  const rows = wrap(S.body,wide ? 12 : 9).flatMap(v=>wide ? [v] : wrap(v,10));
  rows.forEach((v,i)=>text(copy,v,left,(wide ? 241 : 637)+(i-(rows.length-1)/2)*(wide ? 123 : 119),
    wide ? 96 : 91,width,fg,'start'));
  enter(card,0,0,51);
  enter(avatar,.06,-55,0);
  enter(copy,t,0,36);
  const cy = wide ? 484 : 1025, gap = wide ? 25 : 20, bw = (width-gap)/2;
  (EN ? ['Likes','Shares'] : ['点赞','转发']).forEach((label,i)=>{
    const action = group(card), cx = left+i*(bw+gap), start = t+.26+i*.16;
    rect(action,cx,cy-75,bw,150,bg,35);
    text(action,label,cx+28,cy,48,bw*.3,fg,'start');
    count(action,Math.round(i ? S.shares : S.likes),cx+bw-26,cy,65,bw*.52,start,.85,a,'','end',0);
    enter(action,start,0,24);
  });
});
