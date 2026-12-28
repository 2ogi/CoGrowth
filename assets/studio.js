// This module is included only by the loopback server, never in exported HTML.
const desk=document.createElement('dialog');
desk.id='studioDialog';
desk.setAttribute('aria-labelledby','studioTitle');
document.body.append(desk);
desk.insertAdjacentHTML('afterend','<div id="studioToast" role="status"></div>');
document.querySelector('main').insertAdjacentHTML('beforeend',
 '<div class="studioFoot"><button data-desk="refresh">同步记录</button><button data-desk="snapshot">导出离线看板</button><button data-desk="stop">停止工作台</button></div>');
const stButton=(act,label,style='textlink')=>'<button type="button" class="'+style+'" data-desk="'+act+'">'+label+'</button>';
const topicList=()=>stButton('power','功率三角形')+stButton('lab','检索实验');
let toastTimer;
function notifyStudio(text,ref){
 const toast=$('studioToast');
 clearTimeout(toastTimer);
 toast.textContent=text;
 if(ref&&refMap.has(ref)){
   const btn=document.createElement('button');
   btn.textContent='查看记录 →';
   btn.onclick=()=>{toast.textContent='';openDetail({dataset:{ref}})};
   toast.append(btn);
 }
 toastTimer=setTimeout(()=>{toast.textContent=''},7000);
}
function powerFigure(){
 return '<svg class="figure" viewBox="0 0 170 142" aria-hidden="true"><defs><linearGradient id="stCurve" x1="0" x2="0.8" y1="0.1" y2="1"><stop stop-color="#f0f3ff"/><stop offset="1" stop-color="#c1cbff"/></linearGradient></defs>'+
 '<path d="M22 124V12A112 112 0 0 1 134 124Z" fill="url(#stCurve)"/><path d="M22 12A112 112 0 0 1 134 124" stroke="#828bfa" stroke-width="2" fill="none"/>'+
 '<path d="M22 3V124H151" stroke="#acb3db" fill="none"/><path d="M22 124L111.6 56.8V124Z" fill="#7478ed" fill-opacity=".29" stroke="#555ee6" stroke-width="2"/>'+
 '<circle cx="111.6" cy="56.8" r="5" fill="#4a51d1" stroke="#fff" stroke-width="2"/><path d="M101 124v-10h10" stroke="#5257bd" fill="none"/>'+
 '<g font-size="12" font-weight="600" fill="#4e56b3"><text x="54" y="82">S</text><text x="64" y="139">P</text><text x="117" y="94">Q</text></g></svg>';
}
function ragFigure(){
 return '<svg class="figure" viewBox="0 0 170 142" aria-hidden="true">'+
 [0,1,2,3,4,5].map((x)=>'<rect x="'+(10+x*26)+'" y="'+(114-[40,61,75,85,94,100][x])+'" width="15" height="'+[40,61,75,85,94,100][x]+'" fill="#e1e3ff" rx="3"/>').join('')+
 '<path d="M8 115H164" stroke="#bcc3de"/><polyline points="17,87 43,65 69,49 95,58 121,80 147,83" stroke="#6058d7" stroke-width="3" fill="none" stroke-linejoin="round"/>'+
 [87,65,49,58,80,83].map((y,i)=>'<circle cx="'+(17+i*26)+'" cy="'+y+'" r="4" fill="#6861df" stroke="#fff" stroke-width="2"/>').join('')+
 '<text x="112" y="133" font-size="12" fill="#6058be">Top-K</text></svg>';
}
function lessonChoices(){
 return '<div class="stLessons">'+
 stButton('power','<span><small>01　交流电路　/　功率三角形</small><b>80 kW 时，还能提供多少无功？</b><span class="textlink">预测并拖动功率曲线 '+icon('arrow')+'</span></span>'+powerFigure(),'stLesson')+
 stButton('lab','<span><small>02　AI 应用　/　检索评估</small><b>多找几篇资料，回答就更准吗？</b><span class="textlink">做一次 Top-K 对照实验 '+icon('arrow')+'</span></span>'+ragFigure(),'stLesson')+'</div>';
}
function paintStudio(){
 const main=$('mainContent');
 if(active){
   if(active.learning){
     main.querySelector('.banner').insertAdjacentHTML('beforeend','<div class="stQuick">'+
       stButton('askCard','带着这个问题追问')+stButton('checkCard','找一个容易忽略的条件')+'</div>');
   }
   return;
 }
 const bar='<div id="studioBar"><div class="studioActions">'+topicList()+stButton('new',icon('plus')+'学习卡')+stButton('strategy',icon('plus')+'策略')+'</div></div>';
 if(!rows.length&&tab==='home'){
   const hero=main.querySelector('.hero');
   hero.classList.add('stHero');
   hero.querySelector('.heroText').innerHTML='<div class="kicker flex">'+icon('sparkle')+'个人学习工作台</div>'+
    '<h2>今天，想弄懂哪个问题？</h2><p>从手头的问题开始，或者试一节互动课。<br>先做判断，再用一个新例子检验它。</p>'+
    '<div class="studioButtons">'+stButton('coach','问 Codex '+icon('arrow'),'action')+stButton('new','自己写一张学习卡')+'</div>';
   main.replaceChildren(hero);
   main.insertAdjacentHTML('beforeend',title('互动小课','<small>本地演示 · 无需调用模型</small>')+lessonChoices()+
     title('协作与改进')+resultList([
       '<button class="line" data-desk="strategy">'+mark('agent')+'<span class="grow"><h3>试一种新的协作方法</h3><small>写下改动和验证办法，下次任务再检验。</small></span>'+icon('next')+'</button>',
       '<button class="line" data-command="review">'+mark('review')+'<span class="grow"><h3>收工复盘</h3><small>复制指令到工作会话，按需整理新的经验。</small></span>'+icon('next')+'</button>']));
   return;
 }
 if(tab==='home'||tab==='learn')main.insertAdjacentHTML('afterbegin',bar);
 if(tab!=='home'||term||filter)return;
 const focus=recent.find(r=>r.state.practice==='再练习')||recent.find(r=>r.state.practice==='待练习')||recent.find(r=>r.learning);
 if(focus){
   const info=practicePlan(focus);
   main.querySelector('.hero')?.insertAdjacentHTML('afterend','<div class="stCallout"><div><small>'+esc(info.label)+'　·　'+esc(info.reason)+'</small><b>'+
    esc(focus.learning.topic)+'</b></div><button class="textlink" data-practice="'+focus.id+'">继续练习 '+icon('arrow')+'</button></div>');
 }
}
function stField(key,label,value='',hint='',lines=1,required=true){
 const attrs=' name="'+key+'" maxlength="400" placeholder="'+esc(hint)+'" '+(required?'required':'');
 return '<label class="stField">'+label+(lines===1?
   '<input'+attrs+' value="'+esc(value)+'">':'<textarea'+attrs+' rows="'+lines+'">'+esc(value)+'</textarea>')+'</label>';
}
const stTagField=tags=>stField('tags','标签 · 选填',(tags||[]).join('，'),'用逗号分隔，最多 6 个',1,false);
const splitTags=s=>s.split(/[,，、]/).map(x=>x.trim()).filter(Boolean);
function deskForm(titleText,html,buttonText,submit){
 desk.innerHTML='<div class="studioHead"><h2 id="studioTitle">'+esc(titleText)+'</h2><button class="close" type="button" data-dismiss aria-label="关闭">'+icon('close')+'</button></div>'+
   '<form class="stContent" autocomplete="off">'+html+
   '<p class="stError" role="alert"></p><div class="studioButtons"><button type="button" data-dismiss>取消</button><button class="action" type="submit">'+esc(buttonText)+'</button></div></form>';
 const form=desk.querySelector('form'),action=form.querySelector('[type=submit]');
 let saving=false;
 desk.oncancel=e=>{if(saving)e.preventDefault()};
 desk.onclose=()=>{if(!desk.open)desk.replaceChildren()};
 for(const b of desk.querySelectorAll('[data-dismiss]'))b.onclick=()=>{if(!saving)desk.close()};
 form.onsubmit=async e=>{
   e.preventDefault();
   if(saving)return;
   const values=Object.fromEntries(new FormData(form));
   const controls=[...desk.querySelectorAll('input,button,textarea,select')].filter(el=>!el.disabled);
   saving=true;controls.forEach(b=>b.disabled=true);
   action.textContent='请稍候…';
   const error=form.querySelector('.stError');
   error.textContent='';
   try{
     await submit(values);
     desk.close();
   }catch(e){error.textContent=e.message;error.scrollIntoView({block:'nearest'})}
   finally{saving=false;controls.forEach(b=>b.disabled=false);action.textContent=buttonText}
 };
 desk.showModal();desk.scrollTop=0;
 return form;
}
function persist(kind,makeDraft,originalRef){
 // A lost response must retry the same action, even after the tab has resynced.
 const request_id=crypto.randomUUID();
 return async values=>{
   const draft=makeDraft(values);
   const {ref}=await api('records',{request_id,kind,draft});
   try{
     await refreshRecords();
     notifyStudio(kind==='learn'?'学习卡已保存':kind==='strategy'?'策略已加入待验证':'反馈已保存',originalRef||ref);
   }catch{notifyStudio('已保存。暂时无法刷新，请稍后同步记录。')}
 };
}
function openDraft(d={}){
 const form=deskForm('整理学习卡','<p class="stHelp">仅保存下列内容，请先删去身份信息、内部数据和凭据。保存后仍需独立验证。</p>'+
   stField('topic','主题',d.topic,'给这张卡取一个好记的名字')+
   stField('insight','关键判断',d.insight,'用自己的话，说说什么条件会改变结论',3)+
   stField('question','思考题',d.question,'可以用什么反例挑战这个结论？',2)+
   stField('practice','换个场景试试',d.practice,'留一道能独立完成的练习',2)+
   stTagField(d.tags)+stField('steps','步骤图 · 选填',(d.steps||[]).join(' → '),'用 → 分隔 2 至 5 步，每步最多 32 字',2,false)+
   '<div class="stDiagram"></div>','确认保存',persist('learn',v=>({
     topic:v.topic.trim(),insight:v.insight.trim(),question:v.question.trim(),practice:v.practice.trim(),
     tags:splitTags(v.tags),steps:splitSteps(v.steps)
   })));
 function splitSteps(s){return s.split(/→|->|\n/).map(x=>x.trim()).filter(Boolean)}
 function preview(){
   const steps=splitSteps(form.elements.steps.value);
   form.querySelector('.stDiagram').innerHTML=steps.length>=2&&steps.length<=5?graphic({learning:{diagram:{steps,caption:''}}}):'';
 }
 form.elements.steps.oninput=preview;preview();
}
function strategyFields(d={}){
 return stField('observation','哪里值得改进',d.observation,'写下观察到的事实或待验证的假设',2)+
   stField('action','只改一个做法',d.action,'例如，给出答案前先给一个反例',2)+
   stField('check','怎么检验',d.check,'换一批同等难度的任务，记录改善、退步与成本',2);
}
function openStrategy(){
 deskForm('提出一项策略','<p class="stHelp">记录一个可撤销的试验。采纳与验证分别跟进，不会修改 Agent 的全局设置。</p>'+
   strategyFields()+stTagField([]),'保存候选策略',persist('strategy',v=>({...v,tags:splitTags(v.tags)})));
}
function openFeedback(ref,kind){
 const item=refMap.get(ref);
 if(!item?.[kind])return;
 const original=item[kind],previous=checks.get(ref+'-'+kind)?.history.at(-1);
 const form=deskForm(kind==='agent'?'策略反馈':'项目改进反馈','<div class="advice"><b>'+esc(original.action)+'</b>'+esc(original.check)+'</div>'+
  (previous?'<p class="stHelp">上次依据　'+esc(previous.evidence)+'</p>':'')+
  '<label class="stField">当前状态 · '+esc(item.state[kind])+'<select name="status" required><option value="">选择本次判断</option>'+
  ['已采纳','观察中','有效','无效','已拒绝'].map(s=>'<option>'+s+'</option>').join('')+'</select></label>'+
  stField('evidence','判断依据','','在什么条件下试过？结果和原来有什么不同？',3)+
  '<p class="stHelp">'+(kind==='agent'?'无效、拒绝或退回观察都会停止工作推荐。':'只更新这项建议的验证记录，不计为一次工作复盘。')+'历史依据会保留。</p>',
  '保存反馈',persist(kind,v=>({ref,status:v.status,evidence:v.evidence.trim()}),ref));
 const hints={
   '已采纳':'决定试用什么？准备怎样复测？采纳只代表同意试用。',
   '观察中':'已观察到什么？还缺哪些可比较的样本或验证条件？',
   '有效':'用同一批样本对比前后结果。哪些改善了，哪些仍有退步？',
   '无效':'写下没达到预期的例子、实际结果，以及下一次要检查的条件。',
   '已拒绝':'为什么不采用这项建议？哪些条件下需要重新考虑？'
 };
 const originalHint=form.elements.evidence.placeholder;
 form.elements.status.onchange=e=>{form.elements.evidence.placeholder=hints[e.target.value]||originalHint};
}
function practicePlan(item){
 if(item.state.practice==='已验证')return {label:'迁移挑战',reason:'上次已独立完成，换一个条件试试',prompt:'换一个场景，指出你的判断仍然成立的条件，或举出一个反例。'};
 if(item.state.practice==='再练习')return {label:'再试一次',reason:'上次还需要帮助，先找出你最不确定的条件',prompt:item.learning.question};
 return {label:'先独立试试',reason:'还没有练习证据，可随时查看提示',prompt:item.learning.practice};
}
function openPractice(ref){
 const item=refMap.get(ref);
 if(!item?.learning)return;
 const lesson=item.learning,plan=practicePlan(item);
 const opts=[['','选择这次的实际情况'],['again','还不确定，换个例子再练'],['hint','借助提示完成'],['independent','独立完成并核对过'],['transfer','独立应用到新场景并核对过']];
 const form=deskForm(plan.label,'<p class="stHelp">'+esc(plan.reason)+'</p><div class="advice"><b>'+esc(lesson.topic)+'</b>'+
   (item.state.practice==='待练习'?'<p>'+esc(lesson.question)+'</p>':'')+esc(plan.prompt)+'</div>'+
   '<details id="stHint"><summary>给我一点提示</summary><p>'+esc(lesson.diagram?.steps?.[0]||lesson.question)+'</p>'+
   '<p class="small">想想什么条件改变时，原来的判断就会失效。</p></details>'+
   stField('evidence','我的判断与验证依据','','写下自己的理由、验证方式或具体卡点，只保存这段摘要。',3)+
   '<div class="between wrap"><details id="stKey"><summary>对照学习卡</summary><p>'+esc(lesson.insight)+'</p></details>'+
   '<button class="textlink" type="button" id="stConsult">请导师点评 '+icon('arrow')+'</button></div>'+
   '<label class="stField">自我核对<select name="result" required>'+opts.map(([key,name])=>'<option value="'+key+'">'+name+'</option>').join('')+'</select></label>'+
   '<div id="stNext" class="stHelp" role="status">跳过可直接关闭，不会影响学习状态。</div>'+
   '<label class="stAck"><input name="suggest" type="checkbox">同时提出一项教学策略，待我决定是否采纳</label>'+
   '<div id="stPropose" hidden></div>',
   '保存练习反馈',persist('practice',v=>{
     const independent=['independent','transfer'].includes(v.result);
     const draft={ref,status:independent?'已验证':'再练习',evidence:'自评 · '+opts.find(x=>x[0]===v.result)[1]+'。'+v.evidence.trim()};
     if(!v.evidence.trim())throw Error('请简要写下判断依据。');
     if(v.suggest)draft.proposal={action:v.action,observation:v.observation,check:v.check};
     return draft;
   },ref));
 const outcome=form.elements.result;
 form.elements.evidence.maxLength=350;
 $('stConsult').onclick=()=>{
   const attempt=form.elements.evidence.value.trim();
   if(!attempt){form.elements.evidence.focus();return}
   const help=$('coachDialog');
   if($('question').value.trim()||$('question').readOnly){
     $('stNext').textContent='问答窗口还有草稿或请求。请先处理，再请导师点评。';
     return;
   }
   openCoach('请评价这次尝试。先指出判断成立的条件，区分题目信息不足和我的误解，再给一个提示，不替我认定掌握。\n'+
     [lesson.question,plan.prompt].filter((v,i,a)=>a.indexOf(v)===i).join('\n')+'\n我的尝试 · '+attempt);
   help.addEventListener('close',()=>{if(desk.open)form.elements.evidence.focus()},{once:true});
 };
 outcome.onchange=()=>{
   $('stNext').textContent=({
     hint:'下次先回忆关键条件，再决定是否需要提示。此次保留为再练习。',
     again:'可以检查是题目缺少条件、提示方式不合适，还是需要补充前置知识。暂不判定为知识盲区。',
     independent:'下次少给提示，换一个应用场景。验证仅代表你的自评。',
     transfer:'下次尝试给出一个反例。请在上方补充新场景与检验依据。'
   })[outcome.value]||'跳过不会影响状态。';
 };
 let aided=false;
 const usedHelp=()=>{
   if(aided||!($('stHint').open||$('stKey').open))return;
   if(!form.elements.evidence.value.trim()||$('stHint').open){
     aided=true;
     for(const x of outcome.options)if(['independent','transfer'].includes(x.value))x.disabled=true;
     if(outcome.selectedOptions[0]?.disabled)outcome.value='';
     $('stNext').textContent='已展开提示。这一轮先练习，下次不看提示再验证。';
   }
 };
 $('stHint').ontoggle=usedHelp;$('stKey').ontoggle=usedHelp;
 form.elements.suggest.onchange=()=>{
   const area=$('stPropose');
   area.hidden=!form.elements.suggest.checked;
   if(area.hidden){area.replaceChildren();return}
   const repeat=outcome.value==='again'||outcome.value==='hint';
   area.innerHTML=strategyFields({
     observation:'待检验的教学方式 · '+brief(lesson.topic,100),
     action:repeat?'先对照两个只差一个条件的例子，让我解释判断差异。':'面对一个新场景，先让我预测结果，按需给提示。',
     check:'用同等难度的新题比较两种教法，核对独立完成情况、提示次数和新增错误。'
   });
 };
}
function stopStudio(){
 deskForm('停止本机工作台','<p>已保存的学习卡和反馈会保留。临时对话会随服务关闭而结束。下次可以重新启动工作台。</p>',
   '停止服务',async()=>{
     await api('stop',{confirm:true});
     clearInterval(syncTimer);
     document.removeEventListener('visibilitychange',checkRecords);
     window.removeEventListener('focus',checkRecords);
     $('coachDialog').remove();
     document.querySelector('.shell').innerHTML='<main><h1>工作台已停止</h1><p class="lead">可以关闭本页了。重新启动本机服务即可继续学习。</p></main>';
   });
}
function exportSnapshot(){
 deskForm('导出离线看板','<p>下载包含全部成长记录和证据的私人 HTML。它可以离线查看，不含模型连接、个人目标或原始问答。</p><small>请存到仓库外的私人目录。此文件仅供浏览，不能代替日志备份。</small>',
   '下载看板',async()=>{
     const response=await fetch('/api/export',{headers:{'X-CoGrowth-Session':session},mode:'same-origin',cache:'no-store',redirect:'error'});
     if(!response.ok)throw Error('导出失败，请刷新页面并核对档案。');
     const link=document.createElement('a');
     link.href=URL.createObjectURL(await response.blob());
     link.download='CoGrowth-dashboard.html';
     link.click();
     setTimeout(()=>URL.revokeObjectURL(link.href),30000);
   });
}
document.addEventListener('click',async e=>{
 const target=e.target.closest('button');
 if(!target)return;
 const d=target.dataset;
 if(d.practice)return openPractice(d.practice);
 if(d.strategy)return openFeedback(d.strategy,'agent');
 if(d.change)return openFeedback(d.change,'change');
 if(!d.desk)return;
 switch(d.desk){
   case 'lab':openLab();break;
   case 'power':openPower();break;
   case 'new':openDraft();break;
   case 'strategy':openStrategy();break;
   case 'coach':openCoach();break;
   case 'stop':stopStudio();break;
   case 'snapshot':exportSnapshot();break;
   case 'refresh':
     try{await refreshRecords();notifyStudio('已同步本地记录')}
     catch(err){notifyStudio(err.message)}
     break;
   case 'askCard':
   case 'checkCard':{
     if(!active?.learning)return;
     const l=active.learning;
     const prompt=d.desk==='checkCard'?'请找出我可能忽略的一个前提，先问我一个能区分两种情况的反例题，不要直接给答案。':'请根据下面这张学习卡，给我一道不同场景的练习。先让我回答，按需给提示。';
     const level=practicePlan(active);
     const strategy=recent.find(r=>r.tags?.includes('教学策略')&&['已采纳','有效'].includes(r.state.agent)&&
       r.followups?.some(f=>f.kind==='practice'&&f.ref===active.id));
     openCoach(prompt+'\n主题 · '+l.topic+'\n卡片 · '+l.insight+'\n练习安排 · '+level.reason+(strategy?'\n我已选择的教法 · '+strategy.agent.action:''));
     break;
   }
 }
});
