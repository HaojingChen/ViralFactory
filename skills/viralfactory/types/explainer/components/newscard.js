MG.register({
  "name": "newscard",
  "zh": "新闻标题卡",
  "purpose": "Lead with a dated headline and reveal the key sentence.",
  "reveal": "highlight",
  "settle": 0.85,
  "fields": {
    "source": {"type": "string", "max": 14},
    "date": {"type": "string", "max": 16},
    "title": {"type": "string", "max": 24},
    "highlight": {"type": "string", "max": 22},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "newscard",
    "line": "旧码头变成了夜间书市，每周五开放到午夜。",
    "source": "湾岸手记",
    "date": "06 / 12",
    "title": "旧码头变身夜间书市",
    "highlight": "每周五开放到午夜",
    "at": 1.25
  }
}, ({ S, wide, w, h, fg, a, on, line, soft, panel, group, text, path, rect, enter, trace, tween, ease, at, wrap }) => {
  const mast = group(), headline = group(), lead = group();
  const left = wide ? 436 : 24;
  const width = w-left-(wide ? 48 : 24);
  // Wide edition has a coloured spine. On a phone the same folded corner caps a horizontal band.
  if (wide) {
    rect(mast,20,42,329,564,a,18);
    path(mast,'M235 42H350V157Z',panel,0,panel);
    path(mast,'M235 42V157H350Z',on,0,on);
    const sources = wrap(S.source,7);
    sources.forEach((v,i)=>text(mast,v,184,294+(i-(sources.length-1)/2)*71,62,287,on));
    rect(mast,55,398,258,5,on);
    const dates = wrap(S.date,8);
    dates.forEach((v,i)=>text(mast,v,184,493+(i-(dates.length-1)/2)*59,47,275,on));
  } else {
    rect(mast,14,17,872,265,a,18);
    path(mast,'M788 17H886V115Z',panel,0,panel);
    path(mast,'M788 17V115H886Z',on,0,on);
    text(mast,S.source,60,95,86,696,on,'start');
    text(mast,S.date,60,215,57,763,on,'start');
  }
  enter(mast,0,wide ? -68 : 0,wide ? 0 : -60);
  trace(path(headline,`M${left} ${wide ? 61 : 340}h${width}`,a,8),.04,.65);
  const rows = wrap(S.title,wide ? 8 : 6).flatMap(v=>wide ? [v] : wrap(v,10));
  rows.forEach((v,i)=> {
    const g = group(headline);
    text(g,v,left,(wide ? 267 : 610)+(i-(rows.length-1)/2)*(wide ? 161 : Math.min(193,466/rows.length)),wide ? 143 : Math.min(171,409/rows.length),width,fg,'start');
    enter(g,.06+i*.13,0,61);
  });
  const t = at(0), ly = wide ? 526 : 1017;
  const lines = wrap(S.highlight,wide ? 18 : 8), size = wide ? 66 : 94;
  const strip = rect(lead,left,ly-53,width,105,a,8);
  const height = lines.length*size*1.24+46;
  strip.setAttribute('height',height);
  strip.setAttribute('y',ly-height/2);
  tween(t,.56,q=>strip.setAttribute('width',width*ease(q)));
  const copy = group(lead);
  lines.forEach((v,i)=>text(copy,v,left+32,ly+(i-(lines.length-1)/2)*size*1.24,size,width-64,on,'start'));
  enter(copy,t+.18,30,0);
  path(headline,`M${left} ${wide ? 623 : 1185}h${width}`,line,4);
});
