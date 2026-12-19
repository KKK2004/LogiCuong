(function(){
'use strict';
const $=id=>document.getElementById(id);
const key='lc-local-jobs-v3';
window.LCIntake={read(){try{const a=JSON.parse(localStorage.getItem(key)||'[]');return Array.isArray(a)?a:[]}catch{return[]}}};
function start(){
const f=$('intakeForm');if(!f)return;
const val=id=>$(id).value.trim();
const msg=t=>{$('intakeMsg').textContent=t};
function updateLabel(){
 const type=val('postType');
 $('moneyLabel').textContent=({parttime:'Lương theo giờ, ca hoặc tháng',intern:'Phụ cấp',fresher:'Lương',master:'Học phí'})[type]||'Lương, phụ cấp hoặc học phí';
 $('postSalary').placeholder=({parttime:'Ví dụ: 30.000 đồng/giờ',intern:'Ví dụ: 3 triệu đồng/tháng',fresher:'Ví dụ: 10–12 triệu đồng/tháng',master:'Ví dụ: 25 triệu đồng/học kỳ'})[type]||'Ghi cả đơn vị tiền và kỳ tính';
 $('incomeRow').hidden=!['fresher','parttime'].includes(type);
 $('ptFields').hidden=type!=='parttime';
 for(const id of ['noDegree','noExperience'])$(id).required=type==='parttime';
 $('awardRow').hidden=type!=='master';
}
$('postType').onchange=updateLabel;
for(const id of ['postUrl','postText','postTitle','postCompany','postType'])$(id).addEventListener('input',()=>{$('noDegree').checked=$('noExperience').checked=false});
f.onreset=()=>queueMicrotask(updateLabel);
updateLabel();
$('parsePost').onclick=()=>{
 const t=val('postText'), lines=t.split(/\n/).map(x=>x.trim()).filter(Boolean);
 const find=r=>lines.map(l=>l.match(r)).find(Boolean)?.[1]?.trim()||'';
 $('postTitle').value=find(/^(?:chương trình|vị trí|position|job title|tuyển dụng)\s*[:：-]\s*(.+)/i)||lines.find(l=>/part[ -]?time|bán thời gian|thực tập|intern|fresher|trainee|thạc sĩ|master|msc/i.test(l))?.slice(0,180)||'';
 $('postCompany').value=find(/^(?:trường|university|công ty|company|doanh nghiệp)\s*[:：-]\s*(.+)/i);
 $('postLocation').value=find(/^(?:địa điểm|location|nơi làm việc|địa chỉ)\s*[:：-]\s*(.+)/i);
 const m=t.match(/(?:hạn nộp|deadline|hạn ứng tuyển)\s*[:：-]?\s*(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})/i);
 $('postDeadline').value=m?`${m[3]}-${m[2].padStart(2,'0')}-${m[1].padStart(2,'0')}`:'';
 $('noDegree').checked=$('noExperience').checked=false;
 $('shift').value=find(/^(?:ca làm(?: việc)?|thời gian làm việc|giờ làm|shift)\s*[:：-]\s*(.+)/i);
 $('postType').value=/part[ -]?time|bán thời gian/i.test(t)?'parttime':/thạc sĩ|master|msc\b|học phí|tuition/i.test(t)?'master':/thực tập|intern|\btts\b|trainee/i.test(val('postTitle'))?'intern':/fresher|không yêu cầu kinh nghiệm|entry.level|nhân viên|mức lương|thu nhập/i.test(t)?'fresher':val('postType');
 let amount=find(/^(?:mức lương|lương(?: theo)?(?: giờ| ca| tháng)?|salary)\s*[:：-]\s*(.+)/i);
 const unit=find(/^lương(?: theo)? (giờ|ca|tháng)\s*[:：-]/i);
 if(unit&&amount&&!/\/|\bgiờ|theo ca|tháng/i.test(amount))amount+='/'+unit.toLowerCase();
 $('totalIncome').value=find(/^(?:tổng thu nhập|thu nhập|income)\s*[:：-]\s*(.+)/i);
 const allowance=find(/^(?:phụ cấp|trợ cấp|stipend|allowance)\s*[:：-]\s*(.+)/i);
 const tuition=find(/^(?:học phí|tuition(?: fees?)?)\s*[:：-]\s*(.+)/i);
 $('postSalary').value=val('postType')==='master'?tuition:val('postType')==='intern'?allowance||amount:amount;
 $('award').value=find(/^(?:học bổng|scholarship)\s*[:：-]\s*(.+)/i);
 updateLabel();
 msg('Đã gợi ý các trường. Kiểm tra và chỉnh sửa trước khi lưu; ô trống là chưa nhận diện được.');
};
f.onsubmit=e=>{e.preventDefault();let u;try{u=new URL(val('postUrl'));if(u.protocol!=='https:')throw Error()}catch{msg('Nhập link HTTPS hợp lệ.');return}
 const a=window.LCIntake.read();u.hash='';for(const k of [...u.searchParams.keys()])if(/^utm_|^fbclid$/i.test(k))u.searchParams.delete(k);const url=u.href;
 if(a.some(j=>j.url===url)){msg('Link này đã được lưu trên thiết bị.');return}
 if(!val('postTitle')||!val('postType')){msg('Điền vị trí và chọn loại tin.');return}
 const pt=val('postType')==='parttime';
 if(pt&&!window.isLogisticsTitle(val('postTitle'))){msg('Hãy ghi rõ nghiệp vụ Logistics trong tên vị trí, ví dụ nhân viên kho hoặc giao nhận.');return}
 if(pt&&(! $('noDegree').checked||! $('noExperience').checked)){msg('Cần xác nhận cả hai điều kiện từ nguồn tuyển dụng.');return}
 const j={...(pt?{noDegree:true,noExperience:true,shift:val('shift')}:{}),id:'local-'+(crypto.randomUUID?crypto.randomUUID():Date.now()),title:val('postTitle'),company:val('postCompany'),location:val('postLocation'),[({parttime:'salary',intern:'allowance',fresher:'salary',master:'tuition'})[val('postType')]]:val('postSalary'),income:(pt||val('postType')==='fresher')?val('totalIncome'):'',scholarship:val('postType')==='master'?val('award'):'',deadline:val('postDeadline'),url,type:val('postType'),source:/^(?:[^.]+\.)?facebook\.com$|^fb\.watch$/i.test(u.hostname)?'Facebook (cá nhân)':'Nhập tay (cá nhân)',note:'Tin nhập thủ công, chưa xác minh.',added:new Date().toISOString()};
 try{localStorage.setItem(key,JSON.stringify([...a,j]));f.reset();msg('Đã lưu trên trình duyệt này. Chưa đăng công khai.');window.dispatchEvent(new CustomEvent('lc-intake-change',{detail:{type:j.type}}));show()}catch{msg('Không thể lưu dữ liệu trên trình duyệt.')}
};
function show(){const a=window.LCIntake.read();$('localCount').textContent=`${a.length} tin riêng đã lưu`;const el=$('localItems');el.replaceChildren();for(const j of a){const row=document.createElement('div');row.className='tools';const label=document.createElement('span');label.textContent=j.title;const b=document.createElement('button');b.type='button';b.textContent='Xóa';b.onclick=()=>{if(!confirm('Xóa tin riêng này?'))return;localStorage.setItem(key,JSON.stringify(window.LCIntake.read().filter(x=>x.id!==j.id)));show();window.dispatchEvent(new Event('lc-intake-change'))};row.append(label,b);el.append(row)}}
$('exportLocal').onclick=()=>{const a=document.createElement('a');const u=URL.createObjectURL(new Blob([JSON.stringify(window.LCIntake.read(),null,2)],{type:'application/json'}));a.href=u;a.download='tin-rieng-LogiCuong.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};show();
}document.addEventListener('DOMContentLoaded',start);
})();
