import {createIcons, ScanLine, History, ChartNoAxesCombined, CircleHelp, Link2, X, Clipboard,
  Globe, GitBranch, ShieldAlert, ShieldCheck, ShieldQuestion, Download, Gauge, ChevronRight,
  ListFilter, ArrowUpRight, Layers, Info, Trash2, ChartColumn, FlaskConical, LockKeyhole,
  Ruler, Network, Route, Hash, Check} from 'lucide'
import {clsx} from 'clsx'
import {twMerge} from 'tailwind-merge'

const $ = id => document.getElementById(id)
const cn = (...args) => twMerge(clsx(args))
const icons = {ScanLine,History,ChartNoAxesCombined,CircleHelp,Link2,X,Clipboard,Globe,
  GitBranch,ShieldAlert,ShieldCheck,ShieldQuestion,Download,Gauge,ChevronRight,ListFilter,
  ArrowUpRight,Layers,Info,Trash2,ChartColumn,FlaskConical,LockKeyhole,Ruler,Network,Route,Hash,Check}
function drawIcons(){createIcons({icons,attrs:{'aria-hidden':'true'}})}
const make = (tag, text, classes) => {
  const el = document.createElement(tag)
  if (text != null) el.textContent = text
  if (classes) el.className=classes
  return el
}
function icon(name){
  const el=make("i")
  el.setAttribute("data-lucide",name)
  return el
}
const number = (v,n=0) => v.toLocaleString('vi-VN',{maximumFractionDigits:n})
const points = v => number(100*v,1)
const percent = v => number(v*100,2)+'%'
const labels = {low:'Nguy cơ thấp',review:'Cần kiểm tra thêm',high:'Nguy cơ cao'}
const descriptions = {
  low:'Điểm thấp chưa xác nhận trang chính gốc. Hãy kiểm tra liên kết trước khi nhập thông tin cá nhân.',
  high:'Điểm tên miền đạt ngưỡng cảnh báo. Hãy kiểm tra lại nguồn gửi trước khi đăng nhập.',
  review:'Điểm tên miền nằm giữa hai ngưỡng. Chưa đủ cơ sở để xác định trang có giả mạo hay không.'
}
const samples=[...document.querySelectorAll('.examples button')]
let startup, current, busy=false
function pathCounts(suffix){
  const rest=suffix.split('#',1)[0].replace(/\/+$/,'')
  const q=rest.indexOf('?'), path=q<0?rest:rest.slice(0,q), query=q<0?'':rest.slice(q+1)
  if(!path.replaceAll('/','')&&!query)return null
  const len=s=>Array.from(s).length, parts=path.split('/').filter(Boolean)
  const count=c=>rest.split(c).length-1
  const longest=re=>Math.max(0,...(rest.match(re)||[]).map(len))
  return [len(path),parts.length,Math.max(0,...parts.map(len)),(rest.match(/[0-9]/g)||[]).length,
    count('-'),count('_'),count('.'),count('%'),len(query),query.split('=').length-1,
    query.split('&').length-1,count('@'),count(':'),longest(/[a-zA-Z]+/g),longest(/[0-9]+/g),
    Array.from(rest).filter(c=>c.codePointAt(0)>127).length,count('+'),Number(/\.(?:php|html?|aspx?)$/i.test(path))]
}
function message(id,text=''){
  $(id).textContent=text
  $(id).hidden=!text
}
async function api(path,body){
  const res=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const data=await res.json()
  if(!res.ok)throw new Error(data.error||'Không thực hiện được yêu cầu.')
  return data
}
function showError(e,inline=false){
  message(inline?'error':'failure',e instanceof TypeError?'Mất kết nối với ứng dụng. Kiểm tra máy chủ cục bộ rồi thử lại.':e.message)
  if(inline)$('url').setAttribute('aria-invalid','true')
}
function row(parent,cells){
  const tr=make('tr')
  for(const v of cells){
    const td=make('td')
    td.append(v)
    tr.append(td)
  }
  parent.append(tr)
}
const pill = (kind,text=labels[kind]) => make('span',text,cn('pill',kind))
function fact(symbol,title,value){
  const line=make('div',null,'fact')
  const left=make('span')
  left.append(icon(symbol),title)
  line.append(left,make('b',value))
  return line
}
function display(result,mode='new'){
  current=result
  const {scores,verdict,host,values,cases}=result
  const latest=result.policy===startup.report.demo.policy
  $('path-panel').hidden=!latest||!result.path
  if(latest&&result.path){
    const p=result.path
    $('path-score').textContent=points(p.score)+' / 100'
    $('path-verdict').replaceChildren(pill(p.verdict))
    $('path-advice').textContent={
      high:'Đường dẫn có nhiều dấu hiệu đáng ngờ. Hãy xác minh liên kết trước khi nhập thông tin, kể cả khi tên miền có điểm thấp.',
      review:'Chưa đủ căn cứ để kết luận về đường dẫn này. Điểm tên miền bên dưới được tính riêng.',
      low:'Ít dấu hiệu đáng ngờ trong cấu trúc đường dẫn. Hãy xem cả kết quả tên miền bên dưới.'
    }[p.verdict]
  }
  $('preview').hidden=!latest||!result.preview
  $('output').hidden=false
  $('sample').hidden=mode==='new'
  $('sample').textContent=mode==='history'?(latest?'Đã lưu':'Bản cũ'):'Ví dụ'
  $('domain').textContent=host
  const kind=latest?verdict:'review'
  document.querySelector('.risk').dataset.kind=kind
  $('score').textContent=points(scores.host)
  $('score-label').textContent='Tên miền'
  $('arc').setAttribute('stroke-dasharray',String(100*scores.host)+' 100')
  $('verdict').textContent=latest?labels[kind]:'Kết quả bản cũ'
  const mark=icon({low:'shield-check',high:'shield-alert',review:'shield-question'}[kind])
  mark.id='verdict-icon'
  $('verdict-icon').replaceWith(mark)
  $('advice').textContent=latest?descriptions[kind]:'Hãy nhập lại URL để kiểm tra theo mô hình hiện tại.'
  $('consensus').textContent=latest?'Chỉ đánh giá tên miền':'Lịch sử trước khi cập nhật'
  if(latest&&startup.report.scopes){
    const rank=values[22].value??values[24].value
    $('consensus').textContent=(result.subdomain?'Miền cha · ':'')+'Tranco 2026 · '+(rank==null?'Chưa có hạng':'Hạng '+number(rank))
  }
  if(latest&&startup.report.popularity){
    const rank=values[21].value
    $('consensus').textContent='Tranco '+startup.report.popularity.date+' · '+(rank==null?'Chưa có hạng':'Hạng '+number(rank))
  }
  $('facts').replaceChildren(
    fact('ruler','Tên miền sau chuẩn hóa',number(values[0].value)+' ký tự'),
    fact('network','Số nhãn tên miền',values[1].value),
    fact('hash','Chữ số trong tên miền',values[4].value),
    fact('route','Dấu gạch ngang',values[6].value))
  $('neighbors').replaceChildren()
  const phish=cases.reduce((n,c)=>n+c.target,0)
  $('match-info').textContent=(latest?'So sánh theo tên miền. ':'Dữ liệu phiên bản cũ. ')+phish+'/5 hồ sơ tham khảo có nhãn giả mạo. Đây là nhãn của các hồ sơ khác.'
  if(latest&&result.neighbors){
    const n=result.neighbors
    $('match-info').textContent='Có '+number(n.total)+' hồ sơ tính cả các trường hợp đồng điểm ở vị trí thứ năm. '+number(n.phishing)+' hồ sơ mang nhãn giả mạo. Bảng hiển thị 5 ví dụ. Các nhãn này không tham gia tính điểm.'
  }
  for (const c of cases){
    const bar=make('div',null,'bar')
    const progress=make('progress')
    progress.max=1
    progress.value=Math.max(0,c.similarity)
    progress.setAttribute('aria-label','Độ tương đồng')
    bar.append(progress,percent(c.similarity))
    row($('neighbors'),['#'+c.id,c.length+' ký tự',bar,pill(c.target?'high':'low',c.target?'Giả mạo':'Hợp pháp')])
  }
  drawIcons()
}
function study(){
  const {scopes}=startup.report
  const baseline=startup.report.legacy??startup.report
  if(scopes){
    $('scopes').hidden=false
    const sub=scopes.home.subdomains
    $('scope-intro').textContent='Tập học có '+number(scopes.home.train)+' trang chủ'+(sub?', trong đó có '+number(sub.train)+' tên miền phụ':'')+'. Mô hình đường dẫn học từ '+number(scopes.path.train)+' liên kết có đường dẫn hoặc tham số.'
    const comparisons=[['Trang chủ · v2',scopes.home.v2],['Trang chủ · v2.1',scopes.home.test.all]]
    if(sub)comparisons.push(['Tên miền phụ · v2',sub.test.all.v2],['Tên miền phụ · v2.1',sub.test.all.after])
    comparisons.push(['Đường dẫn · hiện tại',scopes.path.test.all])
    for(const [title,m] of comparisons){
      row($('scope-rows'),[title,number(m.n),percent(m.f1),number(m.high[0]),number(m.low[1]),number(m.review[0]+m.review[1])])
    }
  }
  const infra=startup.report.infrastructure
  if(infra){
    $('infra').hidden=false
    $('infra-summary').textContent='So sánh F1 trên bốn tập kiểm thử. Bản thử nghiệm học trên '+number(infra.rows)+' mẫu, có '+number(infra.test_rows)+' tên miền kiểm thử mới. Chỉ bản dùng tên miền và Tranco 2026 có thể so sánh trực tiếp khi nhập URL.'
    for(const [key,title] of [['deployed','Mốc Tranco 2019'],['combined_2019','Gộp dữ liệu · Tranco 2019'],
      ['combined_2026','Gộp dữ liệu · Tranco 2026'],['add_age','Tranco 2026 + tuổi miền'],
      ['add_dns','Tranco 2026 + DNS'],['missing_flags','Tranco 2026 + cờ có dữ liệu'],
      ['add_both','Tranco 2026 + tuổi miền + DNS']]){
      row($('infra-results'),[title,...infra.f1[key].map(percent)])
    }
    $('infra-matched').textContent='Dữ liệu cũ thiếu tuổi miền và DNS. Để giảm ảnh hưởng của việc thiếu dữ liệu, khi chỉ xét các mẫu mới có tuổi miền và phân giải DNS thành công, nhóm huấn luyện lại mô hình cây. Trên '+number(infra.matched_rows)+' tên miền kiểm thử, thêm tuổi và DNS đổi F1 từ '+percent(infra.matched.combined_2026)+' thành '+percent(infra.matched.add_both)+'.'
    $('infra-ssl').textContent='Thử riêng trên UCI 327 (2015), thêm biến SSL làm F1 đổi từ '+percent(infra.ssl.url_infra)+' thành '+percent(infra.ssl.url_infra_ssl)+'. Bộ 2026 không có dữ liệu chứng chỉ.'
  }
  const {sizes,models,gallery,disagreements,host_train,host_val,comparison,selected,ngrams,reference,popularity}=baseline
  $('training').textContent=comparison
    ? 'Mô hình tên miền học trên PhiUSIIL và Kaggle. '+(reference?'Hai tập xác thực cùng tham gia chọn ngưỡng. ':'Ngưỡng được chọn trên PhiUSIIL. ')+'Mô hình URL và hồ sơ tham khảo chỉ dùng PhiUSIIL.'
    : 'Mô hình tên miền và mô hình đối chứng URL được huấn luyện trên PhiUSIIL.'
  if(comparison){
    $('external').hidden=false
    $('comparison-note').textContent=(popularity?'So với bản 21 biến và chuỗi ký tự, bản mới thêm hạng Tranco và chọn ngưỡng trên hai nguồn. ':'')+'Kaggle được chia theo nhóm tên miền. Mendeley chỉ dùng để kiểm thử. Nhóm cần kiểm tra thêm chưa được kết luận.'
    const review=m=>percent((m.review[0]+m.review[1])/m.n)
    for(const [key,label] of [['uci_test','PhiUSIIL'],['test','Kaggle'],['webpage','Mendeley']]){
      const before=comparison[key][reference??'original'], after=comparison[key][selected]
      const pair=(a,b)=>number(a)+' → '+number(b)
      row($('comparisons'),[label,number(after.n),percent(before.f1),percent(after.f1),
        pair(before.high[0],after.high[0]),pair(before.low[1],after.low[1]),review(before)+' → '+review(after)])
    }
  }
  for(const [title,value] of [['Học tên miền',host_train??sizes.train],['Chọn ngưỡng',host_val??sizes.val],['Test PhiUSIIL',sizes.test],['Hồ sơ tham khảo',gallery]]){
    const card=make('div',title,'card text-slate-600')
    card.append(make('strong',number(value),'text-slate-900'))
    $('stats').append(card)
  }
  for(const key of ['host','url']){
    const m=models[key]
    row($('models'),[key==='url'?'URL · 17 biến':'Tên miền · '+m.features+' biến'+(ngrams?' + n-gram':''),points(m.threshold),
      percent(m.precision),percent(m.recall),percent(m.f1),number(m.fp),number(m.fn)])
  }
  $('diff').textContent='Khi giữ nguyên đường dẫn, hai mô hình bất đồng ở '+number(disagreements)+' trên '+number(sizes.test)+' hồ sơ. Bảng này dùng ngưỡng tối ưu F1 riêng cho từng mô hình. Ứng dụng chỉ dùng điểm tên miền với hai ngưỡng chung.'
  const {low,high,target}=baseline.bounds
  $('bounds').textContent='Ngưỡng dưới ('+number(100*low,3)+') được chọn theo mục tiêu recall '+percent(target)+(reference?' trên từng nguồn':'')+', ngưỡng trên ('+number(100*high,3)+') theo mục tiêu precision '+percent(target)+(reference?' khi hai nguồn có trọng số bằng nhau':'')+'. Đây là mục tiêu trên tập xác thực.'
  const {accepted,rejected,counts}=baseline.demo
  $('coverage').textContent='Bộ nhập liệu nhận '+number(accepted)+' URL và từ chối '+number(rejected)+' URL. Có '+percent((counts.review[0]+counts.review[1])/accepted)+' lượt cần kiểm tra thêm.'
  for(const kind of ['low','review','high']){
    const [good,bad]=counts[kind]
    row($('combined'),[pill(kind),number(good+bad),number(good),number(bad)])
  }
  $('missed').textContent='Trong nhóm nguy cơ thấp vẫn có '+number(counts.low[1])+' URL giả mạo. PhiUSIIL thiếu trang con hợp pháp nên chưa thể đo tỷ lệ báo nhầm trên nhóm này.'
}
function modal(title,...items){
  $('modal-title').textContent=title
  $('contents').replaceChildren(...items.map(item=>typeof item==='string'?make('p',item):item))
  drawIcons()
  $('modal').showModal()
}
$('close').onclick=()=>$('modal').close()
$('help').onclick=()=>modal('Cách kiểm tra đường dẫn',
  'Dán URL HTTP hoặc HTTPS hoặc nhập tên miền. Chọn Phân tích để xem điểm và năm hồ sơ gần nhất. Các mẫu minh họa sử dụng tên miền example.com và example.org.',
  'Ô nhập giữ đường dẫn và tham số để bạn kiểm tra lại. Trình duyệt chỉ gửi địa chỉ gốc và các số đếm đến mô hình cục bộ. Phần sau dấu # được bỏ qua. Điểm thấp không bảo đảm an toàn.',
  'Mọi phép tính chạy trên máy này. Lịch sử SQLite lưu tên miền và kết quả, không lưu đường dẫn, nội dung truy vấn hay phần sau dấu #. Tránh nhập thông tin cá nhân.')
