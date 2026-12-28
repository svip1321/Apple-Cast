/* 关键词：边缘弹出 iOS 音量条 HUD 弹出动画 消失动画 从屏幕边缘弹出 收回边缘 选项卡弹出 弹窗动画 */
/* edge-pop.js —— 照着 iOS 音量条录屏（60 帧逐帧量出来的）做的弹出 / 消失动画（通用，可复用）。
   录屏里音量条是这样动的：
     弹出（约 0.6 秒）：整条先藏在屏幕边缘外面，同时被压扁（垂直方向只有 42% 高、宽度 86%）；
       然后从边缘里滑出来——位置走得快（约 0.12 秒就露出全身，0.35 秒到位），高度舒展得慢一点（0.6 秒才完全长满），
       全程平滑减速、没有回弹冲过头；以中心线为轴上下同时长开。
     消失（约 0.15~0.3 秒）：一边往边缘里加速滑回去、一边压扁（高度缩到一半左右），整条钻进边缘，没有淡出。
   这里：位置 / 宽度 / 高度三个通道各用一个无回弹的 iOS 弹簧（response .30 / .45 / .40，damping 1），轨迹预先算好交给显卡播放；
   消失用加速曲线，最后 1/4 才淡出（我们的选项卡离边缘比较远，淡出一下更干净）。
   打断：弹出到一半就要消失（或反过来）时，从此刻的真实位置和大小接着走，不会跳。
   只动 translate / scale / opacity 三个独立属性，不会覆盖元素自己的 transform（比如 translate(-50%,-50%) 居中）。
   用法：edgePop.in(元素,'left'|'right'|'top'|'bottom',完成回调,选项)；edgePop.out(元素,方向,完成回调,选项)；edgePop.stop(元素)。
   选项 {uniform:.6}：不压扁，宽高等比例缩放——藏在边缘时是 60% 大小，滑出来长到 100%；收回时从 100% 缩到藏进边缘时的 60%。
   选项 {mid:true}：从那条边的「正中间」钻出来 / 钻回去——藏起来时元素中心对准屏幕那条边的中点，滑出来的同时斜着归位（猫羽雫、设置卡片用）。须在 js/ios-spring.js 之后加载；软件里用于弹窗（底边）和提示（底边），见 js/ui-fx.js。 */
