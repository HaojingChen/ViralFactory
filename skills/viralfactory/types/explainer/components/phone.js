MG.register({
  "name": "phone",
  "zh": "手机框",
  "purpose": "Frame an image in a handset and optionally scroll down through it.",
  "reveal": "title",
  "settle": 1.8,
  "fields": {
    "image": {"type": "string", "max": 256},
    "title": {"type": "string", "max": 12},
    "label": {"type": "string", "max": 14},
    "scroll": {
      "type": "number",
      "min": 0,
      "max": 1,
      "note": "fraction of available vertical travel, default 0",
      "optional": true
    },
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "phone",
    "line": "打开自然图鉴，往下看章鱼的腕。",
    "image": "media/octopus.jpg",
    "title": "自然图鉴",
    "label": "章鱼的腕",
    "scroll": 1
  }
}, ({ S, wide, w, a, fg, bg, line, panel, group, rect, path, text, wrap, enter, sv, img, tween, at, trace }) => {
  const frame = group(), width = wide ? 328 : 470, height = wide ? 620 : 890;
  const x = wide ? 270 : (w-width)/2, y = wide ? 10 : 148;
  rect(frame,x+14,y+10,width,height,line,61);
  rect(frame,x-6,y+153,16,87,a,7);
  rect(frame,x+width-9,y+194,16,133,a,7);
  rect(frame,x,y,width,height,bg,62,{stroke:fg,'stroke-width':7});
  rect(frame,x+width*.37,y+27,width*.26,10,fg,5);
  rect(frame,x+width*.32,y+height-33,width*.36,8,fg,4);
  const sw = width-36, sh = height-106;
  const box = sv('foreignObject',{x:x+18,y:y+54,width:sw,height:sh},frame);
  const screen = img(S.image,'',box);
  Object.assign(screen.style,{width:'100%',height:'100%',objectFit:'cover',borderRadius:'27px'});
  if (S.scroll) tween(at(0),1.72,q=>{
    const dy = 100*S.scroll*q*q*(3-2*q);
    // A landscape source needs extra magnification for vertical travel.
    screen.style.objectPosition = `50% ${dy}%`;
    if (screen.naturalHeight*sw <= screen.naturalWidth*sh) {
      screen.style.transformOrigin = `50% ${dy}%`;
      screen.style.transform = 'scale(1.34)';
      box.style.clipPath = 'inset(0 round 27px)';
    }
  });
  enter(frame,0,0,55);
  const info = group(), cx = wide ? 1118 : 450;
  const rows = wrap(S.title,wide ? 6 : 12);
  rows.forEach((v,i)=>text(info,v,cx,(wide ? 206 : 52)+(i-(rows.length-1)/2)*122,wide ? 106 : 90,862));
  if (wide) trace(path(info,'M730 389H1506',line,5),0);
  text(info,S.label,cx,wide ? 490 : 1131,wide ? 71 : 83,845,a);
  enter(info,.09,wide ? 43 : 0,28);
});
