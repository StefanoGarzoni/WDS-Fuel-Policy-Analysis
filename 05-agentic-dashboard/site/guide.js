const $=s=>document.querySelector(s),it=document.documentElement.lang==='it',fmt=(x,n=3)=>Number(x).toFixed(n).replace('.',it?',':'.'),T=(a,b)=>it?a:b
const book=$('dialog')
$('#contents').onclick=()=>book.showModal()
$('#close').onclick=()=>book.close()
book.addEventListener('click',e=>{if(e.target===book&&e.clientX<book.getBoundingClientRect().left||e.target===book&&e.clientX>book.getBoundingClientRect().right)book.close()})
const links=[...document.querySelectorAll('nav a')]
function track(){
 const el=document.documentElement
 $('.progress').style.width=100*scrollY/Math.max(1,el.scrollHeight-innerHeight)+'%'
 if($('#home')){
  const active=links.filter(a=>$(a.hash).getBoundingClientRect().top<=innerHeight*.42).pop()
  links.forEach(a=>a.classList.toggle('active',a===active))
  $('#lang').hash=active?.hash||'home'
 }
}
addEventListener('scroll',track,{passive:true});track()
function group(id,fn){
 const bs=[...$(id).children]
 bs.forEach((b,i)=>b.onclick=()=>{bs.forEach(x=>x.setAttribute('aria-pressed',x===b));fn(i)})
 fn(0)
}
const fuelNames=it?['Benzina','Gasolio']:['Petrol','Diesel']
function ladder(rows,max,min=0,unit='€',round=2){
 const r=100/(max+min)
 return '<div class="ladder">'+rows.map(([name,v,col])=>'<div><div class="labels"><span>'+name+'</span><b>'+(min&&v>0?'+':'')+fmt(v,round)+' '+unit+'</b></div><div class="rail"><i style="left:'+((min+Math.min(v,0))*r)+'%;width:'+(Math.abs(v)*r)+'%;background:var(--'+col+')"></i>'+(min?'<s style="left:'+min*r+'%"></s>':'')+'</div></div>').join('')+'</div>'
}
if($('#litres')){
 const slider=$('#litres')
 slider.oninput=()=>{
 let q=+slider.value
 $('#lit').textContent=q+' L'
 let vals=[16,41,83].map(i=>q*prices[0][0][i])
 $('#bill').innerHTML=ladder(vals.map((v,i)=>[T(['Maggio 2020','Giugno 2022','Dicembre 2025'],['May 2020','June 2022','December 2025'])[i],v,i===1?'purple':'blue']),185)
 $('#diff').textContent=T('Da maggio 2020 a giugno 2022','May 2020 to June 2022')+' · +'+fmt(vals[1]-vals[0],2)+' €'
 };slider.oninput()
}
if($('#weights'))group('#weights',i=>{
 $('#mix').innerHTML=ladder([['A · 10 '+T('prezzi','prices')+' × '+fmt(1.7,2)+' €',i?50:10,'blue'],['B · 90 '+T('prezzi','prices')+' × '+fmt(1.8,2)+' €',i?50:90,'purple']],100,0,'%',0)
 $('#average').textContent=T('Prezzo medio','Average price')+' · '+fmt(i?1.75:1.79,2)+' €/L'
})
if($('#duty'))group('#duty',i=>$('#dutyPlot').innerHTML=ladder((i?[-21.49,13.68,2.18]:[-22.68,14.18,-4.8]).map((v,j)=>[[2022,2023,2026][j]+' · '+(j===1?T('ripristino','restoration'):T('taglio','cut')),v,v<0?'blue':'purple']),17,25,'c€/L'))
if($('#shock'))group('#shock',i=>$('#shockPlot').innerHTML=ladder((i?[-.05,3.43]:[12.15,15.63]).map((v,j)=>[fuelNames[j],v,j?'purple':'blue']),16,2,'c€/L'))
if($('#match')){
 const cells=[...document.querySelectorAll('[data-idx]')]
 for(const b of cells)b.onclick=()=>{
  cells.forEach(c=>c.setAttribute('aria-pressed',c===b))
  const [label,v,w]=scores[+b.dataset.idx]
  $('#match').innerHTML='<b>'+b.getAttribute('aria-label')+' · 50 L</b>'+ladder([[T('Fase 4','Phase 4'),w/2,'blue'],[T('IA','AI')+' · '+label.trim().split(' ')[0].replace('TimesFM3','TimesFM3.0').replace('TimesFM','TimesFM ').replace('Chronos2','Chronos-2'),v/2,'purple']],Math.max(w,v)/2,0,'€',3)
 }
 cells[0].click()
}
if($("#chart")){let mode=0
const chart=$('#chart'),slider=$('#month')
function draw(){
 const w=chart.clientWidth,h=chart.clientHeight,m=+slider.value,x=i=>35+(w-55)*i/83,y=v=>10+(2.3-v)*(h-39)/1.2
 let svg=''
 for(let i=11;i<=23;i+=3)svg+='<path stroke="#ccd6ec" d="M35 '+y(i/10)+'H'+(w-18)+'"/><text x="0" y="'+(y(i/10)+4)+'">'+fmt(i/10,1)+'</text>'
 for(let i=0;i<7;i+=w<360?2:1)svg+='<text x="'+x(i*12)+'" text-anchor="middle" y="'+(h-5)+'">'+(2019+i)+'</text>'
 svg+='<path stroke="#67749d" stroke-dasharray="4 4" d="M'+x(m)+' 5V'+(h-26)+'"/>'
 prices[mode].forEach((a,i)=>{
 let c=i?'#9652d9':'#215aed'
 svg+='<polyline fill="none" stroke="'+c+'" stroke-width="2.6" points="'+a.map((v,j)=>x(j)+','+y(v)).join(' ')+'"/><circle fill="'+c+'" stroke="white" stroke-width="2" r="5" cx="'+x(m)+'" cy="'+y(a[m])+'"/>'
 })
 chart.innerHTML='<svg width="100%" height="100%" aria-hidden="true">'+svg+'</svg>'
 const date=new Date(2019,m,1).toLocaleDateString(it?'it-IT':'en-GB',{month:'short',year:'numeric'})
 $('#readout').textContent=date+'   ·   '+(it?'Benzina ':'Petrol ')+fmt(prices[mode][0][m],4)+'   ·   '+(it?'Gasolio ':'Diesel ')+fmt(prices[mode][1][m],4)
 dateButtons.forEach((b,i)=>b.setAttribute('aria-pressed',[16,41,45,83][i]===m))
 slider.setAttribute('aria-valuetext',$('#readout').textContent)
}
const dateButtons=[...document.querySelectorAll('#dates button')]
dateButtons.forEach((b,i)=>b.onclick=()=>{slider.value=[16,41,45,83][i];draw()})
slider.oninput=draw
chart.onpointermove=chart.onclick=e=>{if(e.type==='pointermove'&&e.buttons!==1)return;slider.value=Math.round((e.clientX-chart.getBoundingClientRect().left-35)*83/(chart.clientWidth-55));draw()}
new ResizeObserver(draw).observe(chart)
group('#service',i=>{mode=i;draw()})
}

