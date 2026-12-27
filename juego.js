/* Reglas del juego, separadas para poder probarlas.
   f: velas futuras [t,a,max,min,c] con entrada = 100. dir: 1 compra, -1 venta. */
function resolver(f,dir,sl,tp){const s=100*(1-dir*sl/100),t=100*(1+dir*tp/100);
 for(let i=0;i<f.length;i++){const[,a,hi,lo]=f[i];
  if(dir>0?a<=s:a>=s)return{t:'sl',i,p:dir*(a-100),r:dir*(a-100)/sl}; // salto: cierra a peor precio
  if(dir>0?lo<=s:hi>=s)return{t:'sl',i,p:-sl,r:-1}; // si toca los dos, cuenta el stop
  if(dir>0?hi>=t:lo<=t)return{t:'tp',i,p:tp,r:tp/sl}}
 const c=f[f.length-1][4];return{t:'tiempo',i:f.length-1,p:dir*(c-100),r:dir*(c-100)/sl}}
function niveles(v){const giros=[];for(let i=3;i<v.length-3;i++){const w=v.slice(i-3,i+4);if(v[i][2]===Math.max(...w.map(k=>k[2])))giros.push(v[i][2]);if(v[i][3]===Math.min(...w.map(k=>k[3])))giros.push(v[i][3])}
 const tol=v[v.length-1][4]*.02,z=giros.map(g=>{const c=giros.filter(x=>Math.abs(x-g)<tol);return{n:c.length,y:c.reduce((a,b)=>a+b,0)/c.length}}).sort((a,b)=>b.n-a.n),r=[];for(const q of z)if(q.n>1&&r.every(y=>Math.abs(y-q.y)>tol*2)&&r.length<3)r.push(q.y);return r}
if(typeof module!=='undefined')module.exports={resolver,niveles};
