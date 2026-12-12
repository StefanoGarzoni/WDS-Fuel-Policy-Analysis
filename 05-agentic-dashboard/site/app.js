const $=s=>document.querySelector(s),it=document.documentElement.lang==='it',fmt=(x,n=3)=>Number(x).toFixed(n).replace('.',it?',':'.')
const header=$('header'),menu=$('#menu')
function toggle(on){header.classList.toggle('open',on);menu.setAttribute('aria-expanded',on);menu.textContent=on?'×':'☰'}
menu.onclick=()=>toggle(!header.classList.contains('open'))
document.addEventListener('click',e=>{if(e.target!==menu)toggle(false)})
document.addEventListener('keydown',e=>{if(e.key==='Escape')toggle(false)})
const links=[...document.querySelectorAll('nav a')]
function track(){
 const active=links.filter(a=>$(a.hash).getBoundingClientRect().top<=innerHeight*.42).pop()
 links.forEach(a=>a.classList.toggle('active',a===active))
 $('#lang').hash=active?.hash||'home'
}
addEventListener('scroll',track,{passive:true});track()
function group(id,fn){
 const buttons=[...$(id).children]
 buttons.forEach((b,i)=>b.onclick=()=>{buttons.forEach(x=>x.setAttribute('aria-pressed',x===b));fn(i)})
 fn(0)
}
let mode=0
const chart=$('#chart'),slider=$('#month')
function draw(){
 const w=chart.clientWidth,h=chart.clientHeight,m=+slider.value,x=i=>35+(w-55)*i/83,y=v=>10+(2.3-v)*(h-39)/1.2
 let svg=''
 for(let i=11;i<=23;i+=3)svg+='<path stroke="#ccd6ec" d="M35 '+y(i/10)+'H'+(w-18)+'"/><text x="0" y="'+(y(i/10)+4)+'">'+fmt(i/10,1)+'</text>'
 for(let i=0;i<7;i++)svg+='<text x="'+x(i*12)+'" text-anchor="middle" y="'+(h-5)+'">'+(2019+i)+'</text>'
 svg+='<path stroke="#67749d" stroke-dasharray="4 4" d="M'+x(m)+' 5V'+(h-26)+'"/>'
 prices[mode].forEach((a,i)=>{
 let c=i?'#9652d9':'#215aed'
 svg+='<polyline fill="none" stroke="'+c+'" stroke-width="2.6" points="'+a.map((v,j)=>x(j)+','+y(v)).join(' ')+'"/><circle fill="'+c+'" stroke="white" stroke-width="2" r="5" cx="'+x(m)+'" cy="'+y(a[m])+'"/>'
 })
 chart.innerHTML='<svg width="100%" height="100%" aria-hidden="true">'+svg+'</svg>'
 const date=new Date(2019,m,1).toLocaleDateString(it?'it-IT':'en-GB',{month:'short',year:'numeric'})
 $('#readout').textContent=date+'   ·   '+(it?'Benzina ':'Petrol ')+fmt(prices[mode][0][m],4)+'   ·   '+(it?'Gasolio ':'Diesel ')+fmt(prices[mode][1][m],4)
 slider.setAttribute('aria-valuetext',$('#readout').textContent)
}
slider.oninput=draw
chart.onpointermove=chart.onclick=e=>{if(e.type==='pointermove'&&e.pointerType!=='mouse')return;slider.value=Math.round((e.clientX-chart.getBoundingClientRect().left-35)*83/(chart.clientWidth-55));draw()}
new ResizeObserver(draw).observe(chart)
group('#service',i=>{mode=i;draw()})
group('#fuel',f=>{
 $('#bars').innerHTML=[1,4,12,1,3,6].map((n,i)=>{
 const [model,b,a]=scores[i%3+3*f+(i>=3?6:0)]
 const unit=(it?['settimana','settimane','mese','mesi']:['week','weeks','month','months'])[(i>=3?2:0)+(n===1?0:1)]
 const bar=(v,j)=>'<div class="bar"><i style="width:'+v*5+'%"></i><b aria-label="'+(it?'Fase ':'Phase ')+(j?'4.5':'4')+' '+fmt(v)+'">'+fmt(v)+'</b></div>'
 return '<div class="pair"><div>'+n+' '+unit+'<small>'+model.trim().split(' ')[0].replace('TimesFM','TimesFM ').replace('Chronos2','Chronos-2')+'</small></div><div>'+bar(a,0)+bar(b,1)+'</div></div>'
 }).join('')
})
document.querySelectorAll('.source').forEach(a=>{a.target='_blank';a.rel='noopener';a.title=it?'GitHub · Repository privata':'GitHub · Private repository'})
