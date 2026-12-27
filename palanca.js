/* Simulador de apalancamiento. Sin dependencias, para poder probarlo aparte.
   v: velas diarias [t,apertura,maximo,minimo,cierre]; L: multiplicador.
   La posicion se cierra a la fuerza cuando se pierde la mitad de lo puesto. */
const CORTE=.5,COMISION=.0045,INTERES=.08;
function palanca(v,L,dinero,dentro){
 let libre=dinero,pos=null,cierres=[],veto=false;const curva=[];
 v.forEach((k,i)=>{const[,a,,min,c]=k,quiere=dentro?dentro[i]:true;
  if(!quiere)veto=false;
  if(pos&&!quiere){libre=Math.max(0,pos.m+pos.u*(a-pos.p)-pos.coste-pos.u*a*COMISION);pos=null}
  if(!pos&&quiere&&!veto&&libre>0){
   // la comision sale del propio dinero; con x1 equivale a la del bot
   const m=L===1?libre*(1-COMISION):libre/(1+L*COMISION);pos={m,u:m*L/a,p:a,coste:0};libre=0}
  if(pos){
   pos.coste+=pos.m*(L-1)*INTERES/365;
   if(L>1){const corte=pos.p-(pos.m*(1-CORTE)-pos.coste)/pos.u;
    if(min<=corte){const s=Math.min(a,corte);libre=Math.max(0,pos.m+pos.u*(s-pos.p)-pos.coste-pos.u*s*COMISION);cierres.push(i);pos=null;veto=true}}}
  curva.push(pos?Math.max(0,pos.m+pos.u*(c-pos.p)-pos.coste):libre)});
 return{curva,cierres}}
function riesgo(v,L,dias){let n=0,mal=0;for(let i=0;i+dias<=v.length;i++){n++;if(palanca(v.slice(i,i+dias),L,1,null).cierres.length)mal++}return n?mal/n:0}
if(typeof module!=='undefined')module.exports={palanca,riesgo,COMISION};
