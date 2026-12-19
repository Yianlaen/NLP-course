"""The player owns the page. Only its off-screen canvas goes to the drawing worker."""

from base64 import b64encode

DRAWING = """
The app can animate examples. In a lesson, animation_js is a JavaScript function BODY for
one frame. Supply it when the student requests an animation, drawing or visual demonstration,
including follow-ups. Otherwise use "". Never say playback is unavailable or offer frames in prose.
The player supplies t from 0 to 1 over 7 seconds. Never redeclare t. Use plain Unicode for
English labels. Draw the full scene for any t, including endpoints. Use a clear, progressive demonstration of the same example.
Preserve the requested order of operations. Show the final state for the last 15%.
For a 2D linear combination a*u+b*v, output ONLY the JS call vectorSum([ux,uy],[vx,vy],a,b);
with numeric arguments. Pass the ORIGINAL unscaled vectors and separate coefficients (1 for
plain addition). This helper draws the axes, scales the vectors, slides the second arrow
to the tip of the first, then shows the sum. It handles timing and labels automatically.
Available: ctx (Canvas 2D, white 640x320 logical pixels, y down), Math, and these helpers:
  plane(ox,oy,scale) draws a grid, placing the origin at pixel (ox,oy), scale pixels/unit.
  arrow(x1,y1,x2,y2,color) and label(x,y,text,color) use MATH coordinates after plane,
  with y UP, endpoints absolute, labels left aligned. Choose a scale that fits everything.
Use most of the canvas, contrasting colors and concise labels. Remove stale labels as objects change.
Only synchronous drawing and math, under 3000 characters. No HTML, Markdown, imports, URLs,
DOM, messages, timers, external APIs, personal information, or private exercise solutions.
"""


def player_url(code):
    # Encode the complete worker as data. Generated text cannot close the player's script tag.
    worker = WORKER.replace("/*DRAW_FRAME*/", code)
    page = PLAYER.replace("WORKER_BYTES", b64encode(worker.encode()).decode())
    return "data:text/html;base64," + b64encode(page.encode()).decode()


WORKER = """
"use strict";
let ctx, labels;
onmessage = ({data}) => {
  if (data instanceof OffscreenCanvas) { ctx = data.getContext("2d"); return; }
  ctx.reset();
  ctx.scale(2, 2);
  ctx.fillStyle = "white";
  ctx.fillRect(0, 0, 640, 320);
  ctx.font = "20px sans-serif";
  ctx.fillStyle = "#183631";
  labels = [];
  draw(ctx, data);
  for (const paint of labels) paint();
  postMessage("done");
};

function draw(ctx, t) {
  let ox=0, oy=0, scale=1;
  const boxes=[], seen=new Set();
  function plane(x, y, s) {
    ox=x; oy=y; scale=s;
    if (!(s>0)) throw Error();
    const grid=s*Math.max(1,Math.ceil(20/s));
    ctx.save();
    for (let i=Math.ceil(-x/grid); i<=(640-x)/grid; i++) {
      ctx.fillStyle=i ? "#e3eaee" : "#637481";
      ctx.fillRect(x+i*grid,0,i ? 1 : 2,320);
    }
    for (let j=Math.ceil(-y/grid); j<=(320-y)/grid; j++) {
      ctx.fillStyle=j ? "#e3eaee" : "#637481";
      ctx.fillRect(0,y+j*grid,640,j ? 1 : 2);
    }
    ctx.restore();
  }
  function arrow(x1,y1,x2,y2,color="#126854") {
    const dx=(x2-x1)*scale, dy=(y1-y2)*scale, d=Math.hypot(dx,dy);
    if (d<1) return;
    ctx.save();
    ctx.translate(ox+x1*scale, oy-y1*scale);
    ctx.rotate(Math.atan2(dy,dx));
    ctx.fillStyle=color;
    const h=Math.min(14,d/2);
    ctx.fillRect(0,-2,d-h+1,4);
    ctx.beginPath(); ctx.moveTo(d,0); ctx.lineTo(d-h,h/2); ctx.lineTo(d-h,-h/2);
    ctx.fill(); ctx.restore();
  }
  function label(x,y,text,color="#183631") {
    const key=JSON.stringify([x,y,text]);
    if (seen.has(key)) return;
    seen.add(key);
    const w=ctx.measureText(text).width;
    const left=Math.max(4,Math.min(636-w,ox+x*scale));
    const base=oy-y*scale;
    const free=b=>b>=22 && b<=314 && Math.abs(b-oy-7)>13 &&
      boxes.every(([l,r,h])=>left>r+4 || left+w<l-4 || Math.abs(b-h)>=24);
    const bottom=[0,24,-24,48,-48,72,-72].map(d=>base+d).find(free) ?? base;
    boxes.push([left,left+w,bottom]);
    labels.push(()=>{
      ctx.save(); ctx.setTransform(2,0,0,2,0,0);
      ctx.font="20px sans-serif"; ctx.textAlign="left"; ctx.textBaseline="alphabetic";
      ctx.lineWidth=4; ctx.strokeStyle="white"; ctx.fillStyle=color;
      ctx.strokeText(text,left,bottom); ctx.fillText(text,left,bottom); ctx.restore();
    });
  }
  function vectorSum([x,y],[u,v],a=1,b=1) {
    const X=a*x, Y=a*y, U=b*u, V=b*v;
    const xs=[0,x,u,X,U,X+U], ys=[0,y,v,Y,V,Y+V];
    const l=Math.min(...xs), r=Math.max(...xs), bottom=Math.min(...ys), top=Math.max(...ys);
    const s=Math.min(440/(r-l),220/(top-bottom),95);
    plane(320-(l+r)*s/2,160+(top+bottom)*s/2,s);
    const p=Math.min(1,t/0.4), q=Math.max(0,Math.min(1,(t-0.4)/0.35));
    const A=x+(X-x)*p, B=y+(Y-y)*p, C=u+(U-u)*p, D=v+(V-v)*p;
    const coords=(i,j)=>"("+Number(i.toFixed(2))+", "+Number(j.toFixed(2))+")";
    arrow(0,0,A,B,"#1769aa");
    arrow(q*X,q*Y,q*X+C,q*Y+D,"#bf5015");
    label(A/2+9/s,B/2,coords(A,B),"#1769aa");
    label(q*X+C/2+9/s,q*Y+D/2,coords(C,D),"#bf5015");
    if (t>=0.75) {
      arrow(0,0,X+U,Y+V,"#126854");
      label(X+U+9/s,Y+V,coords(X+U,Y+V),"#126854");
    }
  }
  {
    /*DRAW_FRAME*/
  }
}
"""