(function(){
  var motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
  var ST=new WeakMap(),A0=.86,C0=.42,ORG={left:'0% 50%',right:'100% 50%',top:'50% 0%',bottom:'50% 100%'};
  function zf(el){var z=1;for(var e=el;e&&e.nodeType===1;e=e.parentElement){var v=parseFloat(getComputedStyle(e).zoom);if(v>0)z*=v}return z}
  function horiz(side){return side==='left'||side==='right'}
  /* 要整个藏到边缘外面，需要往那条边走多远（元素自己的 CSS 像素；带 zoom 的弹窗也准） */
  function gap(el,side){var r=el.getBoundingClientRect(),z=zf(el),m=8;
    return (side==='left'?-(r.right+m):side==='right'?innerWidth-r.left+m:side==='top'?-(r.bottom+m):innerHeight-r.top+m)/z}
  /* 三个通道的进度（0 = 藏在边缘外、压扁；1 = 原位原大小） → 画面 */
  function look(g,side,p,a,c,op,K,m){var a0=K?K.a0:A0,c0=K?K.c0:C0,t=g*(1-p),w=(m||0)*(1-p),sa=a0+(1-a0)*a,sc=c0+(1-c0)*c,h=horiz(side);
    return{translate:h?t.toFixed(2)+'px '+w.toFixed(2)+'px':w.toFixed(2)+'px '+t.toFixed(2)+'px',scale:h?sa.toFixed(4)+' '+sc.toFixed(4):sc.toFixed(4)+' '+sa.toFixed(4),opacity:op.toFixed(3)}}
  /* 此刻（可能正在动画中）的三个通道进度：直接读当前画面，被打断时从这里接着走 */
  function now(el,side,g,K){var a0=K?K.a0:A0,c0=K?K.c0:C0;var cs=getComputedStyle(el),h=horiz(side),tr=(cs.translate||'').split(' '),sc=(cs.scale||'').split(' ');
    var t=parseFloat(h?tr[0]:tr[1]);if(isNaN(t))t=0;var sx=parseFloat(sc[0]),sy=sc.length>1?parseFloat(sc[1]):sx;if(isNaN(sx))sx=sy=1;
    var sa=h?sx:sy,sco=h?sy:sx;return{p:g?1-t/g:1,a:(sa-a0)/(1-a0),c:(sco-c0)/(1-c0),o:+cs.opacity}}
  function cut(L,to){var n=L.length-1;while(n>2&&Math.abs(L[n-1].x-to)<5e-4&&Math.abs(L[n-1].v)<5e-3)n--;return n}
  function run(el,side,kf,D,fill,done){var a=el.animate(kf,{duration:D*1000,easing:'linear',fill:fill}),st={a:a,side:side};ST.set(el,st);
    a.onfinish=function(){if(ST.get(el)!==st)return;if(fill!=='forwards'){ST.delete(el);el.style.transformOrigin=''}if(done)done()};return a}
  function kOf(o){if(!o)return null;var u=o.uniform;return{a0:u!=null?u:A0,c0:u!=null?u:C0,uni:u!=null,mid:!!o.mid}}   /* 等比例：两个方向同一个起始比例；mid：从边的正中间出入 */
  /* mid：藏起来时元素中心要挪到那条边的中点，横向（或纵向）要补多少 */
  function midOf(el,side){var r=el.getBoundingClientRect(),z=zf(el);return (horiz(side)?innerHeight/2-(r.top+r.height/2):innerWidth/2-(r.left+r.width/2))/z}
  function prep(el,side,K){var old=ST.get(el),g0=old&&old.g,s=null;
    if(old&&old.a&&old.a.playState!=='idle'){s=now(el,side,g0,K);old.a.cancel()}
    el.style.transformOrigin=ORG[side];var g=gap(el,side),m=0;
    if(K&&K.mid){if(old&&old.m!=null&&s)m=old.m;else{var a=el.animate([{translate:'0px 0px',scale:'1'}],{duration:1,fill:'forwards'});m=midOf(el,side);a.cancel()}}   /* 在原位（未变形）量中心 */
    return{s:s,g:g,m:m}}
  window.edgePop={
    in:function(el,side,done,opt){side=side||'bottom';if(!el)return null;
      if(motionPreference.matches||!el.animate||!window.iosSpring){window.edgePop.stop(el);if(done)done();return null}
      var K=kOf(opt),q=prep(el,side,K),s=q.s||{p:0,a:0,c:0,o:1},dt=1/60,T=1.2;
      if(K&&K.uni){var m=(s.a+s.c)/2;s.a=s.c=m}   /* 等比例：宽高用同一个进度 */
      var P=iosSpring(s.p,1,0,{response:.30,damping:1},T,dt),A=iosSpring(s.a,1,0,{response:K&&K.uni?.40:.45,damping:1},T,dt),C=K&&K.uni?A:iosSpring(s.c,1,0,{response:.40,damping:1},T,dt);
      var n=Math.max(cut(P,1),cut(A,1),cut(C,1)),D=P[n].t,kf=[];
      for(var i=0;i<=n;i++){var o=look(q.g,side,i===n?1:P[i].x,i===n?1:A[i].x,i===n?1:C[i].x,Math.min(1,s.o+(1-s.o)*Math.min(1,i/6)),K,q.m);o.offset=Math.min(1,P[i].t/D);kf.push(o)}
      var a=run(el,side,kf,D,'backwards',done);ST.get(el).g=q.g;ST.get(el).m=q.m;ST.get(el).K=K;return a},
    out:function(el,side,done,opt){var st0=ST.get(el);side=side||(st0&&st0.side)||'bottom';if(!el)return null;
      if(motionPreference.matches||!el.animate){window.edgePop.stop(el);if(done)done();return null}
      var K=opt?kOf(opt):(st0&&st0.K)||null,q=prep(el,side,K),s=q.s||{p:1,a:1,c:1,o:1};if(K&&K.uni){var m=(s.a+s.c)/2;s.a=s.c=m}var D=.2+.12*Math.min(1,Math.abs(q.g)/900),N=Math.ceil(D*60),kf=[];   /* 离边缘越远稍微多给一点时间 */
      for(var i=0;i<=N;i++){var t=i/N,e=t*t*t,eS=1-Math.pow(1-t,2);   /* 位置：加速滑进边缘；大小：先收（压扁），跟录屏一样 */
        var o=look(q.g,side,s.p*(1-e),s.a*(1-eS),s.c*(1-eS),s.o*(t<.72?1:1-(t-.72)/.28),K,q.m);o.offset=t;kf.push(o)}
      var a=run(el,side,kf,D,'forwards',done);ST.get(el).g=q.g;ST.get(el).m=q.m;ST.get(el).K=K;return a},
    stop:function(el){var st=ST.get(el);if(st&&st.a)st.a.cancel();ST.delete(el);if(el)el.style.transformOrigin=''}
  };
})();
