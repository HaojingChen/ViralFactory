MG.register({
  "name": "splitscreen",
  "zh": "分屏",
  "purpose": "Reveal two to four labelled pictures side by side or stacked.",
  "reveal": "items",
  "settle": 0.7,
  "fields": {
    "items": {
      "type": "array",
      "min": 2,
      "max": 4,
      "of": {
        "type": "object",
        "fields": {
          "image": {"type": "string", "max": 256},
          "label": {"type": "string", "max": 8},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "splitscreen",
    "line": "先看曝光室，再看检测台。",
    "items": [{"label": "曝光室", "image": "media/room.jpg"}, {"label": "检测台", "image": "media/lab.jpg"}]
  }
}, ({ S, wide, w, h, a, on, fg, panel, line, group, rect, text, at, enter, sv, img, tween, ease }) => {
  const n = S.items.length, gap = 24;
  S.items.forEach((item,i)=>{
    const cols = n===4 ? 2 : wide ? n : 1, rows = n/cols;
    const width = (w+gap)/cols-gap, height = (h+gap)/rows-gap;
    const x = (i%cols)*(width+gap), y = Math.floor(i/cols)*(height+gap);
    const g = group(), t = at(i), bar = height<400 ? 76 : 104;
    rect(g,x,y,width,height,panel,21,{stroke:line,'stroke-width':3});
    const box = sv('foreignObject',{x,y,width,height:height-bar},g);
    const pic = img(item.image,'',box,item.focus || [.5,.5]);
    Object.assign(pic.style,{width:'100%',height:'100%',objectFit:'cover',borderRadius:'21px 21px 0 0'});
    tween(0,.55,q=>{ pic.style.clipPath = `inset(0 0 ${100*(1-ease(q))}% 0)`; });
    const tag = group(g);
    const cy = y+height-bar/2;
    rect(tag,x+16,cy-26,67,52,a,13);
    text(tag,'0'+(i+1),x+49,cy,38,52,on);
    text(tag,item.label,x+109,cy,bar*.66,width-128,fg,'start');
    enter(tag,t,0,24);
    enter(g,0,wide ? 33 : 0,wide ? 0 : 40);
  });
});
