// Both the local desk and the single-file export can run a decision exercise.
let learnView='cards',decisionProject='',decisionId='';
const previewedDecisions=new Set();
const methodLabels={again:'再练习',hint:'借助提示',independent:'独立完成',transfer:'独立迁移',correction:'已澄清'};
const practiceHistory=r=>checks.get(r.id+'-practice')?.history||[];
function practicePlan(item){
 const l=item.learning,last=practiceHistory(item).at(-1);
 switch(item.state.practice){
   case '已澄清':
     return {label:'重新判断',reason:'你已纠正原来的前提。可以换个例子再试。',prompt:l.practice};
   case '已验证':
     if(last?.method==='transfer')return {label:'反例挑战',reason:'你已记录过一次独立迁移。',prompt:'改动一个关键条件，让原来的结论不再成立。解释为什么。'};
     return {label:'迁移挑战',reason:'换个场景试试，看看结论是否仍然成立。',prompt:l.practice};
   case '再练习':
     return {label:'再试一次',reason:last?.method==='hint'?'上次用了提示。这次先自己列出关键条件。':'先找出最不确定的条件。',prompt:l.question};
   default:
     return {label:'先独立试试',reason:'先作判断，再对照答案。',prompt:l.question};
 }
}
function nextExercise(items){
 const eligible=items.filter(r=>r.learning&&r.state.practice!=='已澄清');
 return eligible.find(r=>r.state.practice==='再练习')||eligible.find(r=>r.state.practice==='待练习')||
   eligible.find(r=>practiceHistory(r).at(-1)?.method!=='transfer')||eligible[0];
}
function otherProject(r,d){
 const source=d.ref?refMap.get(d.ref):r;
 return term!==d.project?.toLowerCase()&&source.result_projects?.some(name=>name?.toLowerCase()===term);
}
function matchesDecision(r){
 const l=r.learning,d=l?.decision;
 if(!d||(decisionProject&&d.project!==decisionProject)||(filter&&!r.tags?.includes(filter)))return false;
 if(!term)return true;
 if(otherProject(r,d))return false;
 const fields=[l.topic,l.insight,l.question,l.practice,d.choice,d.boundary,d.project||r.scope,...(r.tags||[])];
 return fields.some(field=>field.toLowerCase().includes(term))||practiceHistory(r).some(matchCheck);
}
function decisionDetail(r){
 const d=r.learning.decision;
 return '<div class="decisionDetail">'+fact('当时的选择',d.choice)+fact('哪些条件会改变结论',d.boundary)+
   (d.ref?openRow(d.ref,'回看项目复盘'):'')+'</div>';
}
const decisionCase={
 topic:'设备能力与适用条件',
 question:'一台设备标称 100 kVA。现场限流后，视在功率上限降为 90 kVA，有功输出仍是 80 kW。假设三相平衡、正弦稳态，只考虑当前视在功率限制，理论上最多能提供多少无功？',
 insight:'三相平衡、正弦稳态下，P² + Q² 不超过当前允许视在功率的平方。把 90 kVA 代入，最大 |Q| 约为 41.2 kvar。',
 practice:'另一台设备额定 125 kVA，当前最多允许 110 kVA，输出 100 kW。独立估算无功上限，并说出还应核实的运行条件。',
 decision:{choice:'助手引用额定工况，建议提供 60 kvar 无功。',boundary:'限流后不能直接套用额定上限。还要核对当前电压、温度和设备实际能力曲线。'},
 tags:['交流电路','适用条件'],steps:['核实当前功率上限','固定有功输出','计算无功上限','对照设备能力曲线']
};
function capacityPlot(reveal,s=90){
 const p=80,r=1.6*s,arc='M37 '+(193-r)+'A'+r+' '+r+' 0 0 1 '+(37+r)+' 193';
 // Below the requested active power, even Q=0 cannot satisfy the limit.
 const q=s>=p?Math.sqrt(s*s-p*p):null;
 const marker=(y,color)=>'<circle cx="165" cy="'+y+'" r="4.5" fill="'+color+'" stroke="#182341" stroke-width="2"/>';
 const y=q===null?193:193-1.6*q;
 const point=q===null?marker(193,'#ffb38f'):'<path d="M37 193L165 '+y+'V193Z" fill="#5aedcc28" stroke="#89efdc" stroke-width="1.5"/>'+
   '<path d="M37 '+y+'H165" stroke="#89efdc" stroke-dasharray="4 3"/>'+marker(y,'#89efdc');
 const verdict=q===null?'无法维持 80 kW':'最大 |Q| 为 '+q.toFixed(1)+' kvar';
 return '<svg viewBox="0 0 310 228" role="img" aria-label="目标有功 80 kW，视在功率上限 '+s+' kVA。'+(reveal?verdict:'')+'">'+
   '<g transform="translate(2 0)"><path d="M37 33H197 M37 73H197 M37 113H197 M37 153H197 M77 33V193 M117 33V193 M157 33V193 M197 33V193" stroke="#424c6a" stroke-dasharray="2 5"/>'+
   '<path d="'+arc+'L37 193Z" fill="#777ce7" opacity=".24"/>'+
   '<path d="M37 19V193H225" stroke="#8995bd" fill="none"/>'+
   '<path d="M37 33A160 160 0 0 1 197 193" stroke="#c1c6ff" stroke-width="1.7" fill="none" stroke-dasharray="4 4"/>'+
   '<path d="'+arc+'" stroke="#89efdc" fill="none" stroke-width="2"/>'+
   '<path d="M165 193V97H37" stroke="#b6bfeb" fill="none" stroke-dasharray="3 4"/>'+marker(97,'#c1c6ff')+
   (reveal?point:'')+'<g font-size="11.5" fill="#c5cee9"><text x="37" y="13">|Q| / kvar</text>'+
   (y>111?'<text x="16" y="101">60</text>':'')+'<text x="24" y="197">0</text><text x="156" y="211">80</text><text x="236" y="197">P / kW</text>'+
   '<text x="196" y="52">额定 100 kVA</text><text x="196" y="74" fill="#89efdc">上限 '+s+' kVA</text>'+
   (reveal&&q>0?'<text x="5" y="'+(y+4)+'" fill="#89efdc">'+q.toFixed(1)+'</text>':'')+
   (reveal?'<text x="196" y="103" font-weight="600" fill="'+(q===null?'#ffb38f':'#89efdc')+'">'+(q===null?'80 kW 不可行':'约 '+q.toFixed(1)+' kvar')+'</text>':'')+'</g></g></svg>';
}
function exploreLimit(){
 const s=Number($('caseLimit').value);
 $('caseValue').textContent=s+' kVA';
 document.querySelector('.casePlot').innerHTML=capacityPlot(true,s);
 $('caseNote').textContent=s<80?'即使无功为零，80 kW 也超过了上限。':s===80?'有功已用尽容量，无功上限为零。':
   s===100?'恢复额定上限后，60 kvar 才可行。':'试试把上限降到 80 kVA 以下。';
}
function sampleDecision(){
 return '<section class="choiceExample"><div class="choiceIntro"><div class="flex kicker">'+icon('light')+'虚构练习　/　电力与 AI</div>'+
   '<h2>助手建议 60 kvar，合适吗？</h2><p>'+decisionCase.question+'</p>'+
   '<div class="answerRow">'+['10','41.2','60'].map(n=>'<button data-case-answer="'+n+'">'+n+' kvar</button>').join('')+'</div>'+
   '<small>选一个答案看图解，作答不会自动记档。</small></div><div><div class="casePlot">'+capacityPlot(false)+'</div>'+
   '<div class="caseExplore" hidden><label class="between" for="caseLimit">改变视在功率上限<output id="caseValue" for="caseLimit"></output></label>'+
   '<input id="caseLimit" type="range" min="75" max="100" step="1" value="90"><div id="caseNote" aria-live="polite"></div></div></div></section>'+
   '<div class="caseExplanation" role="status"></div>';
}
function resetCaseAnswer(){
 document.querySelector('.casePlot').innerHTML=capacityPlot(false);
 document.querySelector('.caseExplore').hidden=true;
 document.querySelector('.caseExplanation').replaceChildren();
 const selected=document.querySelector('[data-case-answer][aria-pressed=true]');
 selected.setAttribute('aria-pressed','false');
 selected.focus();
}
function showCaseAnswer(b){
 const choice=b.dataset.caseAnswer;
 for(const btn of document.querySelectorAll('[data-case-answer]')){
   btn.setAttribute('aria-pressed',String(btn===b));
 }
 document.querySelector('.caseExplore').hidden=false;
 $('caseLimit').value=90;
 $('caseLimit').oninput=exploreLimit;
 exploreLimit();
 const reply=choice==='41.2'?'判断正确。':choice==='60'?'60 kvar 对应额定工况。':'视在功率与有功功率不能直接相减。';
 document.querySelector('.caseExplanation').innerHTML='<div class="panel"><h2>'+reply+' 原题中 √(90² − 80²) ≈ 41.2 kvar</h2>'+
   '<p>有功和无功对应功率三角形的两条直角边。'+esc(decisionCase.decision.boundary)+'</p><div class="between wrap"><button class="textlink" data-case-reset="yes">重新判断</button>'+
   (session?'<button class="action" data-desk="saveCase">存为决策练习'+icon('arrow')+'</button>':'')+'</div></div>';
 document.querySelector('.caseExplanation').scrollIntoView({block:'nearest'});
}
function decisionSummary(items){
 let corrected=0,transferred=0,independent=0,legacy=0;
 for(const r of items){
   if(r.state.practice==='已澄清')corrected++;
   if(r.state.practice!=='已验证')continue;
   const method=practiceHistory(r).at(-1)?.method;
   if(method==='transfer')transferred++;
   else if(method==='independent')independent++;
   else legacy++;
 }
 const todo=items.length-corrected-transferred-independent-legacy;
 const groups=[[todo,'待练或再练','todo'],[independent,'独立完成','tested'],[transferred,'独立迁移','applied']];
 if(legacy)groups.push([legacy,'已验证 · 方式未记录','legacy']);
 if(corrected)groups.push([corrected,'已澄清','clarified']);
 const labels=groups.map(([n,label,cl])=>'<span class="'+cl+'"><b>'+n+'</b> '+label+'</span>').join('');
 const bars=groups.filter(([n])=>n).map(([n,label,cl])=>'<i class="'+cl+'" style="flex:'+n+'" title="'+label+' · '+n+'"></i>').join('');
 return '<div class="exerciseCounts"><div class="flex wrap">'+labels+'</div><small>按每题最近一次记录统计</small></div>'+
   '<div class="exerciseBars" aria-hidden="true">'+bars+'</div>';
}
function challengeCard(r){
 const l=r.learning,d=l.decision,plan=practicePlan(r),last=practiceHistory(r).at(-1);
 const context=esc(d.project||r.scope);
 return '<section class="challenge panel" data-card="'+r.id+'">'+
   '<div class="between wrap"><span class="kicker flex">'+icon('light')+plan.label+'</span><small>'+context+'　·　'+time(r)+'</small></div>'+
   '<h2>'+esc(l.topic)+'</h2>'+(r.state.practice==='已澄清'?fact('已更正',last.evidence):'')+
   '<p class="decisionChoice"><b>当时的选择</b>'+esc(d.choice)+'</p>'+
   '<div class="challengeQuestion"><span>'+icon('learn')+'</span><p>'+esc(plan.prompt)+'</p></div>'+
   '<div class="entryActions">'+(session?'<button class="action" data-practice="'+r.id+'">开始作答'+icon('arrow')+'</button>':'')+
   '<button class="textlink" data-ref="'+r.id+'">查看原记录'+icon('next')+'</button></div>'+
   '<details id="reason-'+r.id+'"><summary>想好再看理由与适用条件</summary>'+fact('理由',l.insight)+fact('什么时候要改',d.boundary)+
   (last&&last.status!=='已澄清'?fact('最近记录 · '+(methodLabels[last.method]||esc(last.status)),last.evidence):'')+
   (d.ref?openRow(d.ref,'回看项目复盘'):'')+'</details></section>';
}
document.addEventListener('toggle',event=>{
 const item=event.target;
 if(item.open&&item.matches('.challenge details'))previewedDecisions.add(item.closest('.challenge').dataset.card);
},true);
function decisionPage(){
 const items=recent.filter(matchesDecision);
 const project=decisionProject?'<button class="pill selected" data-all-decisions>'+esc(decisionProject)+icon('close')+'</button>':'';
 if(!items.length){
   if(term||filter||decisionProject)return project+'<div class="panel empty">没有匹配的决策练习。</div>';
   return sampleDecision();
 }
 const current=items.find(r=>r.id===decisionId)||nextExercise(items);
 const remaining=items.filter(r=>r!==current);
 const rows=remaining.slice(0,count).map(r=>{
   const l=r.learning,last=practiceHistory(r).at(-1);
   return '<button class="line" data-card="'+r.id+'" data-decision-id="'+r.id+'">'+mark('learn')+
     '<span class="grow"><h3>'+esc(l.topic)+'</h3><small>'+esc(l.decision.project||r.scope)+'　·　'+time(r)+'</small></span>'+
     state(methodLabels[last?.method]||r.state.practice,'practice')+icon('next')+'</button>';
 });
 const sample=!term&&!filter&&!decisionProject?'<details class="sampleToggle" id="sampleDecision"><summary>试一道图解题　·　电力与 AI</summary>'+sampleDecision()+'</details>':'';
 return project+decisionSummary(items)+(current?challengeCard(current):'')+sample+
   (rows.length?title(current?'换一道题':'已澄清的记录')+resultList(rows)+more(remaining.length):'');
}
function learnPage(list){
 const decisions=learnView==='decisions';
 const control=segment('learn-view',[['cards','学习卡'],['decisions','决策练习']],learnView);
 const action=decisions&&session?'<button class="textlink" data-desk="decision">'+icon('plus')+'记下决策</button>':'';
 const header='<div class="between wrap studyTabs">'+control+action+'</div>';
 if(decisions)return header+decisionPage();
 return header+(!rows.length?onboarding():library(list));
}
function changeLearningView(d){
 if(d.decisionsFor){
   const project=shownProjects[d.decisionsFor].label;
   move('learn');learnView='decisions';decisionProject=project;
   filter=term=$('query').value='';
 }else if(d.decisionId){
   decisionId=d.decisionId;
 }else{
   if(d.learnView)learnView=d.learnView;
   decisionId=decisionProject='';kind='all';count=12;
 }
 jumpToTop();
}
