/* 关键词：iOS 弹簧 response damping 弹簧轨迹 关键帧 */
/* ios-spring.js —— iOS 弹簧的一段轨迹（response 响应时间 + damping 阻尼比，240 次/秒细分积分），拼成关键帧交给显卡播放。
   iosSpring(起点, 终点, 初速度, {response,damping}, 时长秒, 采样间隔秒) → [{t,x,v}...]；edge-pop.js、ui-fx.js 用它。 */
(function(){
  function spring(c){var w=2*Math.PI/c.response;return{k:w*w,c:2*c.damping*w}}
  window.iosSpring=function(x,to,v,cfg,dur,dt){var sp=spring(cfg),h=1/240,out=[{t:0,x:x,v:v}],t=0,next=dt||1/120;
    while(t<dur-1e-9){v+=(-sp.k*(x-to)-sp.c*v)*h;x+=v*h;t+=h;if(t>=next-1e-9){out.push({t:t,x:x,v:v});next+=dt||1/120}}return out};
})();
