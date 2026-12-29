/* Texture delle mattonelle, comune a tutte le pagine: compone le lastre di texture/ in una griglia con le fughe.
   o.files: nomi delle lastre (senza .jpg); o.cols, o.rows: lastre nella griglia; o.tw, o.th: misure di una lastra in metri
   (le lastre 60 x 120 sono verticali nel file e qui vengono girate in orizzontale); o.base: colore finché caricano;
   o.grout: colore delle fughe; o.fuga: loro spessore in pixel (2.2 se manca); o.aniso; o.onload: chiamata quando la texture è pronta. Il repeat lo imposta chi la usa. */
function lastreTex(o){
  const W=2048,pxm=W/(o.cols*o.tw),H=Math.round(o.rows*o.th*pxm),tw=W/o.cols,th=H/o.rows;
  const c=document.createElement('canvas');c.width=W;c.height=H;
  const g=c.getContext('2d');g.fillStyle=o.base;g.fillRect(0,0,W,H);
  const joints=()=>{
    const f=o.fuga||2.2;g.fillStyle=o.grout;
    for(let i=0;i<=o.cols;i++)g.fillRect(i*tw-f/2,0,f,H);
    for(let j=0;j<=o.rows;j++)g.fillRect(0,j*th-f/2,W,f);
  };
  joints();
  const t=new THREE.CanvasTexture(c);
  t.wrapS=t.wrapT=THREE.RepeatWrapping;t.encoding=THREE.sRGBEncoding;t.anisotropy=o.aniso||8;
  if(location.protocol==='file:')return t;            /* aperta come file locale: il browser non consente le immagini, resta la tinta unita */
  Promise.all(o.files.map(f=>new Promise(ok=>{
    const im=new Image();im.onload=()=>ok(im);im.onerror=()=>ok(null);im.src='texture/'+f+'.jpg';
  }))).then(ims=>{
    ims=ims.filter(Boolean);if(!ims.length)return;
    for(let j=0;j<o.rows;j++)for(let i=0;i<o.cols;i++){
      const im=ims[(i+j*(o.cols>2?3:2)+(j>>1))%ims.length],half=(i+j)%2?Math.PI:0,land=o.tw>o.th;
      g.save();g.translate((i+0.5)*tw,(j+0.5)*th);g.rotate(half+(land?Math.PI/2:0));
      const w=land?th:tw,h=land?tw:th;g.drawImage(im,-w/2,-h/2,w,h);g.restore();
    }
    joints();t.needsUpdate=true;if(o.onload)o.onload();
  });
  return t;
}
const PAVIMENTO_GC07={files:['gc07-1','gc07-2','gc07-3','gc07-4'],cols:4,rows:4,tw:0.6,th:0.6,base:'rgb(234,231,224)',grout:'rgb(204,200,192)'};
