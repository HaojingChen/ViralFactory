MG.register({
  "name": "document",
  "zh": "文件公告",
  "purpose": "Highlight a clause in a notice, with an optional stamp.",
  "reveal": "highlight",
  "settle": 1.15,
  "fields": {
    "title": {"type": "string", "max": 16},
    "body": {"type": "string", "max": 32},
    "highlight": {"type": "string", "max": 20},
    "stamp": {"type": "string", "max": 4, "optional": true},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "document",
    "line": "观测站恢复开放，每晚只接待二十人。",
    "title": "观测站开放通知",
    "body": "本周起恢复夜间观测，来访请提前预约。",
    "highlight": "每晚限二十人",
    "at": 1.25,
    "stamp": "已核准"
  }
}, ({ S, wide, w, h, fg, bg, a, b, on, mix, panel, group, text, path, rect, dot, enter, tween, ease, at, wrap }) => {
  const page = group(), sheet = mix(fg,8), shadow = mix(a,38);
  const left = wide ? 122 : 15, width = w-2*left, height = h-75, fold = wide ? 80 : 72;
  const x = left+(wide ? 66 : 44), right = w-left, end = right-(wide ? 65 : 44);
  rect(page,left+23,61,width,height,shadow,14);
  path(page,`M${left} 26H${right-fold}l${fold} ${fold}V${26+height}H${left}Z`,mix(fg,34),3,sheet);
  path(page,`M${right-fold} 26v${fold}h${fold}Z`,a,1,a);
  const ty = wide ? 132 : 166;
  const headings = wide ? [S.title] : wrap(S.title,8);
  headings.forEach((v,i)=>text(page,v,wide ? x : w/2,ty+(i-(headings.length-1)/2)*91,
    wide ? 83 : 100,width-(wide ? 183 : 127),fg,wide ? 'start' : 'middle'));
  rect(page,x,ty+(wide ? 84 : 121),end-x,6,a);
  rect(page,x,ty+(wide ? 101 : 138),end-x,2,a);
  const lines = wrap(S.body,wide ? 23 : 10).flatMap(v=>wide ? [v] : wrap(v,11));
  const copy = group(page), space = wide ? 64 : Math.min(105,309/lines.length);
  lines.forEach((v,i)=>text(copy,v,x,(wide ? 321 : S.stamp ? 487 : 553)+(i-(lines.length-1)/2)*space,wide ? 53 : Math.min(78,space*.91),
    end-x,mix(fg,85),'start','fb',600));
  enter(page,0,0,75,.54);
  enter(copy,.11,0,21);
  const mark = group(page), t = at(0), y = wide ? 479 : S.stamp ? 765 : 938, mw = wide ? 901 : end-x;
  const stripes = wrap(S.highlight,wide ? 20 : 10);
  stripes.forEach((v,i)=>{
    const cy = y+(i-(stripes.length-1)/2)*96;
    const stroke = rect(mark,x-9,cy-43,mw,96,a,5);
    tween(t+i*.14,.48,q=>stroke.setAttribute('width',mw*ease(q)));
    const label = text(mark,v,x+14,cy,wide ? 67 : 82,mw-45,on,'start');
    enter(label,t+.16+i*.14,24,0);
  });
  if (S.stamp) {
    const seal = group(page), cx = wide ? end-103 : end-142, cy = wide ? 468 : 1011, r = wide ? 101 : 120;
    const color = b === fg ? a : b;
    for (const rad of [r,r-14]) dot(seal,0,0,rad,'none',{stroke:color,'stroke-width':rad===r ? 7 : 2});
    for (const dy of [-1,1]) rect(seal,-r*.51,dy*r*.39,1.02*r,4,color);
    text(seal,S.stamp,0,0,r*.47,r*1.66,color);
    tween(t+.57,.43,q=>{
      const k = 1+.55*(1-ease(q))-.09*Math.sin(q*Math.PI);
      seal.setAttribute('transform',`translate(${cx} ${cy}) rotate(-14) scale(${k})`);
      seal.setAttribute('opacity',ease(q));
    });
  }
});
