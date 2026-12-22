MG.register({
  "name": "ticker",
  "zh": "行情卡",
  "purpose": "Pair a price and signed percentage change with a sparkline.",
  "reveal": "value",
  "settle": 1.7,
  "fields": {
    "title": {"type": "string", "max": 16},
    "value": {"type": "number", "min": 0, "max": 99999999},
    "unit": {"type": "string", "max": 6},
    "change": {"type": "number", "min": -100, "max": 9999, "note": "signed percent"},
    "series": {"type": "array", "min": 3, "max": 48, "of": {"type": "number", "min": -99999999, "max": 99999999}},
    "up": {"type": "string", "max": 5, "enum": ["red", "green"], "optional": true, "note": "default red"},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "ticker",
    "line": "海风指数收在八百六十三点四，涨了百分之四点二。",
    "title": "海风指数",
    "value": 863.4,
    "unit": "点",
    "change": 4.2,
    "series": [816, 820, 810, 824, 827, 832, 821, 835, 849, 847, 854, 843, 845, 856, 863.4]
  }
}, ({ S, wide, w, a, fg, line, light, group, rect, dot, path, text, count, enter, at, tween, ease, afterFit, D }) => {
  const up = S.change >= 0, red = up === (S.up !== 'green');
  const color = S.change === 0 || D.style === 'bold' ? a : red ? (light ? '#bf263c' : '#ff6860') : (light ? '#007953' : '#39e599');
  const head = group(), price = group(), plot = group(), delta = group(), start = at(0);
  const x = wide ? 24 : 14, y = wide ? 129 : 68;
  rect(head,x,y-37,14,74,a,6);
  text(head,S.title,x+43,y,wide ? 81 : 100,wide ? 570 : 825,fg,'start');
  enter(head,0,-42,0);
  const unitWidth = Math.max(91,Array.from(S.unit).length*47);
  const amount = count(price,S.value,x,y+(wide ? 181 : 215),wide ? 157 : 252,wide ? 510 : 860-unitWidth,start,1.08,fg,'','start');
  const unit = text(price,S.unit,0,y+(wide ? 207 : 249),wide ? 64 : 82,wide ? 116 : unitWidth,fg,'start');
  afterFit(()=>unit.setAttribute('x',x+amount.getComputedTextLength()+20));
  enter(price,start);
  const dy = wide ? 494 : 506;
  if (!S.change) rect(delta,26,dy-8,68,16,color);
  else path(delta,up ? 'M26 '+(dy+26)+' l34 -57 34 57Z' : 'M26 '+(dy-26)+' l34 57 34 -57Z',color,3,color);
  count(delta,Math.abs(S.change),115,dy,wide ? 92 : 125,wide ? 480 : 750,start+.2,.94,color,'%','start');
  enter(delta,start+.2);
  const left = wide ? 740 : 28, top = wide ? 108 : 659, width = w-left-44, height = wide ? 409 : 477;
  const min = Math.min(...S.series), range = Math.max(...S.series)-min;
  const pts = S.series.map((v,i)=>[left+width*i/(S.series.length-1),top+height*(range ? 1-(v-min)/range : .5)]);
  for(let i=0;i<5;i++) path(plot,'M'+left+' '+(top+i*height/4)+'h'+width,line,3,'none',{'stroke-dasharray':'9 13'});
  const d = 'M'+pts.join(' L'), bottom = top+height+30;
  const area = path(plot,d+' V'+bottom+' H'+left+'Z','none',0,color,{opacity:.12});
  const curve = path(plot,d,color,13);
  const pin = dot(plot,0,0,17,color,{stroke:fg,'stroke-width':6});
  enter(plot,0,0,20);
  tween(start,1.62,q=>{
    const t = ease(q)*(pts.length-1), i = Math.min(Math.floor(t),pts.length-2);
    const x = left+width*ease(q), y = pts[i][1]+(t-i)*(pts[i+1][1]-pts[i][1]);
    pin.setAttribute('transform','translate('+x+' '+y+')');
    curve.setAttribute('d','M'+pts.slice(0,i+1).join(' L')+' L'+x+','+y);
    area.setAttribute('d',curve.getAttribute('d')+' V'+bottom+' H'+left+'Z');
    for(const node of [pin,area,curve]) node.style.visibility = q ? 'visible' : 'hidden';
  });
});
