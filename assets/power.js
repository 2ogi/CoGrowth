// An ideal sinusoidal, steady-state example. All values are illustrative.
function openPower(){
 const dialog=document.createElement('dialog');
 dialog.id='powerLab';dialog.setAttribute('aria-labelledby','powerTitle');
 dialog.innerHTML='<div class="between"><div class="kicker">互动小课　/　功率三角形</div><button class="close" aria-label="关闭">'+icon('close')+'</button></div>'+
 '<h2 id="powerTitle">100 kVA 的设备，输出 80 kW 时还剩多少无功容量？</h2>'+
 '<p class="small">先只考虑视在功率上限。假设正弦稳态，取无功功率的绝对值。</p>'+
 '<div class="pwChart"><svg viewBox="0 0 360 228" role="img" aria-label="横轴为有功功率，纵轴为无功功率，圆弧表示容量边界">'+
 '<defs><linearGradient id="pwWash" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#888dfa" stop-opacity=".6"/><stop offset="1" stop-color="#646de0" stop-opacity=".12"/></linearGradient></defs>'+
 '<path d="M56 189V29A160 160 0 0 1 216 189Z" fill="url(#pwWash)"/>'+
 [1,2,3,4].map(i=>'<path d="M56 '+(189-40*i)+'h160 M'+(56+40*i)+' 29V189" stroke="#424865" stroke-dasharray="2 5"/>').join('')+
 '<path d="M56 19V189H235" stroke="#a9b0d7" fill="none"/><path d="M56 29A160 160 0 0 1 216 189" stroke="#a79bff" stroke-width="2" fill="none"/>'+
 '<g fill="#c6cce3" font-size="11"><text x="12" y="33">100</text><text x="32" y="193">0</text><text x="205" y="207">100</text><text x="66" y="18">Q / kvar</text><text x="250" y="193">P / kW</text></g>'+
 '<path id="pwLine" fill="none" stroke="#f8f9ff" stroke-width="2.4" stroke-linejoin="round"/><circle id="pwDot" fill="#6cf5cf" stroke="#202643" stroke-width="2" r="5"/>'+
 '<g fill="#b9c3e8" font-size="11"><text x="234" y="49">有功 P · kW</text><text x="234" y="115">最大 |Q| · kvar</text></g>'+
 '<g font-size="29" font-weight="600"><text id="pwP" x="232" y="81" fill="white">80</text><text id="pwQ" x="232" y="147" fill="#6cf5cf">?</text></g></svg></div>'+
 '<div class="pwChoices" aria-label="选择预测值">'+[20,40,60].map(n=>'<button data-guess="'+n+'">'+n+' kvar</button>').join('')+'</div>'+
 '<div class="pwExplore" hidden><div class="between"><label for="pwSlider">调整有功功率 P</label><button class="textlink" id="pwReset">重新预测</button></div>'+
 '<input type="range" min="0" max="100" step="1" value="80" id="pwSlider"><div class="between small"><span>0 kW</span><span>100 kW</span></div>'+
 '<p id="pwReason" class="advice"></p><p id="pwFormula" aria-live="polite"></p>'+
 '<p class="small">实际设备还受电压、电流、温度和控制策略等约束，请以设备能力曲线为准。</p>'+
 '<div class="between wrap"><b>换个条件，P 为 96 kW 时呢？</b><button class="action" id="pwSave">存为学习卡'+icon('arrow')+'</button></div></div>';
 const find=s=>dialog.querySelector(s),range=find('#pwSlider'),choices=find('.pwChoices'),panel=find('.pwExplore');
 function draw(){
   const p=+range.value,q=Math.sqrt(10000-p*p),x=56+1.6*p,y=189-1.6*q;
   const hidden=panel.hidden;
   find('#pwLine').setAttribute('d','M56 189H'+x+(hidden?'':' V'+y+'Z'));
   find('#pwDot').setAttribute('cx',x);
   find('#pwDot').setAttribute('cy',hidden?189:y);
   find('#pwP').textContent=p;find('#pwQ').textContent=hidden?'?':q.toFixed(1);
   find('#pwFormula').textContent='|Q| 上限 = √(100² − '+p+'²) ≈ '+q.toFixed(1)+' kvar';
 }
 choices.onclick=e=>{
   const guess=e.target.dataset.guess;if(!guess)return;
   choices.hidden=true;panel.hidden=false;
   find('#pwReason').textContent=(guess==='60'?'判断正确。':'你预测了 '+guess+' kvar。初始条件下的上限是 60 kvar。')+
     '有功和无功是直角三角形的两条直角边。视在功率是斜边，满足 S² = P² + Q²。';
   draw();range.focus({preventScroll:true});
 };
 range.oninput=draw;
 find('#pwReset').onclick=()=>{range.value=80;panel.hidden=true;choices.hidden=false;draw()};
 find('#pwSave').onclick=()=>{
   dialog.close();
   openDraft({topic:'功率三角形与无功容量',insight:'在正弦稳态、仅考虑视在功率限制时，P² + Q² ≤ S²。100 kVA 的设备在 P = 80 kW 时，|Q| 的理论上限是 60 kvar。实际能力还受设备运行条件限制。',
    question:'为什么不能用 100 减去 80 计算无功容量？',practice:'若额定视在功率为 125 kVA，有功输出 100 kW，独立求出无功上限，再指出一个会让实际容量变小的因素。',
    tags:['交流电路','功率三角形'],steps:['明确正弦稳态假设','确定视在功率上限','计算两直角边','核对实际设备约束']});
 };
 find('.close').onclick=()=>dialog.close();
 dialog.addEventListener('close',()=>dialog.remove(),{once:true});
 document.body.append(dialog);draw();dialog.showModal();
}
