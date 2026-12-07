/* Handled. service worker: keeps the app working offline */
var CACHE='kitchentable-v1';
var FILES=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png'];
self.addEventListener('install',function(e){e.waitUntil(caches.open(CACHE).then(function(c){return Promise.all(FILES.map(function(f){return c.add(f).catch(function(){})}))}).then(function(){return self.skipWaiting()}))});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(ks){return Promise.all(ks.filter(function(k){return k!==CACHE}).map(function(k){return caches.delete(k)}))}).then(function(){return self.clients.claim()}))});
self.addEventListener('fetch',function(e){
  var req=e.request;if(req.method!=='GET')return;var u=new URL(req.url);if(u.origin!==location.origin)return;
  if(/prices\.json$/.test(u.pathname)){e.respondWith(fetch(req,{cache:'no-store'}).catch(function(){return caches.match(req)}));return}
  var isPage=req.mode==='navigate'||/(^|\/)(index\.html)?$/.test(u.pathname);
  if(isPage){e.respondWith(fetch(req).then(function(r){var cp=r.clone();caches.open(CACHE).then(function(c){c.put('index.html',cp)});return r}).catch(function(){return caches.match('index.html').then(function(m){return m||caches.match('./')})}));return}
  e.respondWith(caches.match(req).then(function(m){return m||fetch(req).then(function(r){var cp=r.clone();caches.open(CACHE).then(function(c){c.put(req,cp)});return r})}));
});