if($('#fuel'))group('#fuel',f=>{
 $('#bars').innerHTML=[1,4,12,1,3,6].map((n,i)=>{
 const [model,b,a]=scores[i%3+3*f+(i>=3?6:0)]
 const unit=(it?['settimana','settimane','mese','mesi']:['week','weeks','month','months'])[(i>=3?2:0)+(n===1?0:1)]
 const bar=(v,j)=>'<div class="bar"><i style="width:'+v*5+'%"></i><b aria-label="'+(it?'Fase ':'Phase ')+(j?'4.5':'4')+' '+fmt(v)+'">'+fmt(v)+'</b></div>'
 return '<div class="pair"><div>'+n+' '+unit+'<small>'+model.trim().split(' ')[0].replace('TimesFM3','TimesFM3.0').replace('TimesFM','TimesFM ').replace('Chronos2','Chronos-2')+'</small></div><div>'+bar(a,0)+bar(b,1)+'</div></div>'
 }).join('')
})

if($('#trace')){
 const el=$('#trace'),sl=$('#date'),min=Math.min(...Object.values(traces).flat().flatMap(a=>a.slice(1,3)))-.02,max=Math.max(...Object.values(traces).flat().flatMap(a=>a.slice(1,3)))+.02
 let obs,engine=0,kind=0
 function select(){
 obs=traces[['timesfm30','timesfm25','chronos2'][engine]+(kind?'diesel':'petrol')]
 let errors=obs.map(row=>Math.abs(row[1]-row[2])*100)
 $('#perf').textContent='MAE · '+fmt(errors.reduce((a,b)=>a+b)/obs.length)+' c€/L · 24 '+T('date','dates')
 $('#worst').onclick=()=>{sl.value=errors.indexOf(Math.max(...errors));plot()}
 plot()
 }
 function plot(){
 let w=el.clientWidth,x=i=>40+i*(w-50)/23,y=v=>12+192*(max-v)/(max-min),i=+sl.value,s=''
 for(let j=0;j<=4;j++){let v=min+j*(max-min)/4;s+='<path stroke="#cedaf2" d="M37 '+y(v)+'H'+w+'"/><text x="1" y="'+(y(v)+4)+'">'+fmt(v,2)+'</text>'}
 for(let j of [0,12,23])s+='<text x="'+x(j)+'" text-anchor="'+(j==23?'end':'middle')+'" y="230">'+obs[j][0].slice(0,7)+'</text>'
 s+='<path stroke="#67749d" stroke-dasharray="3 4" d="M'+x(i)+' 5V210"/>'
 for(let j of [1,2]){
 const c=j==1?'#2456ea':'#9652d9'
 s+='<polyline stroke="'+c+'" stroke-width="2.5" fill="none" points="'+obs.map((p,k)=>x(k)+','+y(p[j])).join(' ')+'"/>'+obs.map((p,k)=>'<circle cx="'+x(k)+'" cy="'+y(p[j])+'" r="'+(i==k?5:2)+'" fill="'+c+'" stroke="white"/>').join('')
 }
 el.innerHTML='<svg aria-hidden="true" width="100%" height="242">'+s+'</svg>'
  const errs=obs.map(r=>(r[2]-r[1])*100)
 const m=errs.reduce((a,b)=>a+Math.abs(b),0)/errs.length
 const wrap=$('#resPlot'), locale=it?'it-IT':'en-GB'
 const dateLabel=k=>new Date(obs[k][0]+'T12:00').toLocaleDateString(locale,{dateStyle:'medium'})
 const delta=k=>(errs[k]>0?'+':'')+fmt(errs[k],2)+' c€/L'
 const width=wrap.getBoundingClientRect().width
 const target=matchMedia('(pointer:coarse)').matches||innerWidth<=1100||width<570?44:24
 const count=[24,12,8,6,4,3,2,1].find(n=>n*target<=width)||1
 const first=Math.floor(i/count)*count, last=first+count-1
 const page=count===24?'':'<div class="res-nav"><button type="button" data-step="-1" aria-label="'+T('Date precedenti','Previous dates')+'" '+(first===0?'disabled':'')+'>←</button><span>'+T('Date ','Dates ')+(first+1)+'–'+(last+1)+' / 24</span><button type="button" data-step="1" aria-label="'+T('Date successive','Next dates')+'" '+(last===23?'disabled':'')+'>→</button></div>'
 const bars=errs.slice(first,last+1).map((v,j)=>{
   const k=first+j, tip=dateLabel(k)+' · '+delta(k)
   return '<button type="button" data-obs="'+k+'" aria-label="'+tip+'" title="'+tip+'" aria-pressed="'+(k===i)+'"><i style="height:'+Math.abs(v)*5+'%;'+(v>0?'bottom':'top')+':50%"></i></button>'
 }).join('')
 wrap.innerHTML='<b>'+T('Scarto per data','Error by date')+'</b><small>'+T('Sopra lo zero la stima è troppo alta, sotto è troppo bassa. Seleziona una barra.','Above zero the forecast is too high, below zero too low. Select a bar.')+'</small>'+page+
   '<div class="residuals" role="group" aria-label="'+T('Scarti in centesimi al litro','Errors in cents per litre')+'">'+bars+'</div><div class="signed"><span>'+dateLabel(i)+'</span><b>'+delta(i)+'</b></div><small>'+T('Scala da −10 a +10 centesimi al litro','Scale from −10 to +10 cents per litre')+'</small>'
 wrap.onclick=e=>{
   const button=e.target.closest('button')
   if(!button||button.disabled)return
   const step=Number(button.dataset.step)
   sl.value=step?i+count*step:Number(button.dataset.obs)
   plot()
   if(!e.detail){
     const next=step&&wrap.querySelector('[data-step="'+step+'"]:enabled')
     ;(next||wrap.querySelector('[aria-pressed=true]')).focus({preventScroll:true})
   }
 }
 $('#example').textContent=T('Su un pieno da 50 litri, in questa data la stima è ','On a 50-litre tank, the forecast on this date is ')+fmt(Math.abs(errs[i])*.5,2)+' € '+(errs[i]>0?T('troppo alta','too high'):T('troppo bassa','too low'))+T('. Lo scarto medio sulle 24 date è ','. The average absolute miss across 24 dates is ')+fmt(m/2,2)+' €.'
const [d,a,b,l,h]=obs[i]
 $('#detail').innerHTML='<b>'+dateLabel(i)+'</b><br><span>'+T('Reale ','Actual ')+fmt(a,4)+' €/L</span> · <span>'+T('Previsto ','Forecast ')+fmt(b,4)+' €/L</span><br>'+T('Errore assoluto ','Absolute error ')+'<span>'+fmt(Math.abs(a-b)*100,2)+' c€/L</span><br>'+T('Fascia centrale 80% ','Central 80% ')+'<span>'+fmt(l,3)+' – '+fmt(h,3)+' €/L</span>'
 sl.setAttribute('aria-valuetext',$('#detail').innerText)
 }
 el.onclick=e=>{sl.value=Math.round((e.clientX-el.getBoundingClientRect().left-40)*23/(el.clientWidth-50));plot()}
 group('#engine',i=>{engine=i;select()});group('#kind',i=>{kind=i;select()});sl.oninput=plot
 const resize=()=>plot()
 new ResizeObserver(resize).observe(el)
 matchMedia('(pointer:coarse)').addEventListener('change',resize)
 plot()
}
