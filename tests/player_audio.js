/* Optional dependency-free Node test of recorded audio.
 * Audio, DOM and timers are test doubles: no sound is played and no browser is used.
 * Run from the repository root: node tests/player_audio.js
 */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
class Element {
  constructor(tag){
    this.tag=tag;this.children=[];this.hidden=false;this.checked=true;this.value="";this.listeners={};
    this.scrollTop=0;this.clientHeight=340;this.scrollHeight=340;
    this.classList={toggle(){},add(){}};
  }
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;}
  contains(el){return el===this||this.children.some(c=>c.contains(el));}
  addEventListener(k,fn){this.listeners[k]=fn;}
  setAttribute(k,v){this[k]=v;}
  find(test){for(const c of this.children){if(test(c))return c;const f=c.find(test);if(f)return f;}return null;}
}
const defaults=[
  {speaker:"A",text:"一つ目",commentary:"注釈",audio:{text:"b1",commentary:"n1"}},
  {speaker:"B",text:"音声なし",commentary:"音声なしの注釈"},
  {speaker:"A",text:"三つ目",audio:{text:"b3"}}];
function open(events=defaults){
  const ids=Object.fromEntries(["screen","bubble","pause-at-note","speed","notes","seek","count","prev","next","play","fast","reset"].map(id=>[id,new Element(id)]));
  const controls=new Element("div"),field=new Element("fieldset");
  ids.speed.value="1";ids.speed.parentElement=field;field.parentElement=controls;
  const p={ids,queue:new Map(),sources:[],audio:null};let id=0;
  class Audio{
    constructor(){p.audio=this;this.playing=false;}
    set src(v){this.file=v;p.sources.push(v);}
    play(){this.playing=true;return {catch:fn=>{this.reject=fn;},then(){return this;}};}
    pause(){this.playing=false;}
  }
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../assets/replay.js"),"utf8"),{
    window:{PLATON_EVENTS:events,Audio,BroadcastChannel:class{constructor(){p.channel=this;p.posted=0;}postMessage(){p.posted++;}},addEventListener:(k,fn)=>{p[k]=fn;}},Promise:{resolve:v=>v},
    document:{documentElement:{lang:"ja"},getElementById:k=>ids[k],createElement:t=>new Element(t)},
    setTimeout:(fn,delay)=>{p.queue.set(++id,{fn,delay});return id;},clearTimeout:k=>p.queue.delete(k),
    requestAnimationFrame(){},cancelAnimationFrame(){}});
  p.get=k=>controls.find(e=>e.id===k);
  p.end=()=>{assert.ok(p.audio.playing,"expected sound");p.audio.playing=false;p.audio.onended();};
  p.tick=()=>{const [k,t]=p.queue.entries().next().value;p.queue.delete(k);t.fn();};
  return p;
}
// Off by default, no voice selectors.
let p=open();
assert.equal(p.get("speech").checked,false);assert.equal(p.get("speech-voice-0"),null);
p.ids.play.onclick();p.tick();assert.equal(p.sources.length,0);
// Body, pause at commentary, commentary.
p=open();p.get("speech").checked=true;p.get("speech-note").checked=true;
p.ids.play.onclick();assert.deepEqual(p.sources,["b1"]);
// Pausing keeps the position: the same source is not loaded again. A late rejection is ignored.
const late=p.audio.reject;
p.ids.play.onclick();assert.equal(p.audio.playing,false);late();assert.equal(p.get("speech").checked,true);
p.ids.play.onclick();assert.equal(p.audio.playing,true);assert.deepEqual(p.sources,["b1"]);
// Speed applies without restarting.
p.ids.speed.value="2";p.ids.speed.listeners.change();
assert.equal(p.audio.playbackRate,2);assert.equal(p.audio.playing,true);assert.deepEqual(p.sources,["b1"]);
p.end();assert.equal(p.ids.play.title,"再生");
p.ids.play.onclick();assert.deepEqual(p.sources,["b1","n1"]);p.end();p.tick();
// An event without audio is typed and does not stop the sound of later ones.
assert.equal(p.sources.length,2);
p.ids["pause-at-note"].checked=false;
for(let i=0;i<9&&p.sources.length<3;i++)p.tick();
assert.equal(p.sources.at(-1),"b3");
// Fast forward is silent; seeking restarts the clip; leaving stops.
p.ids.fast.onclick();assert.equal(p.audio.playing,false);
p.ids.seek.oninput({target:{value:"0"}});p.ids.play.onclick();assert.equal(p.sources.at(-1),"b1");
p.pagehide();assert.equal(p.audio.playing,false);
// The picture appears only after the sound of the text has ended, then the commentary follows.
const pictured=[{speaker:"A",text:"図の前に読む文",commentary:"注釈",images:[{src:"media/a.png",alt:"図"}],audio:{text:"b1",commentary:"n1"}}];
let q=open(pictured);const picture=()=>q.ids.screen.children.find(n=>n.className==="event-images");
const wait=()=>{assert.equal(q.queue.size,1);return [...q.queue.values()][0].delay;};
q.get("speech").checked=true;q.get("speech-note").checked=true;q.ids["pause-at-note"].checked=false;
q.ids.play.onclick();assert.equal(picture().hidden,true);
q.end();assert.equal(picture().hidden,false);assert.equal(q.ids.bubble.hidden,true);assert.equal(wait(),1800);
q.tick();assert.equal(q.ids.bubble.hidden,false);assert.deepEqual(q.sources,["b1","n1"]);
q.end();q.tick();assert.equal(q.ids.play.title,"再生");
q.ids.play.onclick();assert.equal(q.sources.at(-1),"b1");assert.equal(picture().hidden,true);
// Moving to an event shows everything; reading its text aloud hides the picture again.
q.ids.seek.oninput({target:{value:"0"}});assert.equal(picture().hidden,false);
q.ids.play.onclick();assert.equal(picture().hidden,true);
// If the sound fails, the picture waits for the reading time instead.
q.audio.onerror();while(wait()===22)q.tick();assert.equal(picture().hidden,true);assert.equal(wait(),7*80);
q.tick();assert.equal(picture().hidden,false);
// Silent, last event: pausing before the picture and playing again does not start over.
q=open(pictured);q.ids.notes.checked=false;q.ids.play.onclick();
while(wait()===22)q.tick();
q.ids.play.onclick();q.ids.play.onclick();assert.equal(wait(),7*80);
q.tick();assert.equal(picture().hidden,false);q.tick();assert.equal(q.ids.play.title,"再生");
q.ids.play.onclick();assert.equal(picture().hidden,true);assert.equal(wait(),22);
// A failure falls back to text.
p.ids.play.onclick();p.audio.onerror();
assert.equal(p.get("speech").checked,false);assert.equal(p.ids.play.title,"一時停止");
// One press plays everything from the top, with sound and without pausing at the commentary.
p=open();p.ids.notes.checked=false;p.ids.next.onclick();p.get("listen").onclick();
assert.equal(p.ids.count.textContent,"1 / 3");assert.equal(p.ids.notes.checked,true);assert.deepEqual(p.sources,["b1"]);
p.end();assert.deepEqual(p.sources,["b1","n1"]);assert.equal(p.ids.play.title,"一時停止");
p.get("listen").onclick();assert.equal(p.sources.at(-1),"b1");assert.equal(p.audio.playing,true);
// The text grows with the sound, stays where it was paused, and is complete when the sound ends.
p=open();const line=()=>p.ids.screen.children.filter(n=>/^line/.test(n.className)).at(-1).textContent;
p.get("listen").onclick();assert.equal(line(),"");
p.audio.duration=3;p.audio.currentTime=0.9;p.tick();assert.equal(line(),"一");
p.ids.play.onclick();assert.equal(p.queue.size,0);p.ids.play.onclick();assert.equal(line(),"一");assert.deepEqual(p.sources,["b1"]);
p.audio.currentTime=1.9;p.tick();assert.equal(line(),"一つ");p.end();assert.equal(line(),"一つ目");
// Moving to the same event and playing again types it from the start.
p.audio.currentTime=0;p.ids.seek.oninput({target:{value:"0"}});assert.equal(line(),"一つ目");p.ids.play.onclick();assert.equal(line(),"");
// Another record on the same site starts: this one stops, and its own start is announced.
assert.ok(p.posted>0);p.channel.onmessage();assert.equal(p.audio.playing,false);assert.equal(p.ids.play.title,"再生");
assert.equal(open([{speaker:"A",text:"音声なし"}]).get("listen"),null);
// Several voices: a selector per role, the first voice is the default, and changing it restarts the line.
const v=(a,b)=>[{voice:"甲",src:a},{voice:"乙",src:b}];
p=open([{speaker:"A",text:"一つ目",commentary:"注釈",audio:{text:v("a1","a2"),commentary:v("n1","n2")}},{speaker:"B",text:"二つ目",audio:{text:"b1"}}]);
assert.equal(p.get("speech-voice-0").value,"甲");assert.equal(p.get("speech-voice-1"),null);
p.get("listen").onclick();assert.deepEqual(p.sources,["a1"]);
p.get("speech-voice-0").value="乙";p.get("speech-voice-0").onchange();assert.deepEqual(p.sources,["a1","a2"]);assert.equal(p.audio.playing,true);
p.get("speech-note-voice").value="乙";p.end();assert.equal(p.sources.at(-1),"n2");p.end();p.tick();assert.equal(p.sources.at(-1),"b1");
console.log("Player audio OK: voice selection, one-press listening, off by default, no selectors, pause/resume position, commentary, speed, events without audio, fast forward, seek, leaving, failure.");