$('path-detail').onclick=()=>{
  const {low,high}=current.path.bounds
  modal('Điểm đường dẫn','Mô hình riêng dùng 18 đặc trưng, gồm độ dài, số đoạn, chữ số và ký tự đặc biệt trong đường dẫn và truy vấn. Hệ thống không lưu chuỗi đường dẫn hay tham số.',
    'Dưới '+points(low)+' điểm là nguy cơ thấp, từ '+points(high)+' điểm là nguy cơ cao. Khoảng giữa cần kiểm tra thêm. Hai điểm không được cộng hay lấy trung bình.')
}
$('preview').onclick=()=>{
  const p=current.preview
  if(!p)return
  modal('So sánh hai phiên bản',
    fact('globe','Đang dùng · '+labels[current.verdict],points(current.scores.host)+' / 100'),
    fact('flask-conical','Thử nghiệm · '+labels[p.verdict],points(p.score)+' / 100'),
    fact('chart-column','Tranco '+p.date,p.rank==null?'Chưa có hạng':'Hạng '+number(p.rank)),
    'Bản thử nghiệm học thêm dữ liệu 2026 và dùng thứ hạng mới. Mỗi bản có ngưỡng riêng. Điểm chưa được hiệu chỉnh thành xác suất.',
    'Bản thử nghiệm từng dùng nhãn của cả trang con để học điểm tên miền. Bản tách riêng chỉ học điểm tên miền từ trang chủ. Tuổi miền, DNS và SSL chỉ dùng trong thực nghiệm.')
}
$('reason').onclick=()=>{
  if(current.policy!==startup.report.demo.policy)return modal('Kết quả bản cũ','Hãy phân tích lại URL để xem cách tính hiện tại.')
  const {scores,values,bounds,subdomain}=current
  const comparison=startup.report.scopes?.home.subdomains?.test.split_tfidf
  if(startup.report.scopes)return modal('Cơ sở đánh giá tên miền',
    ...(subdomain?[
      fact('network','Miền cha',subdomain.parent),
      fact('git-branch','Phần tên miền phụ',subdomain.prefix),
      fact('ruler','Cấu trúc và hạng miền cha · 2/3',points(subdomain.structure)+' / 100'),
      fact('hash','Cụm ký tự · 1/3',points(subdomain.characters)+' / 100'),
      ...(subdomain.parent_weight?[
        fact('gauge','Điểm trước khi xét miền cha',points(subdomain.base)+' / 100'),
        fact('globe','Điểm miền cha',points(subdomain.parent_score)+' / 100'),
        fact('chart-column','Trọng số miền cha',percent(subdomain.parent_weight)),
        'Miền cha có điểm thấp và thuộc Top 10.000 Tranco ở cả hai mốc. Trọng số dựa trên nhãn của tiền tố ở tập học. Điểm thấp chưa xác nhận trang chính gốc.'
      ]:['Giữ nguyên điểm tên miền phụ vì chưa đủ điều kiện kế thừa điểm miền cha.']),
      ...(subdomain.private?['Tên miền khớp một hậu tố riêng trong Public Suffix List. Các trang cùng nền tảng có thể do nhiều người quản lý.']:[])
    ]:['Mô hình học từ các địa chỉ trang chủ và sử dụng hạng Tranco 2019 và 2026. Trang con mang nhãn giả mạo không tự động gán nhãn cho cả tên miền.']),
    'Dưới '+points(bounds.low)+' điểm là nguy cơ thấp, từ '+points(bounds.high)+' điểm là nguy cơ cao. Khoảng giữa cần kiểm tra thêm. Điểm không phải xác suất đã hiệu chỉnh.',
    'Hồ sơ tham khảo và điểm đường dẫn không tham gia tính điểm tên miền.',
    ...(subdomain?.split&&comparison?[
      make('h3','Thử nghiệm tách TF-IDF','mt-5'),
      'Tiền tố và miền cha dùng hai bộ từ vựng riêng. Chỉ so sánh khi miền cha thuộc Top 10.000 Tranco ở cả hai mốc và tên miền nằm ngoài nhóm PRIVATE.',
      fact('hash','Điểm ký tự sau khi tách',points(subdomain.split.characters)+' / 100'),
      fact('flask-conical','Điểm thử nghiệm · 1/3 ký tự',points(subdomain.split.scores[1/3])+' / 100'),
      fact('flask-conical','Điểm thử nghiệm · 30% ký tự',points(subdomain.split.scores['0.3'])+' / 100'),
      'Kết luận vẫn dùng v2.1. Trong '+number(comparison['v2.1'].n)+' mẫu kiểm thử, số mẫu giả mạo bị xếp thấp tăng từ '+comparison['v2.1'].low[1]+' lên '+comparison['0.3'].low[1]+' khi dùng phương án 30%.'
    ]:[]))
  const count=startup.report.models.host.features
  const unusual=values.slice(0,count).filter(v=>v.value!=null&&!v.categorical&&(v.value>v.high||v.value<v.low)).map(v=>v.name)
  modal('Cơ sở đánh giá',
    fact('globe','Điểm tên miền',points(scores.host)+' / 100'),
    'Áp dụng cho mọi URL hợp lệ. Dưới '+number(100*bounds.low,3)+' điểm là nguy cơ thấp, từ '+number(100*bounds.high,3)+' điểm là nguy cơ cao. Các điểm ở giữa cần kiểm tra thêm. Hệ thống so sánh trước khi làm tròn.',
    startup.report.ngrams
      ? 'Điểm là trung bình của hai mô hình. Một mô hình dùng '+count+' đặc trưng'+(startup.report.popularity?' gồm cả hạng Tranco':' cấu trúc')+', mô hình kia học các chuỗi từ 2 đến 4 ký tự trong tên miền. Điểm chưa được hiệu chỉnh thành xác suất thực tế.'
      : 'Mô hình dùng '+count+' đặc trưng tên miền. Điểm chưa được hiệu chỉnh thành xác suất thực tế.',
    ...(startup.report.popularity?['Hạng Tranco của nhóm tên miền được tra từ SQLite ngày '+startup.report.popularity.date+'. Không tìm thấy hạng được xử lý như dữ liệu thiếu. Tên miền phổ biến vẫn có thể chứa trang giả mạo.']:[]),
    unusual.length?'Đặc trưng ngoài khoảng phân vị 5–95% của tập học gồm '+unusual.join(', ').toLowerCase()+'.':'Các giá trị số đều nằm trong khoảng phân vị 5–95% tương ứng của tập học.',
    fact('flask-conical','Đối chứng trên địa chỉ đã nhập',number(scores.url*100,3)+' / 100'),
    'PhiUSIIL thiếu ví dụ hợp pháp có đường dẫn con. Giao diện chỉ gửi địa chỉ gốc. Điểm đối chứng và nhãn của các hồ sơ tương tự không tham gia kết luận.')

}
$('features').onclick=()=>{
  const wrap=make('div',null,'overflow-x-auto')
  const table=make('table'),thead=make('thead'),tr=make('tr'),body=make('tbody')
  for(const h of ['Đặc trưng','Giá trị','Trung vị train'])tr.append(make('th',h))
  thead.append(tr)
  for(const v of current.values)row(body,[v.name,v.value==null?'Chưa có hạng':number(v.value,4),v.categorical?'—':number(v.median,4)])
  table.append(thead,body)
  wrap.append(table)
  if(startup.report.scopes&&current.policy===startup.report.demo.policy)return modal('Đặc trưng tên miền',
    current.subdomain?'Bảng hiển thị 25 biến chung. Mô hình tên miền phụ còn xét 31 biến về tiền tố, miền cha và hậu tố riêng, cùng các cụm 2–4 ký tự. Chọn “Xem lý do” để xem hai điểm thành phần.':'Mô hình dùng 21 biến cấu trúc và bốn cột hạng. Hạng không có dữ liệu được để thiếu.',wrap)
  const n=current.values.length-3
  const note=n>=21?' Mã hậu tố là mã phân loại. Mô hình chuỗi ký tự được giải thích ở phần cơ sở đánh giá.':''
  modal('Đặc trưng đã tính','Có '+n+' đặc trưng tên miền. Mô hình đối chứng URL dùng 14 dòng đầu và ba dòng cuối.'+note+(n===22?' Trung vị hạng chỉ tính trên các mẫu có hạng.':''),wrap)
}
$('matching').onclick=()=>modal('Đối chiếu theo nội dung',
  'Hệ thống chọn một hồ sơ mỗi nhóm tên miền trong tập huấn luyện PhiUSIIL, loại nhóm trùng với tên miền đã nhập và xếp hạng bằng độ tương đồng cosine của 14 đặc trưng tên miền. Thêm đường dẫn con không làm đổi danh sách này.',
  'Năm hồ sơ gần nhất được hiển thị kèm nhãn gốc. Các URL có cấu trúc giống nhau có thể thuộc hai lớp khác nhau. Nhãn tham khảo không tham gia tính điểm.')
