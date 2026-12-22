/* Optional dependency-free Node test: URLs in speaker text become links once the line is complete.
 * Run from the repository root: node tests/player_links.js
 */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
class Element {
  constructor(tag){
    this.tag=tag;this.children=[];this.hidden=false;this.checked=true;this.textContent="";
    this.scrollTop=0;this.clientHeight=340;this.scrollHeight=340;
    this.classList={toggle(){},add(){}};
  }
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;this.textContent=items.map(n=>n.textContent).join("");}
  contains(el){return el===this||this.children.some(c=>c.contains(el));}
  addEventListener(){}
  setAttribute(k,v){this[k]=v;}
}
const ids=Object.fromEntries(["screen","bubble","pause-at-note","speed","notes","seek","count","prev","next","play","fast","reset"].map(id=>[id,new Element(id)]));
ids.speed.value=4;
const url="https://example.com/live.html?demo=1";
const evt=[{speaker:"A",text:"見て: "+url+"。次へ"},
           {speaker:"B",text:"no link here"},
           {speaker:"C",text:"javascript:alert(1) と https:// だけ"}];
let id=0,queue=new Map();
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../assets/replay.js"),"utf8"),{
  window:{PLATON_EVENTS:evt},document:{documentElement:{lang:"ja"},getElementById:k=>ids[k],createElement:t=>new Element(t)},
  setTimeout:(fn,delay)=>{queue.set(++id,{fn,delay});return id;},clearTimeout:k=>queue.delete(k),
  requestAnimationFrame:()=>{throw Error("unexpected scroll animation");},cancelAnimationFrame(){}});
const lines=()=>ids.screen.children.filter(n=>/^line/.test(n.className));
// The first line is still streaming at the start: plain text, no link yet.
assert.equal(lines()[0].children.length,0);
ids.seek.oninput({target:{value:"2"}});
const [first,second,third]=lines();
const links=first.children.filter(n=>n.tag==="a");
assert.equal(links.length,1);
assert.equal(links[0].href,url);assert.equal(links[0].textContent,url);
assert.equal(links[0].target,"_blank");assert.equal(links[0].rel,"noopener");
assert.equal(first.textContent,evt[0].text); // the visible text is unchanged
assert.equal(second.children.length,0);assert.equal(second.textContent,"no link here");
assert.equal(third.children.filter(n=>n.tag==="a").length,0); // only http(s) with a host
console.log("Player links OK: http(s) URLs become links after the line completes; text unchanged; other schemes stay text.");
