/* Optional dependency-free Node test of reading aloud.
 * Speech, DOM and timers are test doubles: no sound is played and no browser is used.
 * Run from the repository root: node tests/player_speech.js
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
function open(events,voices=[{voiceURI:"ja1",name:"ja1",lang:"ja-JP",localService:true},{voiceURI:"ja2",name:"ja2",lang:"ja-JP",localService:true},{voiceURI:"net",name:"net",lang:"ja-JP",localService:false}]){
  const ids=Object.fromEntries(["screen","bubble","pause-at-note","speed","notes","seek","count","prev","next","play","fast","reset"].map(id=>[id,new Element(id)]));
  const controls=new Element("div"),field=new Element("fieldset");
  ids.speed.value="1";ids.speed.parentElement=field;field.parentElement=controls;
  const p={ids,queue:new Map(),spoken:[],current:null,cancelled:0,pagehide:null};
  let id=0;
  const synth={getVoices:()=>voices,addEventListener(){},cancel(){p.cancelled++;const u=p.current;p.current=null;if(u)u.onerror();},
    speak(u){assert.equal(p.current,null,"two utterances at once");p.current=u;p.spoken.push(u.text);}};
  const Utterance=class{constructor(text){this.text=text;}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../assets/replay.js"),"utf8"),{
    window:{PLATON_EVENTS:events,speechSynthesis:synth,SpeechSynthesisUtterance:Utterance,addEventListener:(k,fn)=>{p[k]=fn;}},
    document:{documentElement:{lang:"ja"},getElementById:k=>ids[k],createElement:t=>new Element(t)},
    setTimeout:(fn,delay)=>{p.queue.set(++id,{fn,delay});return id;},clearTimeout:k=>p.queue.delete(k),
    requestAnimationFrame(){},cancelAnimationFrame(){}});
  p.get=k=>controls.find(e=>e.id===k);
  p.end=()=>{const u=p.current;assert.ok(u,"expected speech");p.current=null;u.onend();};
  p.tick=()=>{const [k,t]=p.queue.entries().next().value;p.queue.delete(k);t.fn();};
  p.delay=()=>{assert.equal(p.queue.size,1);return [...p.queue.values()][0].delay;};
  return p;
}
const events=[{speaker:"A",text:"一つ目",commentary:"注釈",hold_ms:3000},{speaker:"B",text:"二つ目",hold_ms:3000},{speaker:"A",text:"三つ目"}];

// Off by default: nothing is spoken.
let p=open(events);
assert.equal(p.get("speech").checked,false);
p.ids.play.onclick();for(let i=0;i<5&&p.ids.play.title==="一時停止";i++)p.tick();
assert.equal(p.spoken.length,0);

// Body, pause at the commentary, commentary, then the next speaker with another local voice.
p=open(events);
p.get("speech").checked=true;p.get("speech-note").checked=true;
p.ids.play.onclick();
assert.deepEqual(p.spoken,["一つ目"]);assert.equal(p.current.voice.voiceURI,"ja1");
p.end();
assert.equal(p.ids.bubble.hidden,false);assert.equal(p.ids.play.title,"再生");assert.equal(p.current,null);
p.ids.play.onclick();assert.equal(p.spoken.at(-1),"注釈");p.end();
assert.equal(p.delay(),500);p.tick();
assert.equal(p.spoken.at(-1),"二つ目");assert.equal(p.current.voice.voiceURI,"ja2");

// Pause stops the sound; resuming repeats the interrupted chunk.
p.ids.play.onclick();assert.equal(p.current,null);assert.equal(p.queue.size,0);
p.ids.play.onclick();assert.equal(p.spoken.at(-1),"二つ目");
p.end();assert.equal(p.delay(),500); // hold_ms is not added after speech

// Fast forward is silent; turning it off reads the current event.
p.ids.seek.oninput({target:{value:"1"}});p.ids.play.onclick();
let count=p.spoken.length;
p.ids.fast.onclick();assert.equal(p.current,null);assert.equal(p.delay(),0);assert.equal(p.spoken.length,count);
p.ids.fast.onclick();assert.equal(p.spoken.length,count+1);assert.equal(p.current.text,"二つ目");

// Speed changes the rate. Seeking and leaving the page stop the sound.
p.ids.speed.value="2";p.ids.speed.listeners.change();assert.equal(p.current.rate,2);
p.ids.seek.oninput({target:{value:"2"}});assert.equal(p.current,null);
p.ids.play.onclick();assert.equal(p.current.text,"三つ目");
p.pagehide();assert.equal(p.current,null);assert.equal(p.queue.size,0);

// The end stops; playing again starts from the top.
p.ids.play.onclick();p.end();p.tick();
assert.equal(p.ids.play.title,"再生");
p.ids.play.onclick();assert.equal(p.current.text,"一つ目");

// A speech failure falls back to silent playback.
p.ids.seek.oninput({target:{value:"1"}});p.ids.play.onclick();
const u=p.current;p.current=null;u.onerror();
assert.equal(p.get("speech").checked,false);assert.equal(p.ids.play.title,"一時停止");

// Without commentary there are no commentary controls. Network voices are never used.
p=open([{speaker:"A",text:"一つだけ"}]);
assert.equal(p.get("speech-note"),null);assert.equal(p.get("speech-note-voice"),null);
p.get("speech").checked=true;p.ids.play.onclick();p.end();assert.equal(p.delay(),500);
p=open(events,[{voiceURI:"net",name:"net",lang:"ja-JP",localService:false}]);
assert.equal(p.get("speech").disabled,true);
// Android reports ja_JP, among many other languages: Japanese is the default and comes first.
p=open(events,[{voiceURI:"as",name:"as",lang:"as_IN",localService:true},{voiceURI:"ja",name:"ja",lang:"ja_JP",localService:true}]);
p.get("speech").checked=true;p.ids.play.onclick();assert.equal(p.current.voice.voiceURI,"ja");
assert.deepEqual(p.get("speech-voice-0").children.map(o=>o.value),["ja","as"]);
console.log("Player speech OK: off by default, voices, commentary, pause/resume, hold, fast forward, speed, seek, leaving, end, failure, no commentary, local voices only.");
