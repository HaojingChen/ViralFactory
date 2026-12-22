MG.register({
  "name": "namecard",
  "zh": "人物名片",
  "purpose": "Introduce a person with a framed photo, role and key points.",
  "reveal": "items",
  "settle": 0.62,
  "fields": {
    "image": {"type": "string", "max": 256},
    "name": {"type": "string", "max": 7},
    "role": {"type": "string", "max": 12},
    "items": {
      "type": "array",
      "min": 2,
      "max": 3,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 12},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "namecard",
    "line": "阿岚是工艺员，负责检查设备、记录温度和整理样品。",
    "image": "media/lab.jpg",
    "name": "阿岚",
    "role": "实验室工艺员",
    "items": [{"label": "检查设备"}, {"label": "记录温度"}, {"label": "整理样品"}]
  }
}, ({ S, wide, w, fg, a, bg, on, line, group, rect, path, text, at, enter, trace, sv, img }) => {
  const frame = group(), info = group(), width = wide ? 637 : 866, height = wide ? 587 : 501;
  rect(frame,38,36,width,height,a,32);
  const box = sv('foreignObject',{x:12,y:10,width,height},frame);
  const photo = img(S.image,'',box);
  Object.assign(photo.style,{width:'100%',height:'100%',objectFit:'cover',borderRadius:'32px'});
  enter(frame,0,-54,0);
  const x = wide ? 746 : 30, widthText = w-x-25;
  text(info,S.name,x,wide ? 97 : 651,wide ? 144 : 115,widthText,fg,'start');
  text(info,S.role,x,wide ? 237 : 770,wide ? 71 : 63,widthText,a,'start');
  const top = wide ? 321 : 853;
  trace(path(info,`M${x} ${top}h${widthText}`,line,5),.03);
  enter(info,.08,0,38);
  const gap = ((wide ? 638 : 1200)-top)/S.items.length;
  S.items.forEach(({label},i)=>{
    const g = group(), cy = top+gap*(i+.5);
    rect(g,x,cy-32,88,64,a,15);
    text(g,'0'+(i+1),x+44,cy,45,66,on);
    text(g,label,x+122,cy,wide ? 60 : 65,widthText-122,fg,'start');
    enter(g,at(i),45,0);
  });
});
