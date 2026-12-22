MG.register({
  "name": "flightmap",
  "zh": "飞线地图",
  "purpose": "Fly an arc between two map coordinates and count a figure at arrival.",
  "reveal": "destination",
  "settle": 1.7,
  "fields": {
    "image": {"type": "string", "max": 256},
    "origin": {"type": "string", "max": 6},
    "destination": {"type": "string", "max": 6},
    "x": {"type": "number", "min": 0, "max": 1, "note": "share of source image from top left"},
    "y": {"type": "number", "min": 0, "max": 1, "note": "share of source image from top left"},
    "toX": {"type": "number", "min": 0, "max": 1, "note": "share of source image from top left"},
    "toY": {"type": "number", "min": 0, "max": 1, "note": "share of source image from top left"},
    "value": {"type": "number", "min": 0, "max": 999999},
    "unit": {"type": "string", "max": 4},
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "flightmap",
    "line": "从西湾飞往东港，航程八千公里。",
    "image": "media/earth.jpg",
    "origin": "西湾",
    "destination": "东港",
    "x": 0.22,
    "y": 0.33,
    "toX": 0.79,
    "toY": 0.34,
    "value": 8000,
    "unit": "公里",
    "at": 0.32
  }
}, ({ S, wide, a, bg, fg, on, line, group, rect, path, dot, text, count, sv, img, tween, trace, enter, ease, at }) => {
  const map = group(), t = at(0), x = 16, y = wide ? 45 : 305;
  const width = wide ? 1010 : 868, height = wide ? 550 : 490;
  const picture = img(S.image,'',sv('foreignObject',{x,y,width,height},map));
  Object.assign(picture.style,{width:'100%',height:'100%',borderRadius:'36px'});
  rect(map,x,y,width,height,bg,36,{opacity:.22});
  const p = [x+S.x*width,y+S.y*height], q = [x+S.toX*width,y+S.toY*height];
  const mx = (p[0]+q[0])/2, my = (p[1]+q[1])/2;
  const d = `M${p}Q${mx} ${my+(my-y<138 ? 259 : -259)} ${q}`;
  for (const [color,r] of [[bg,19],[a,10]]) trace(path(map,d,color,r),t,.95);
  const trail = path(map,d,'none',0), length = trail.getTotalLength();
  const spark = dot(map,0,0,18,fg,{stroke:bg,'stroke-width':5});
  tween(t,.95,u=>{
    const point = trail.getPointAtLength(length*ease(u));
    spark.setAttribute('cx',point.x);
    spark.setAttribute('cy',point.y);
  });
  dot(map,...p,20,fg,{stroke:bg,'stroke-width':7});
  const arrival = group(map);
  dot(arrival,...q,36,'none',{stroke:a,'stroke-width':5});
  dot(arrival,...q,23,a,{stroke:bg,'stroke-width':7});
  enter(arrival,t+.56,0,0);
  enter(map,0,0,31);
  const info = group(), cx = wide ? 1330 : 450;
  const start = group(), end = group(info);
  if (wide) {
    text(start,S.origin,cx,87,72,505);
    trace(path(start,`M${cx} 152v71m-21 -20l21 21 21 -21`,a,8),t);
  } else {
    text(start,S.origin,450,102,97,833);
    path(start,'M85 224H815',line,6);
  }
  const cy = wide ? 308 : 929;
  rect(end,cx-(wide ? 248 : 341),cy-68,wide ? 496 : 682,136,a,28);
  text(end,S.destination,cx,cy,89,wide ? 456 : 638,on);
  count(info,S.value,cx,wide ? 468 : 1095,wide ? 132 : 148,wide ? 508 : 838,t+.65,.93,fg,' '+S.unit);
  enter(start,0,0,-30);
  enter(info,t+.49,0,35);
});