$('download').onclick=()=>{
  const file=new Blob([JSON.stringify({result:current,models:startup.report.models},null,2)],{type:'application/json'})
  const link=make('a')
  link.download='phishlens-'+(current.id||'example')+'.json'
  link.href=URL.createObjectURL(file)
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function normalizeField(){
  const input=$('url')
  const text=input.value.trim()
  if(text.length>4096)return false
  // Keep the original authority and scheme. URL.host may rewrite ports or IPs.
  const match=/^(https?:\/\/)?([^/?#]+)([/?#].*)?$/i.exec(text)
  if(!match || /[\s\\\x00-\x1f\x7f]/.test(text) || match[2].includes('@') ||
     (!match[1] && /^[a-z][a-z0-9+.-]*:\/\//i.test(text)))return false
  try{
    const parsed=new URL(match[1]?text:'https://'+text)
    if(!parsed.hostname || parsed.username || parsed.password || match[2].endsWith(':'))return false
  }catch{return false}
  // Keep the visible URL editable. Build the request from this input on every scan.
  const url=(match[1]||'')+match[2]
  const suffix=match[3]||''
  const visible=/[?#]/.test(suffix)?text:text.replace(/\/+$/,'')
  if(input.value!==visible)input.value=visible
  const pathFeatures=startup?.report.scopes?pathCounts(suffix):null
  $('normalized').hidden=!pathFeatures
  return {url,pathFeatures}
}
function editing(){
  $('output').hidden=true
  $('normalized').hidden=true
  $('paste').hidden=!!$('url').value
  $('wipe').hidden=!$('paste').hidden
  message('error')
  $('url').removeAttribute('aria-invalid')
}
$('url').oninput=event=>{
  editing()
  if(event.inputType==='insertFromPaste'||event.inputType==='insertFromDrop')normalizeField()
}
$('url').onchange=normalizeField
$('url').onkeydown=event=>{
  if(event.key==='Enter'&&!event.isComposing){
    event.preventDefault()
    $('check').requestSubmit()
  }
}
$('wipe').onclick=()=>{$('url').value='';editing();$('url').focus()}
$('paste').onclick=async()=>{
  try{$('url').value=await navigator.clipboard.readText();editing();normalizeField()}
  catch{message('error','Chọn ô nhập và dán trực tiếp bằng Ctrl+V hoặc ⌘+V.')}
  $('url').focus()
}
function pending(active){
  busy=active
  for(const b of [...samples,$('submit'),$('paste'),$('wipe')])b.disabled=active
  $('url').readOnly=active
  $('submit').querySelector('span').textContent=active?'Đang xử lý…':'Phân tích'
}
async function analyze(value){
  if(!startup||busy)return
  if($('url').value!==value){
    $('url').value=value
    editing()
  }
  message('error')
  if(!value.trim()){message('error','Hãy nhập URL hoặc chọn một mẫu bên dưới.');$('url').focus();return}
  const request=normalizeField()
  if(!request){
    message('error','Nhập tên miền hoặc URL HTTP(S) hợp lệ, không kèm thông tin đăng nhập.')
    $('url').setAttribute('aria-invalid','true')
    $('url').focus()
    return
  }
  pending(true)
  try{
    const result=await api('scan',request)
    display(result)
    if($('scan').hidden)location.hash='scan'
    $('heading').focus({preventScroll:true})
    if(innerWidth<801)$('heading').scrollIntoView({block:'start'})
  }catch(e){showError(e,true);$('url').focus()}
  finally{pending(false)}
}
$('check').onsubmit=e=>{e.preventDefault();analyze($('url').value)}
function sample(i){editing();analyze(startup.samples[i])}
samples.forEach((button,i)=>button.onclick=()=>sample(i))
$('test-home').onclick=()=>sample(0)
$('test-path').onclick=()=>sample(1)
async function historyView(){
  const records=await api('history')
  $('empty').hidden=!!records.length
  $('records').hidden=$('clear').hidden=!records.length
  $('rows').replaceChildren()
  for(const r of records){
    const button=make('button','Xem lại','action')
    button.onclick=async()=>{
      try{
        const record=await api('history/'+r.id)
        $('url').value=''
        editing()
        display(record,'history')
        location.hash='scan'
      }catch(e){showError(e)}
    }
    const host=make('bdi',r.host,'block max-w-60 truncate')
    host.title=r.host
    row($('rows'),[host,new Date(r.created).toLocaleString('vi-VN'),r.policy===startup.report.demo.policy?points(r.score):'—',r.policy===startup.report.demo.policy?pill(r.verdict):'Bản cũ',r.path_verdict?pill(r.path_verdict):'—',button])
  }
}
$('clear').onclick=()=>$('confirm').showModal()
$('cancel').onclick=()=>$('confirm').close()
$('erase').onclick=async()=>{
  $('confirm').close()
  try{
    await api('history/clear',{confirm:true})
    $('url').value=''
    editing()
    display(startup.example,'example')
    await historyView()
  }catch(e){showError(e)}
}
async function route(){
  const name=['history','study'].includes(location.hash.slice(1))?location.hash.slice(1):'scan'
  message('failure')
  for(const link of document.querySelectorAll('nav a')){
    const key=link.hash.slice(1)
    $(key).hidden=key!==name
    if(key===name)link.setAttribute('aria-current','page')
    else link.removeAttribute('aria-current')
  }
  window.scrollTo(0,0)
  if(name==='history')await historyView()
}
window.addEventListener('hashchange',()=>route().catch(e=>showError(e)))
async function start(){
  drawIcons()
  startup=await api('start')
  $('status').textContent='Mô hình sẵn sàng'
  $('status').classList.add('ready')
  display(startup.example,'example')
  study()
  pending(false)
  await route()
}
start().catch(e=>{$('status').textContent='Chưa kết nối';showError(e)})
