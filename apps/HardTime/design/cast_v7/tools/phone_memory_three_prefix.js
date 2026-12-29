// memory run: every inmate is shown once (each one's pictures get loaded), then plays on as the bruiser
try { localStorage.setItem('hardTime.inmate', 'prisoner'); } catch {}
(() => { const go = (who, at) => setTimeout(() => { try { window.__HM_INMATE__(who); (window.__WHO__ ||= []).push(who); } catch (e) { console.error('switch ' + who + ' ' + e); } }, at); go('digger', 29000); go('bruiser', 31000); })();
