(function(){
  var d=document,EN=d.documentElement.lang==='en',rm=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var live=/(^|\.)as-is\.gr$|\.pages\.dev$/.test(location.hostname);

  // intro film: plays once per visit when the site opens (with music when the browser allows)
  (function(){
    var seen=false;try{seen=sessionStorage.getItem('asis_intro')==='1'}catch(e){}
    if(seen||rm||/[?&]nointro/.test(location.search))return;
    try{sessionStorage.setItem('asis_intro','1')}catch(e){}
    var o=d.createElement('div');o.className='intro-film';o.setAttribute('role','presentation');
    o.innerHTML='<video src="/video/as-is-intro.mp4" poster="/video/as-is-logo.jpg" playsinline preload="auto"></video>'+
      '<button type="button" class="intro-sound" hidden>🔊 '+(EN?'Tap for sound':'הפעילו צליל')+'</button>'+
      '<button type="button" class="intro-skip">'+(EN?'Skip':'דלג')+' →</button>';
    d.body.appendChild(o);d.documentElement.classList.add('intro-on');
    var v=o.querySelector('video'),snd=o.querySelector('.intro-sound'),done=false,t;
    function close(){if(done)return;done=true;clearTimeout(t);o.classList.add('out');d.documentElement.classList.remove('intro-on');
      var vol=v.volume,f=setInterval(function(){vol=Math.max(0,vol-.1);v.volume=vol;if(vol<=0){clearInterval(f);v.pause()}},80);
      setTimeout(function(){o.remove()},1000)}
    function arm(ms){clearTimeout(t);t=setTimeout(close,ms)}
    o.addEventListener('click',function(e){if(e.target===snd)return;close()});
    snd.addEventListener('click',function(e){e.stopPropagation();v.muted=false;v.volume=1;v.currentTime=Math.min(v.currentTime,1);v.play();snd.hidden=true;arm(11000)});
    v.addEventListener('ended',close);v.addEventListener('error',close);
    v.muted=false;v.volume=1;
    var p=v.play();
    if(p&&p.then){p.then(function(){arm(11000)}).catch(function(){v.muted=true;v.play().then(function(){snd.hidden=false;arm(7000)}).catch(function(){setTimeout(close,2500)})})}
    else arm(11000);
  })();

  // private joke for Asi only: opened once via ?asi, then remembered on that device (?asi=off clears)
  (function(){
    var on=false,q=location.search;
    try{if(/[?&]asi=off/.test(q))localStorage.removeItem('asi_j');else if(/[?&]asi(=|&|$)/.test(q))localStorage.setItem('asi_j','1');on=localStorage.getItem('asi_j')==='1'}catch(e){on=/[?&]asi(=|&|$)/.test(q)&&!/asi=off/.test(q)}
    if(!on)return;
    var o=d.createElement('div');o.className='asi-j';o.innerHTML='<span>ASI EISAI MALAKAS!!</span>';
    o.onclick=function(){o.classList.add('out')};d.body.appendChild(o);
    setTimeout(function(){o.classList.add('out')},4000);setTimeout(function(){o.remove()},5000);
  })();
  // header
  var top=d.querySelector('.top');
  var fl=d.querySelector('.float');function onS(){if(fl)fl.classList.toggle('off',scrollY<500);if(top&&!d.body.classList.contains('plain'))top.classList.toggle('solid',scrollY>60)}
  addEventListener('scroll',onS,{passive:true});onS();
  // menu
  var menu=d.getElementById('menu'),burger=d.querySelector('.burger');
  if(burger){burger.onclick=function(){menu.hidden=false;d.documentElement.style.overflow='hidden'};
    menu.querySelector('.x').onclick=function(){menu.hidden=true;d.documentElement.style.overflow=''}}
  // hero slides
  var sl=[].slice.call(d.querySelectorAll('.slides img'));
  if(sl.length>1&&!rm){var i=0;setInterval(function(){sl[i].classList.remove('on');i=(i+1)%sl.length;sl[i].classList.add('on')},6500)}
  // parallax
  var par=[].slice.call(d.querySelectorAll('.bleed img'));
  if(par.length&&!rm){var t=false;function p(){par.forEach(function(im){var r=im.parentNode.getBoundingClientRect();if(r.bottom<0||r.top>innerHeight)return;var k=(r.top+r.height/2-innerHeight/2)/innerHeight;im.style.transform='translate3d(0,'+(k*-8)+'%,0)'});t=false}
    addEventListener('scroll',function(){if(!t){t=true;requestAnimationFrame(p)}},{passive:true});p()}

  // areas map (approximate locations of our properties)
  (function(){
    var els=[].slice.call(d.querySelectorAll('[data-map]'));if(!els.length)return;
    var he=(d.documentElement.lang||'he').indexOf('he')===0;
    var A=[
      ['קיפסלי','Kypseli',38.0060,23.7420],['פטיסיה','Patissia',38.0215,23.7350],['גלאצי','Galatsi',38.0240,23.7560],
      ['אמפלוקיפי','Ampelokipi',37.9905,23.7590],['נאו פסיכיקו','Neo Psychiko',38.0005,23.7775],['אקסרכיה','Exarchia',37.9850,23.7350],
      ['קולונוס','Kolonos',37.9950,23.7130],['פטרלונה','Petralona',37.9690,23.7085],['ניאוס קוסמוס','Neos Kosmos',37.9565,23.7285],
      ['פנגרטי','Pangrati',37.9670,23.7480],['זוגרפו','Zografou',37.9770,23.7740],['וירונס','Vyronas',37.9600,23.7600],
      ['ניאה סמירני','Nea Smyrni',37.9470,23.7160],['קליתאה','Kallithea',37.9550,23.7010],['פריסטרי','Peristeri',38.0120,23.7020],['דפני','Dafni',37.9510,23.7390],['קוקאקי','Koukaki',37.9620,23.7232]
    ];
    var P=[[37.9641,23.7226],[37.9628,23.7258],[37.965,23.769],[37.953,23.703],[37.945,23.717],[38.022,23.756],[37.975,23.771],[37.994,23.746],[37.966,23.706],[37.957,23.702],[37.986,23.736],[37.952,23.701],[37.962,23.707],[38.014,23.758],[38.001,23.739],[37.993,23.749],[37.997,23.773],[37.994,23.768],[37.969,23.708],[37.969,23.708],[37.978,23.769],[37.984,23.714],[38.002,23.719],[37.952,23.738],[37.961,23.731],[37.987,23.737],[37.987,23.737],[37.997,23.735],[37.959,23.708],[37.953,23.709],[37.953,23.709],[38.011,23.704],[38.011,23.734],[38.021,23.738],[37.996,23.714],[38.008,23.736],[37.994,23.747],[37.976,23.769],[37.959,23.729],[38.013,23.738],[38.005,23.749],[38.006,23.732],[37.965,23.71],[37.986,23.733],[37.998,23.712],[37.958,23.729],[37.95,23.72],[37.996,23.765],[37.991,23.744],[37.958,23.699],[38.022,23.741],[37.948,23.7],[38.009,23.736],[37.981,23.715],[37.989,23.712],[37.991,23.747],[37.949,23.695],[37.975,23.778],[37.987,23.733],[37.977,23.703],[38.026,23.75],[37.991,23.716],[37.971,23.708],[38,23.742],[37.954,23.725],[37.952,23.701],[37.952,23.701],[37.952,23.701],[37.952,23.698],[37.964,23.755],[37.97,23.712],[37.988,23.735],[38.002,23.743],[37.961,23.761],[37.963,23.728],[37.965,23.75],[38.004,23.718],[37.966,23.751],[37.965,23.725],[37.96,23.724],[37.963,23.715],[37.949,23.712],[37.991,23.749],[38.024,23.732],[37.954,23.715],[37.997,23.773],[37.987,23.744]];
    var seed=7;function rnd(){seed=(seed*9301+49297)%233280;return seed/233280}
    function init(el){
      if(el._m||!el.offsetWidth)return;el._m=1;
      var m=L.map(el,{zoomControl:false,attributionControl:true,dragging:false,scrollWheelZoom:false,doubleClickZoom:false,boxZoom:false,keyboard:false,touchZoom:false,tap:false});
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'© OpenStreetMap'}).addTo(m);
      var b=[];seed=7;
      P.forEach(function(p){var la=p[0]+(rnd()-.5)*.0025,ln=p[1]+(rnd()-.5)*.0032;b.push([la,ln]);
        L.marker([la,ln],{icon:L.divIcon({className:'am-dot',html:'<i></i>',iconSize:[12,12]}),interactive:false}).addTo(m)});
      A.forEach(function(a){
        L.marker([a[2],a[3]],{icon:L.divIcon({className:'am-lab',html:'<span>'+(he?a[0]:a[1])+'</span>',iconSize:[120,20],iconAnchor:[60,10]}),interactive:false,zIndexOffset:1000}).addTo(m);
      });
      L.marker([37.9715,23.7267],{icon:L.divIcon({className:'am-acro',html:'<span>'+(he?'אקרופוליס':'Acropolis')+'</span>',iconSize:[120,20],iconAnchor:[60,10]}),interactive:false}).addTo(m);
      m.fitBounds(b,{padding:[34,34]});el._map=m;el._b=b;
      function fix(){m.invalidateSize(false);m.fitBounds(b,{padding:[34,34]})}
      setTimeout(fix,300);setTimeout(fix,1200);
      if('ResizeObserver' in window){var lw=el.offsetWidth,lh=el.offsetHeight;new ResizeObserver(function(){if(el.offsetWidth!==lw||el.offsetHeight!==lh){lw=el.offsetWidth;lh=el.offsetHeight;fix()}}).observe(el)}
      var t=d.createElement('div');t.className='am-title';t.innerHTML='<b>'+(he?'הנכסים שלנו באתונה':'Our properties in Athens')+'</b><span>'+P.length+(he?' נכסים · מיקום משוער':' properties · approximate locations')+'</span>';el.appendChild(t);
    }
    function boot(){
      var io='IntersectionObserver' in window?new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting)init(e.target)})},{rootMargin:'300px'}):null;
      els.forEach(function(el){io?io.observe(el):init(el)});
      var j=d.querySelector('.journey');if(j)window.addEventListener('scroll',function(){els.forEach(init)},{passive:true});
      window.addEventListener('resize',function(){els.forEach(function(el){if(!el._m)init(el)})});
    }
    var c=d.createElement('link');c.rel='stylesheet';c.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';d.head.appendChild(c);
    var sc=d.createElement('script');sc.src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';sc.onload=boot;d.head.appendChild(sc);
  })();
  // sticky journey
  var st=[].slice.call(d.querySelectorAll('.j-steps li')),pics=[].slice.call(d.querySelectorAll('.j-pic > img, .j-pic > .amap'));
  if(st.length&&'IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){var n=st.indexOf(e.target);st.forEach(function(s,x){s.classList.toggle('on',x===n)});pics.forEach(function(s,x){s.classList.toggle('on',x===n)})}})},{rootMargin:'-45% 0px -45% 0px'});st.forEach(function(s){io.observe(s)})}
  st.forEach(function(s,n){s.addEventListener('mouseenter',function(){st.forEach(function(t,x){t.classList.toggle('on',x===n)});pics.forEach(function(t,x){t.classList.toggle('on',x===n)})})});
  // hover preview on service list
  var peek=d.querySelector('.peek');
  if(peek&&matchMedia('(hover:hover) and (min-width:861px)').matches){
    var imgs=peek.querySelectorAll('img'),x=0,y=0,cx=0,cy=0,run=false;
    function tick(){cx+=(x-cx)*.12;cy+=(y-cy)*.12;peek.style.transform='translate3d('+cx+'px,'+cy+'px,0)';if(run)requestAnimationFrame(tick)}
    d.querySelectorAll('.list a').forEach(function(a,n){
      a.addEventListener('mouseenter',function(){imgs.forEach(function(m,k){m.classList.toggle('on',k===n)});peek.classList.add('on');if(!run){run=true;tick()}});
      a.addEventListener('mouseleave',function(){peek.classList.remove('on');run=false});
      a.addEventListener('mousemove',function(e){x=Math.min(e.clientX+30,innerWidth-370);y=Math.max(90,Math.min(e.clientY-210,innerHeight-450))});
    });
  }
  // drag rail
  d.querySelectorAll('.rail').forEach(function(r){var down=false,sx=0,sl0=0;
    r.addEventListener('pointerdown',function(e){if(e.pointerType!=='mouse')return;down=true;sx=e.clientX;sl0=r.scrollLeft;r.classList.add('grab');e.preventDefault()});
    addEventListener('pointermove',function(e){if(down)r.scrollLeft=sl0-(e.clientX-sx)});
    addEventListener('pointerup',function(){down=false;r.classList.remove('grab')})});
  // source + notifications
  var q=new URLSearchParams(location.search),src=null;
  function ss(k,v){try{if(v===undefined)return sessionStorage.getItem(k);sessionStorage.setItem(k,v)}catch(e){return null}}
  try{src=JSON.parse(ss('src')||'null')}catch(e){}
  if(!src){src={s:q.get('utm_source')||(q.get('fbclid')?'facebook':q.get('gclid')?'google-ads':''),m:q.get('utm_medium')||'',c:q.get('utm_campaign')||'',r:d.referrer.slice(0,120),l:location.pathname};ss('src',JSON.stringify(src))}
  function ping(btn){if(!live)return;var b=JSON.stringify({btn:btn,page:location.pathname,src:src});try{if(!(navigator.sendBeacon&&navigator.sendBeacon('/api/click',new Blob([b],{type:'application/json'}))))fetch('/api/click',{method:'POST',keepalive:true,headers:{'content-type':'application/json'},body:b})}catch(e){}}
  d.querySelectorAll('[data-wa]').forEach(function(a){a.addEventListener('click',function(e){
    ping(a.getAttribute('data-wa'));
    if(!live||!/iPhone|iPad|Android/i.test(navigator.userAgent))return;
    e.preventDefault();var u=new URL(a.href),web=a.href;
    location.href='whatsapp://send?phone='+u.pathname.slice(1)+'&text='+encodeURIComponent(u.searchParams.get('text')||'');
    setTimeout(function(){if(!d.hidden)location.href=web},1200)})});
  // direct booking clicks (Guesty)
  d.querySelectorAll('[data-book]').forEach(function(a){a.addEventListener('click',function(){ping('book-'+a.getAttribute('data-book'))})});
  var gw=d.querySelector('[data-book-search]');if(gw){var sent=0;gw.addEventListener('click',function(e){var b=e.target.closest('button');if(b&&/search|חיפוש|availability/i.test(b.textContent+' '+(b.getAttribute('aria-label')||''))&&!sent){sent=1;ping('book-search');setTimeout(function(){sent=0},4000)}},true)}
  // form
  var f=d.getElementById('lead');
  if(f){var out=d.getElementById('out');f.addEventListener('submit',function(e){
    e.preventDefault();var v=new FormData(f);
    if(!String(v.get('name')).trim()){out.textContent=EN?'Please enter your name.':'נא למלא שם.';f.elements.name.focus();return}
    if(String(v.get('phone')).replace(/\D/g,'').length<7){out.textContent=EN?'Please enter a valid phone number.':'נא למלא מספר טלפון תקין.';f.elements.phone.focus();return}
    if(!f.elements.ok.checked){out.textContent=EN?'Please confirm the consent box.':'נא לאשר את העברת הפרטים.';f.elements.ok.focus();return}
    if(!live){out.textContent=EN?'Preview: on the live site this form is sent to us at once.':'תצוגה מקדימה: באתר החי הטופס נשלח אלינו מיד.';return}
    out.textContent=EN?'Sending…':'שולח…';
    fetch('/api/lead',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({name:v.get('name'),phone:v.get('phone'),goal:v.get('goal'),msg:v.get('msg'),website:v.get('website'),page:location.pathname,src:src})})
    .then(function(r){if(!r.ok)throw 0;f.reset();out.textContent=EN?'Received, thank you. We will get back to you soon.':'קיבלנו, תודה. נחזור אליכם בהקדם.'})
    .catch(function(){out.textContent=EN?'Sending failed. Message us on WhatsApp: +972 54-622-1414':'השליחה לא הצליחה. כתבו לנו בוואטסאפ: ‎+972 54-622-1414'})})}
})();