PLAYER = """<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; worker-src blob:; base-uri 'none'; form-action 'none'">
<canvas width="1280" height="640" aria-label="Math animation"></canvas>
<button>Pause</button> <input type="range" min="0" max="1000" value="0" aria-label="Animation progress">
<output></output>
<script>
const canvas=document.querySelector("canvas"), play=document.querySelector("button");
const slider=document.querySelector("input"), statusText=document.querySelector("output");
canvas.style.cssText="display:block;width:100%;height:226px;object-fit:contain";
slider.style.width="60%";
let worker, timeout, frame, start, sent;
function stop() {
  cancelAnimationFrame(frame);
  clearTimeout(timeout);
  worker?.terminate();
  play.disabled=slider.disabled=true;
  statusText.textContent="Animation unavailable. See the written example.";
}
function render() {
  if (timeout) return;
  timeout=setTimeout(stop, 1500);
  sent=slider.valueAsNumber;
  worker.postMessage(sent/1000);
}
function tick() {
  slider.value=(performance.now()-start)/7;
  render();
  if (slider.valueAsNumber<1000) frame=requestAnimationFrame(tick);
  else { frame=0; play.textContent="Replay"; }
}
function pause() {
  cancelAnimationFrame(frame);
  frame=0;
  play.textContent="Play";
}
play.onclick=()=>{
  if (frame) return pause();
  if (slider.valueAsNumber===1000) slider.value=0;
  play.textContent="Pause";
  start=performance.now()-7*slider.valueAsNumber;
  tick();
};
slider.oninput=()=>{ pause(); render(); };
try {
  const bytes=Uint8Array.from(atob("WORKER_BYTES"), c=>c.charCodeAt(0));
  const url=URL.createObjectURL(new Blob([bytes],{type:"text/javascript"}));
  worker=new Worker(url);
  URL.revokeObjectURL(url);
  const surface=canvas.transferControlToOffscreen();
  worker.onerror=stop;
  worker.onmessage=()=>{
    clearTimeout(timeout); timeout=0;
    if (sent!==slider.valueAsNumber) render();
  };
  worker.postMessage(surface,[surface]);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) { pause(); render(); }
  else play.click();
} catch { stop(); }
</script>"""
