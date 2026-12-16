/* GA4 EnergyIQ G-TFWQRN6LHS: page_view / cta_click / checkout_start */
(function(){
  if(window.__ga4Loaded)return;window.__ga4Loaded=true;
  var id='G-TFWQRN6LHS';
  var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id='+id;document.head.appendChild(s);
  window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}window.gtag=gtag;
  gtag('js',new Date());gtag('config',id,{send_page_view:true});
  gtag('event','page_view',{page_location:location.href,page_title:document.title});
  document.addEventListener('click',function(e){
    var el=e.target.closest?e.target.closest('a,button,[role="button"]'):null;if(!el)return;
    var text=(el.innerText||el.textContent||'').trim().slice(0,120);
    var href=el.href||'';var cta=el.getAttribute('data-cta')||'';
    gtag('event','cta_click',{cta_id:cta,link_text:text,link_url:href,page_location:location.href});
    if(/checkout|buy|subscribe|upgrade|payment|stripe|pricing|plan/i.test(href+' '+text)){
      gtag('event','checkout_start',{cta_id:cta,link_text:text,link_url:href,page_location:location.href});
    }
  },true);
})();
